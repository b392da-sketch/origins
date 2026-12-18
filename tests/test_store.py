"""The history store, build piece 1 (origins/store.py; docs/HISTORY_STORE_CONTRACT.md, version 4)."""
import errno
import json
import os
import unittest
from unittest import mock
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from origins import store as S

SPEC = {"events": {"kind": "events", "keep": ["outbreak"]}, "dz": {"kind": "array", "dtype": "<f4", "width": 3}}


def ev(i, kind="flood", t=None, **data):
    return {"id": i, "t": i // 3 if t is None else t, "kind": kind, "data": {"n": i, **data}, "causes": [{"event": 0}]}


def archive(d, name="world.zip", text="w"):
    p = Path(d) / name
    p.write_text(text)
    return {"world.zip": p}


class Base(unittest.TestCase):
    def setUp(self):
        self.t = TemporaryDirectory()
        self.root = Path(self.t.name) / "store"
        self.scratch = Path(self.t.name)

    def tearDown(self):
        self.t.cleanup()

    def history(self, n_events=10, saves=(10,), rows=4):
        """A store with n_events events and some rows, published at the given event counts."""
        s = S.Store.create(self.root, SPEC)
        i = 0
        for k, upto in enumerate(saves):
            w = s.writer("events")
            while i < upto:
                w.append(i, ev(i))
                i += 1
            s.writer("dz").append(np.arange(rows * 3, dtype="<f4").reshape(rows, 3) + 100 * k)
            s.publish(archive(self.scratch, text=f"w{k}"))
        return s


class RoundTrip(Base):
    def test_events_byte_identical_and_frozen(self):
        s = self.history(10, saves=(4, 10))
        m = s.manifest
        s.close()
        s2 = S.Store.open(self.root)
        r = S.EventReader(self.root, s2.manifest)
        for i in range(10):
            got = r.get(i, frozen=False)
            self.assertEqual(S._dumps(got), S._dumps(ev(i)))
            self.assertEqual(list(got)[:3], ["id", "t", "kind"])
        f = r.get(3)
        with self.assertRaises(TypeError):
            f["data"]["n"] = 9                                           # read-only, nested too (G2)
        with self.assertRaises((TypeError, AttributeError)):
            f["causes"].append(1)
        r.close()
        s2.close()
        self.assertEqual(m["segments"]["events"][1]["first"], 4)

    def test_writer_refuses_bad_events(self):
        s = S.Store.create(self.root, SPEC)
        w = s.writer("events")
        with self.assertRaises(S.StoreError):
            w.append(0, {"t": 0, "id": 0, "kind": "x"})                 # keys out of order
        with self.assertRaises(S.StoreError):
            w.append(0, ev(5))                                           # id is not its number
        with self.assertRaises(S.StoreError):
            w.append(1, ev(1))                                           # out of order
        s.abandon()
        s.close()

    def test_rows_mapped(self):
        s = self.history(3, saves=(1, 2, 3), rows=2)
        r = S.ArrayReader(self.root, s.manifest, "dz")
        self.assertEqual(len(r), 6)
        self.assertEqual(r.row(4).tolist(), [200.0, 201.0, 202.0])            # third save, first row
        s.close()


class ContentDigest(Base):
    def test_same_history_other_schedule(self):
        a = self.history(9, saves=(9,), rows=0)
        da, ha = S.content_digest(self.root, a.manifest), a.manifest["segments"]["events"][0]["sha256"]
        a.close()
        self.t.cleanup()
        self.t = TemporaryDirectory()
        self.root = Path(self.t.name) / "store"
        self.scratch = Path(self.t.name)
        b = self.history(9, saves=(2, 5, 9), rows=0)
        self.assertEqual(S.content_digest(self.root, b.manifest), da)              # G7: content, not layout
        self.assertNotEqual(b.manifest["segments"]["events"][0]["sha256"], ha)   # integrity differs
        b.close()

    def test_old_record_changes_digest(self):
        s = self.history(6, saves=(6,))
        d0 = S.content_digest(self.root, s.manifest)
        seg = self.root / "streams" / "events" / s.manifest["segments"]["events"][0]["file"]
        b = seg.read_bytes().replace(b'"n":1}', b'"n":7}', 1)
        self.assertNotEqual(b, seg.read_bytes())
        m = json.loads(json.dumps(s.manifest))
        seg.write_bytes(b)
        self.assertNotEqual(S.content_digest(self.root, m), d0)
        s.close()


class Kept(Base):
    def test_outbreak_sealed_late(self):
        s = S.Store.create(self.root, SPEC)
        w = s.writer("events")
        w.append(0, ev(0))
        w.hole(1, "outbreak")                                            # spreading: kept in memory
        w.append(2, ev(2))
        s.set_kept("events", [1])
        s.publish(archive(self.scratch))
        kept = {"events": {1: ev(1, "outbreak", ended=None)}}
        d_kept = S.content_digest(self.root, s.manifest, kept)
        with self.assertRaises(S.StoreError):
            S.content_digest(self.root, s.manifest)                      # a kept event must be supplied
        w = s.writer("events")
        w.append(3, ev(3))
        w.append_late(1, ev(1, "outbreak", ended=5))                      # it ended: sealed with final contents
        s.set_kept("events", [])
        s.publish(archive(self.scratch, text="2"))
        s.close()
        s = S.Store.open(self.root)
        r = S.EventReader(self.root, s.manifest)
        self.assertEqual(r.get(1, frozen=False)["data"]["ended"], 5)
        self.assertEqual([r.get(i)["id"] for i in range(4)], [0, 1, 2, 3])
        self.assertNotEqual(S.content_digest(self.root, s.manifest), d_kept)   # the ended outbreak counts
        r.close()
        s.close()


class Tampering(Base):
    def published(self):
        s = self.history(8, saves=(3, 8))
        s.close()
        return json.loads((self.root / "CURRENT").read_text())["generation"]

    def expect_refused(self, why):
        with self.assertRaises(S.StoreError, msg=why):
            S.Store.open(self.root)
        lock = self.root / "LOCK"
        self.assertFalse(lock.exists(), "a refused open releases the lock")

    def test_changed_short_long_missing(self):
        self.published()
        seg = sorted((self.root / "streams" / "events").glob("*.seg"))[0]
        good = seg.read_bytes()
        for bad, why in ((good.replace(b'"n":1', b'"n":2', 1), "changed"), (good[:-3], "short"),
                         (good + b"x", "long")):
            seg.write_bytes(bad)
            self.expect_refused(why)
        seg.write_bytes(good)
        S.Store.open(self.root).close()                                   # restored as written
        seg.unlink()
        self.expect_refused("missing")

    def test_index_and_tables(self):
        self.published()
        sdir = self.root / "streams" / "events"
        for ext in ("idx", "kind"):
            p = sorted(sdir.glob(f"*.{ext}"))[0]
            good = p.read_bytes()
            p.write_bytes(bytes([good[0] ^ 1]) + good[1:])
            self.expect_refused(ext)
            p.write_bytes(good)
        arr = sorted((self.root / "streams" / "dz").glob("*.seg"))[0]
        good = arr.read_bytes()
        arr.write_bytes(good[:-4] + b"\0\0\0\0")
        self.expect_refused("array row changed")
        arr.write_bytes(good)

    def test_swapped_index_hashed_as_valid(self):
        """Index entries that point at each other's records, with every hash recomputed (G4)."""
        gname = self.published()
        sdir = self.root / "streams" / "events"
        gd = self.root / "generations" / gname
        m = json.loads((gd / "manifest.json").read_text())
        seg = m["segments"]["events"][0]
        offs = np.fromfile(sdir / seg["index"]["file"], dtype="<i8")
        offs[[0, 1]] = offs[[1, 0]]
        offs.tofile(sdir / seg["index"]["file"])
        seg["index"]["sha256"] = S._sha_file(sdir / seg["index"]["file"])
        self.rehash(gd, m)
        self.expect_refused("swapped index")

    def test_frame_and_json_disagree(self):
        """An event line whose stored JSON repeats id or kind, hashed as valid: refused at reading (G4)."""
        gname = self.published()
        sdir = self.root / "streams" / "events"
        gd = self.root / "generations" / gname
        m = json.loads((gd / "manifest.json").read_text())
        seg = m["segments"]["events"][0]
        p = sdir / seg["file"]
        lines = p.read_bytes().split(b"\n")
        old = lines[0]
        lines[0] = b'0\t0\t{"t":0,"kind":"war","id":1,' + old.split(b"{", 1)[1]
        p.write_bytes(b"\n".join(lines))
        offs = np.fromfile(sdir / seg["index"]["file"], dtype="<i8")
        offs[1:] += len(lines[0]) - len(old)
        offs.tofile(sdir / seg["index"]["file"])
        seg["bytes"], seg["sha256"] = p.stat().st_size, S._sha_file(p)
        seg["index"]["sha256"] = S._sha_file(sdir / seg["index"]["file"])
        self.rehash(gd, m)
        s = S.Store.open(self.root)
        r = S.EventReader(self.root, s.manifest)
        with self.assertRaises(S.StoreError):
            r.get(0)
        self.assertEqual(r.get(1)["id"], 1)
        r.close()
        s.close()

    def rehash(self, gd, m):
        (gd / "manifest.json").write_text(S._dumps(m))
        g = json.loads((gd / "GENERATION.json").read_text())
        g["files"]["manifest.json"] = S._sha_file(gd / "manifest.json")
        (gd / "GENERATION.json").write_text(S._dumps(g))
        (self.root / "CURRENT").write_text(S._dumps({"generation": gd.name,
                                                     "sha256": S._sha_file(gd / "GENERATION.json")}))

    def test_manifest_from_another_branch(self):
        """Same tick, both branches' files present: the generation's parts must agree (G4)."""
        s = self.history(4, saves=(2, 4))
        s.close()
        gens = sorted(p.name for p in (self.root / "generations").iterdir())
        s = S.Store.open(self.root, generation=gens[0])                  # an earlier one: a new branch
        w = s.writer("events")
        for i in (2, 3):
            w.append(i, ev(i, kind="raid"))
        s.publish(archive(self.scratch, text="branch"))
        s.close()
        b0, b1 = (self.root / "generations" / g for g in (gens[1], sorted(
            p.name for p in (self.root / "generations").iterdir() if p.name.startswith("b1"))[0]))
        (b0 / "manifest.json").write_bytes((b1 / "manifest.json").read_bytes())
        g = json.loads((b0 / "GENERATION.json").read_text())
        g["files"]["manifest.json"] = S._sha_file(b0 / "manifest.json")
        (b0 / "GENERATION.json").write_text(S._dumps(g))
        (self.root / "CURRENT").write_text(S._dumps({"generation": b0.name,
                                                     "sha256": S._sha_file(b0 / "GENERATION.json")}))
        self.expect_refused("manifest from the other branch")

    def test_current_mismatch_and_other_history(self):
        self.published()
        cur = json.loads((self.root / "CURRENT").read_text())
        cur["sha256"] = "0" * 64
        (self.root / "CURRENT").write_text(S._dumps(cur))
        self.expect_refused("CURRENT names another GENERATION.json")


class Crashes(Base):
    def test_every_publication_step(self):
        for step in ("sealed", "files", "generation", "renamed", "current"):
            with self.subTest(step=step):
                root = self.scratch / f"s-{step}"
                s = S.Store.create(root, SPEC)
                w = s.writer("events")
                for i in range(3):
                    w.append(i, ev(i))
                s.publish(archive(self.scratch))
                first = json.loads((root / "CURRENT").read_text())["generation"]
                w = s.writer("events")
                for i in range(3, 6):
                    w.append(i, ev(i))
                with self.assertRaises(S._Crash):
                    s.publish(archive(self.scratch, text="2"), fail_at=step)
                s._locked = False                                        # the process died: its instance
                (root / "LOCK").unlink()                                 # and its lock are gone
                s2 = S.Store.open(root)
                cur = json.loads((root / "CURRENT").read_text())["generation"]
                self.assertEqual(cur != first, step == "current")       # commit point: CURRENT's rename
                self.assertEqual(len(S.EventReader(root, s2.manifest)), 6 if step == "current" else 3)
                # continuing writes after the crash, then clean-up, leaves a complete, checkable store
                w = s2.writer("events")
                for i in range(len(S.EventReader(root, s2.manifest)), 7):
                    w.append(i, ev(i))
                s2.publish(archive(self.scratch, text="3"))
                s2.cleanup()
                s2.close()
                s3 = S.Store.open(root)
                self.assertEqual(len(S.EventReader(root, s3.manifest)), 7)
                s3.close()


class Branching(Base):
    def test_branch_and_cleanup_keep_both_lines(self):
        s = S.Store.create(self.root, SPEC)
        w = s.writer("events")
        for i in range(3):
            w.append(i, ev(i))
        a = s.publish(archive(self.scratch, text="A"))
        w = s.writer("events")
        for i in range(3, 6):
            w.append(i, ev(i))
        b = s.publish(archive(self.scratch, text="B"))
        s.close()
        before = {p.name: p.read_bytes() for p in (self.root / "streams" / "events").iterdir()}
        s = S.Store.open(self.root, generation=a)                          # restore A: a new branch (G6)
        self.assertNotEqual(s.branch, "b0")
        w = s.writer("events")
        for i in range(3, 5):
            w.append(i, ev(i, kind="raid"))
        c = s.publish(archive(self.scratch, text="C"))
        removed = s.cleanup()
        s.close()
        self.assertEqual(removed, [])
        for name, data in before.items():                                   # nothing of B's changed
            self.assertEqual((self.root / "streams" / "events" / name).read_bytes(), data)
        for g, n, kind in ((b, 6, "flood"), (c, 5, "raid")):
            s = S.Store.open(self.root, generation=g)
            r = S.EventReader(self.root, s.manifest)
            self.assertEqual(len(r), n)
            self.assertEqual(r.get(3)["kind"], kind)
            r.close()
            s.abandon()
            s.close()

    def test_cleanup_removes_only_unreferenced(self):
        s = self.history(4, saves=(2, 4))
        w = s.writer("events")
        w.append(4, ev(4))
        s.abandon()                                                          # an unfinished segment
        (self.root / "generations" / ".tmp-x").mkdir()
        removed = s.cleanup()
        self.assertTrue(any(r.startswith("events/") for r in removed))
        self.assertIn("generations/.tmp-x", removed)
        s.close()
        S.Store.open(self.root).close()

    def test_cleanup_refused_while_open(self):
        s = self.history(2, saves=(2,))
        s.writer("events").append(2, ev(2))
        with self.assertRaises(S.StoreError):
            s.cleanup()
        s.abandon()
        s.close()


class Identity(Base):
    def test_archive_identity_checked(self):
        s = S.Store.create(self.root, SPEC)
        s.writer("events").append(0, ev(0))
        ident = s.next_identity()
        s.publish(archive(self.scratch, text=json.dumps(ident)))
        s.close()
        s = S.Store.open(self.root)
        S.Store.check_identity(s.manifest, ident)
        with self.assertRaises(S.StoreError):
            S.Store.check_identity(s.manifest, {**ident, "branch": "b9"})
        s.close()


class Lock(Base):
    def test_one_process(self):
        s = self.history(2, saves=(2,))
        with self.assertRaises(S.StoreError):
            S.Store.open(self.root)                                           # held
        s.close()
        S.Store.open(self.root).close()
        (self.root / "LOCK").write_text("12345")                              # left by a crashed process
        with self.assertRaises(S.StoreError) as e:
            S.Store.open(self.root)
        self.assertIn("12345", str(e.exception))


class Fold(Base):
    def test_fold_offset_saved_and_checked(self):
        s = self.history(2, saves=(2,), rows=5)
        s.set_fold("dz", 3)
        with self.assertRaises(S.StoreError):
            s.set_fold("dz", 9)
        s.publish(archive(self.scratch, text="f"))
        s.close()
        s = S.Store.open(self.root)
        r = S.ArrayReader(self.root, s.manifest, "dz")
        self.assertEqual((r.fold, len(r)), (3, 5))                            # physical rows kept (G3)
        s.close()


class Review059(Base):
    """Codex review 059 of build piece 1: each finding reproduced first, then fixed."""

    def two_lines(self):
        s = S.Store.create(self.root, SPEC)
        w = s.writer("events")
        for i in range(3):
            w.append(i, ev(i))
        a = s.publish(archive(self.scratch, text="A"))
        s.close()
        s = S.Store.open(self.root, generation=a, branch="b1")
        w = s.writer("events")
        for i in range(3, 5):
            w.append(i, ev(i, kind="raid"))
        s.publish(archive(self.scratch, text="B"))
        return s, a

    def snapshot(self):
        return {str(p.relative_to(self.root)): p.read_bytes() for p in self.root.rglob("*")
                if p.is_file() and p.name != "LOCK"}

    # finding 1
    def test_cleanup_refuses_when_a_generation_cannot_be_verified(self):
        for how in ("unreadable", "manifest changed"):
            with self.subTest(how=how):
                s, a = self.two_lines()
                gd = self.root / "generations" / a
                if how == "unreadable":
                    (gd / "GENERATION.json").write_text("{not json")
                else:
                    (gd / "manifest.json").write_text((gd / "manifest.json").read_text() + " ")
                before = self.snapshot()
                with self.assertRaises(S.StoreError):
                    s.cleanup()
                self.assertEqual(self.snapshot(), before)                      # nothing of either line removed
                s.close()
                self.t.cleanup()
                self.t = TemporaryDirectory()
                self.root, self.scratch = Path(self.t.name) / "store", Path(self.t.name)

    # finding 2
    def tamper(self, change):
        s = S.Store.create(self.root, SPEC)
        w = s.writer("events")
        w.append(0, ev(0))
        w.hole(1, "outbreak")
        w.append(2, ev(2))
        s.set_kept("events", [1])
        s.publish(archive(self.scratch))
        w = s.writer("events")
        w.append(3, ev(3))
        w.append_late(1, ev(1, "outbreak", ended=5))
        s.set_kept("events", [])
        g = s.publish(archive(self.scratch, text="2"))
        s.close()
        gd = self.root / "generations" / g
        m = json.loads((gd / "manifest.json").read_text())
        change(m)
        Tampering.rehash(self, gd, m)
        with self.assertRaises(S.StoreError):
            S.Store.open(self.root)
        self.assertFalse((self.root / "LOCK").exists())

    def kept_only(self, change):
        """Codex's construction: an outbreak gap with no late line anywhere, re-pointed by the manifest."""
        s = S.Store.create(self.root, SPEC)
        w = s.writer("events")
        w.append(0, ev(0, kind="flood"))
        w.hole(1, "outbreak")
        s.set_kept("events", [1])
        g = s.publish(archive(self.scratch))
        s.close()
        gd = self.root / "generations" / g
        m = json.loads((gd / "manifest.json").read_text())
        change(m)
        Tampering.rehash(self, gd, m)
        with self.assertRaises(S.StoreError):
            S.Store.open(self.root)
        self.assertFalse((self.root / "LOCK").exists())

    def test_late_entry_to_a_missing_file(self):
        def f(m):
            m["kept"]["events"] = []
            m["late"]["events"] = [[1, "missing.seg", 0]]
        self.kept_only(f)

    def test_kept_flood(self):
        self.kept_only(lambda m: m["kept"].__setitem__("events", [0, 1]))

    def test_kept_repeated_in_manifest(self):
        self.kept_only(lambda m: m["kept"].__setitem__("events", [1, 1]))

    def test_late_entry_names_an_unlisted_segment(self):
        def f(m):
            m["late"]["events"][0][1] = "b0-000000.seg"                         # older segment of this stream...
            m["segments"]["events"] = m["segments"]["events"][1:]              # ...that is no longer listed
        self.tamper(f)

    def test_late_entry_pointing_at_another_file(self):
        def f(m):
            m["late"]["events"][0][1] = "nothing.seg"
        self.tamper(f)

    def test_kept_and_late_both(self):
        self.tamper(lambda m: m["kept"].__setitem__("events", [1]))

    def test_kept_twice(self):
        def f(m):
            m["late"]["events"] = []
            m["kept"]["events"] = [1, 1]
        self.tamper(f)

    def test_kept_without_a_gap(self):
        self.tamper(lambda m: m["kept"].__setitem__("events", [0]))

    def test_gap_left_unresolved(self):
        self.tamper(lambda m: m["late"].__setitem__("events", []))

    def test_kept_kind_must_be_a_kept_kind(self):
        s = S.Store.create(self.root, SPEC)
        w = s.writer("events")
        with self.assertRaises(S.StoreError):
            w.hole(0, "flood")
        with self.assertRaises(S.StoreError):
            w.append_late(0, ev(0))
        s.abandon()
        s.close()

    def test_publish_refuses_a_kept_number_without_a_gap(self):
        s = S.Store.create(self.root, SPEC)
        s.writer("events").append(0, ev(0))
        s.set_kept("events", [5])
        with self.assertRaises(S.StoreError):
            s.publish(archive(self.scratch))
        with self.assertRaises(S.StoreError):
            s.set_kept("events", [0, 0])
        s.abandon()
        s.close()

    # finding 3
    def arrays(self, split):
        spec = {"a": {"kind": "array", "dtype": "<f4", "width": 2}, "b": {"kind": "array", "dtype": "<f4", "width": 2}}
        s = S.Store.create(self.root, spec)
        rows = np.arange(8, dtype="<f4").reshape(4, 2)
        s.writer("a").append(rows[:split])
        s.writer("b").append(rows[split:])
        s.publish(archive(self.scratch))
        d = S.content_digest(self.root, s.manifest)
        s.close()
        self.t.cleanup()
        self.t = TemporaryDirectory()
        self.root, self.scratch = Path(self.t.name) / "store", Path(self.t.name)
        return d

    def test_digest_frames_streams(self):
        self.assertNotEqual(self.arrays(1), self.arrays(3))                   # rows moved between streams

    def test_digest_codex_construction(self):
        """Codex's case: stream B's header bytes stored in A (B empty) against the same bytes stored in B (A empty)."""
        spec = {"a": {"kind": "array", "dtype": "|u1", "width": 1}, "b": {"kind": "array", "dtype": "|u1", "width": 1}}
        old_header = (S._dumps({"stream": "b", "kind": "array", "fold": 0}) +
                      S._dumps({"dtype": "|u1", "width": 1})).encode()
        payload = np.frombuffer(old_header, dtype="|u1").reshape(-1, 1)
        digests = []
        for into in ("a", "b"):
            s = S.Store.create(self.root, spec)
            s.writer(into).append(payload)
            s.publish(archive(self.scratch))
            digests.append(S.content_digest(self.root, s.manifest))
            s.close()
            self.t.cleanup()
            self.t = TemporaryDirectory()
            self.root, self.scratch = Path(self.t.name) / "store", Path(self.t.name)
        self.assertNotEqual(*digests)

    def test_digest_same_for_nonempty_arrays_across_schedules(self):
        def run(saves):
            s = S.Store.create(self.root, SPEC)
            rows = np.arange(30, dtype="<f4").reshape(10, 3)
            last = 0
            for k, upto in enumerate(saves):
                w = s.writer("events")
                for i in range(last, upto):
                    w.append(i, ev(i))
                s.writer("dz").append(rows[last:upto])
                last = upto
                s.publish(archive(self.scratch, text=str(k)))
            d = S.content_digest(self.root, s.manifest)
            s.close()
            self.t.cleanup()
            self.t = TemporaryDirectory()
            self.root, self.scratch = Path(self.t.name) / "store", Path(self.t.name)
            return d
        self.assertEqual(run((10,)), run((3, 4, 10)))

    def test_digest_kept_and_late_same_content(self):
        s = S.Store.create(self.root, SPEC)
        w = s.writer("events")
        w.append(0, ev(0))
        w.hole(1, "outbreak")
        s.set_kept("events", [1])
        s.publish(archive(self.scratch))
        final = ev(1, "outbreak", ended=4)
        d_kept = S.content_digest(self.root, s.manifest, {"events": {1: final}})
        s.writer("events").append_late(1, final)
        s.set_kept("events", [])
        s.publish(archive(self.scratch, text="2"))
        self.assertEqual(S.content_digest(self.root, s.manifest), d_kept)
        s.close()

    def test_digest_includes_fold(self):
        s = self.history(2, saves=(2,), rows=4)
        d0 = S.content_digest(self.root, s.manifest)
        s.set_fold("dz", 2)
        s.publish(archive(self.scratch, text="f"))
        self.assertNotEqual(S.content_digest(self.root, s.manifest), d0)
        self.assertNotEqual(S.content_digest(self.root, s.manifest, summaries={"x": 1}),
                            S.content_digest(self.root, s.manifest))
        s.close()

    # finding 4
    def test_directory_flush_failure_is_an_error(self):
        s = S.Store.create(self.root, SPEC)
        s.writer("events").append(0, ev(0))
        real = os.fsync
        calls = {"n": 0}

        def failing(fd):
            if os.path.isdir(os.readlink(f"/proc/self/fd/{fd}")):
                calls["n"] += 1
                raise OSError(errno.EIO, "injected")
            return real(fd)
        with mock.patch.object(S.os, "fsync", failing):
            with self.assertRaises(OSError):
                s.publish(archive(self.scratch))
        self.assertGreater(calls["n"], 0)
        self.assertFalse((self.root / "CURRENT").exists())                     # nothing reported as published
        s.close()
        with mock.patch.object(S.os, "fsync", failing):
            with self.assertRaises(OSError):
                S.Store.create(self.scratch / "other", SPEC)

    # finding 5
    def test_writes_need_the_lock(self):
        s = self.history(2, saves=(2,))
        s.close()
        for act in (lambda: s.writer("events"), lambda: s.publish(archive(self.scratch)),
                    lambda: s.set_kept("events", []), lambda: s.set_fold("dz", 0), s.cleanup):
            with self.assertRaises(S.StoreError):
                act()

    def test_rejected_branch_open_releases_the_lock(self):
        s = self.history(2, saves=(1, 2))
        s.close()
        with self.assertRaises(S.StoreError):
            S.Store.open(self.root, branch="b0")                               # exists
        self.assertFalse((self.root / "LOCK").exists())
        S.Store.open(self.root).close()

    # finding 6
    def test_publish_leaves_the_previous_manifest_unchanged(self):
        s = S.Store.create(self.root, SPEC)
        s.writer("events").append(0, ev(0))
        s.publish(archive(self.scratch))
        prev = s.manifest
        frozen = json.dumps(prev, sort_keys=True)
        w = s.writer("events")
        w.append(1, ev(1))
        s.publish(archive(self.scratch, text="2"))
        self.assertEqual(json.dumps(prev, sort_keys=True), frozen)
        s.close()

    # answers: GENERATION.json must bind the manifest
    def test_generation_must_bind_the_manifest(self):
        s = self.history(2, saves=(2,))
        g = s.manifest["generation"]
        s.close()
        gd = self.root / "generations" / g
        gen = json.loads((gd / "GENERATION.json").read_text())
        del gen["files"]["manifest.json"]
        (gd / "GENERATION.json").write_text(S._dumps(gen))
        (self.root / "CURRENT").write_text(S._dumps({"generation": g, "sha256": S._sha_file(gd / "GENERATION.json")}))
        with self.assertRaises(S.StoreError):
            S.Store.open(self.root)


class Recheck059(Base):
    """Codex's recheck of review 059: each remaining path reproduced, then fixed."""

    # 1
    def test_generation_and_branch_names_checked(self):
        s = S.Store.create(self.root, SPEC)
        s.writer("events").append(0, ev(0))
        for bad in (".tmp-retained", "../x", "a/b", "-x"):
            with self.assertRaises(S.StoreError, msg=bad):
                s.publish(archive(self.scratch), name=bad)
        s.publish(archive(self.scratch))
        s.close()
        with self.assertRaises(S.StoreError):
            S.Store.open(self.root, branch="a/b")
        self.assertFalse((self.root / "LOCK").exists())

    def test_tmp_name_refused_before_writing(self):
        s = S.Store.create(self.root, SPEC)
        s.writer("events").append(0, ev(0))
        with self.assertRaises(S.StoreError):
            s.publish(archive(self.scratch), name=".tmp-retained")
        self.assertEqual(list((self.root / "generations").iterdir()), [])     # refused before anything is written
        s.publish(archive(self.scratch))                                      # the open segment is still usable
        s.cleanup()
        s.close()
        self.assertEqual(len(S.EventReader(self.root, S.Store.open(self.root).manifest)), 1)

    # 2
    def test_ordinary_event_cannot_be_sealed_late(self):
        s = S.Store.create(self.root, SPEC)
        s.writer("events").append(0, ev(0, kind="outbreak"))
        s.publish(archive(self.scratch))
        w = s.writer("events")
        with self.assertRaises(S.StoreError):
            w.append_late(0, ev(0, kind="outbreak", ended=3))
        w.append(1, ev(1))
        s.publish(archive(self.scratch, text="2"))
        s.close()
        S.Store.open(self.root).close()                                       # what was published restores

    def test_late_twice_and_wrong_kind_refused(self):
        spec = {"events": {"kind": "events", "keep": ["outbreak", "plague"]}}
        s = S.Store.create(self.root, spec)
        w = s.writer("events")
        w.hole(0, "outbreak")
        w.append_late(0, ev(0, kind="outbreak"))
        with self.assertRaises(S.StoreError):
            w.append_late(0, ev(0, kind="outbreak"))                          # already sealed late
        w.hole(1, "outbreak")
        with self.assertRaises(S.StoreError):
            w.append_late(1, ev(1, kind="plague"))                            # gap of another kind
        with self.assertRaises(S.StoreError):
            w.append_late(5, ev(5, kind="outbreak"))                          # not indexed
        s.abandon()
        s.close()

    def test_two_late_entries_naming_one_line(self):
        s = S.Store.create(self.root, SPEC)
        w = s.writer("events")
        w.hole(0, "outbreak")
        w.hole(1, "outbreak")
        s.set_kept("events", [0, 1])
        s.publish(archive(self.scratch))
        w = s.writer("events")
        w.append_late(1, ev(1, kind="outbreak", ended=2))
        s.set_kept("events", [0])
        g = s.publish(archive(self.scratch, text="2"))
        s.close()
        gd = self.root / "generations" / g
        m = json.loads((gd / "manifest.json").read_text())
        n, f, o = m["late"]["events"][0]
        m["kept"]["events"] = []
        m["late"]["events"] = [[0, f, o], [1, f, o]]
        Tampering.rehash(self, gd, m)
        with self.assertRaises(S.StoreError):
            S.Store.open(self.root)
        self.assertFalse((self.root / "LOCK").exists())

    # 3
    def test_summaries_canonical(self):
        s = self.history(2, saves=(2,))
        a = S.content_digest(self.root, s.manifest, summaries={"3": [1], "12": [2]})
        b = S.content_digest(self.root, s.manifest, summaries={"12": [2], "3": [1]})
        self.assertEqual(a, b)
        s.close()

    # 4
    def test_partial_write_poisons_the_segment(self):
        for stream, rows in (("events", None), ("dz", np.zeros((2, 3), "<f4"))):
            with self.subTest(stream=stream):
                root = self.scratch / f"p-{stream}"
                s = S.Store.create(root, SPEC)
                s.writer("events").append(0, ev(0))
                first = s.publish(archive(self.scratch))
                w = s.writer(stream)
                real = w._f

                class Partial:
                    def write(self, b):
                        real.write(b[:5])
                        raise OSError(errno.ENOSPC, "injected")
                w._f = Partial()
                with self.assertRaises(OSError):
                    w.append(1, ev(1)) if stream == "events" else w.append(rows)
                w._f = real
                with self.assertRaises(S.StoreError):
                    w.append(1, ev(1)) if stream == "events" else w.append(rows)   # retry refused
                with self.assertRaises(S.StoreError):
                    s.publish(archive(self.scratch, text="2"))
                s.close()
                self.assertEqual(json.loads((root / "CURRENT").read_text())["generation"], first)
                S.Store.open(root).close()

    # 5
    def test_failed_lock_write_leaves_no_lock(self):
        s = self.history(1, saves=(1,))
        s.close()
        with mock.patch.object(S.Path, "write_text", side_effect=OSError(errno.ENOSPC, "injected")):
            with self.assertRaises(OSError):
                S.Store.open(self.root)                                     # the owner file cannot be written
        with mock.patch.object(S.os, "link", side_effect=OSError(errno.EIO, "injected")):
            with self.assertRaises(OSError):
                S.Store.open(self.root)                                     # the lock cannot be published
        self.assertFalse((self.root / "LOCK").exists())
        self.assertEqual([p.name for p in self.root.iterdir() if p.name.startswith(".LOCK")], [])
        S.Store.open(self.root).close()

    # 6
    def test_identity_is_a_copy(self):
        s = S.Store.create(self.root, SPEC)
        s.writer("events").append(0, ev(0))
        s.publish(archive(self.scratch))
        ident = s.next_identity()
        s.writer("events").append(1, ev(1))
        s.publish(archive(self.scratch, text="2"))
        ident["parent"][1] = 99
        self.assertEqual(s.manifest["parent"], ["b0", 1])
        s.close()


class Recheck059Second(Base):
    """Codex's second recheck of review 059."""

    # 2
    def test_unlisted_gap_refused_before_sealing(self):
        s = S.Store.create(self.root, SPEC)
        w = s.writer("events")
        w.append(0, ev(0))
        w.hole(1, "outbreak")                                               # neither kept nor sealed late
        with self.assertRaises(S.StoreError):
            s.publish(archive(self.scratch))
        self.assertFalse((self.root / "CURRENT").exists())
        s.set_kept("events", [1])
        s.publish(archive(self.scratch))                                    # corrected on the same instance
        s.close()
        S.Store.open(self.root).close()

    def test_gaps_tracked_across_reopen(self):
        s = S.Store.create(self.root, SPEC)
        w = s.writer("events")
        w.hole(0, "outbreak")
        w.hole(1, "outbreak")
        s.set_kept("events", [0, 1])
        s.publish(archive(self.scratch))
        s.close()
        s = S.Store.open(self.root)
        w = s.writer("events")
        w.append_late(1, ev(1, kind="outbreak", ended=3))
        with self.assertRaises(S.StoreError):
            s.publish(archive(self.scratch, text="2"))                      # 1 is sealed late but still kept
        s.set_kept("events", [])
        with self.assertRaises(S.StoreError):
            s.publish(archive(self.scratch, text="2"))                      # 0 is still a gap and not kept
        s.set_kept("events", [0])
        s.publish(archive(self.scratch, text="2"))
        s.close()
        s = S.Store.open(self.root)
        self.assertEqual(S.EventReader(self.root, s.manifest).get(1)["data"]["ended"], 3)
        s.close()

    # 5
    def test_interrupted_open_releases_the_lock(self):
        s = self.history(2, saves=(2,))
        s.close()
        with mock.patch.object(S.Store, "_check_files", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                S.Store.open(self.root)
        self.assertFalse((self.root / "LOCK").exists())
        S.Store.open(self.root).close()


class Recheck059Third(Base):
    """Codex's third recheck of review 059."""

    # 1
    def test_default_name_taken_refused_before_sealing(self):
        s = S.Store.create(self.root, SPEC)
        s.writer("events").append(0, ev(0))
        s.publish(archive(self.scratch), name="b0-000002")                 # a custom name equal to the next default
        s.writer("events").append(1, ev(1))
        with self.assertRaises(S.StoreError):
            s.publish(archive(self.scratch, text="2"))
        s.publish(archive(self.scratch, text="2"), name="corrected")      # same instance, pending event kept
        s.close()
        s = S.Store.open(self.root)
        self.assertEqual((s.manifest["generation"], len(S.EventReader(self.root, s.manifest))), ("corrected", 2))
        s.close()

    # 2
    def test_inspecting_another_generation_changes_nothing(self):
        s = S.Store.create(self.root, SPEC)
        s.writer("events").append(0, ev(0))
        a = s.publish(archive(self.scratch))
        s.writer("events").hole(1, "outbreak")
        s.set_kept("events", [1])
        s.publish(archive(self.scratch, text="B"))
        s.close()
        s = S.Store.open(self.root)
        before = json.dumps(s.manifest, sort_keys=True)
        s.restore(a)                                                        # inspect A
        self.assertEqual(json.dumps(s.manifest, sort_keys=True), before)
        s.set_kept("events", [])
        with self.assertRaises(S.StoreError):
            s.publish(archive(self.scratch, text="C"))                     # 1 is still an open gap of B
        s.set_kept("events", [1])
        s.publish(archive(self.scratch, text="C"))
        s.close()
        S.Store.open(self.root).close()

    # 5
    def test_interrupted_create_releases_the_lock(self):
        for target in ("urandom", "fsync"):
            with self.subTest(at=target):
                root = self.scratch / f"c-{target}"
                with mock.patch.object(S.os, target, side_effect=KeyboardInterrupt):
                    with self.assertRaises(KeyboardInterrupt):
                        S.Store.create(root, SPEC)
                self.assertFalse((root / "LOCK").exists())


class Recheck059Fourth(Base):
    """Codex's fourth recheck of review 059: interrupts at any point of lock acquisition and return."""

    def interrupt_after_lock(self):
        real = S.Store._lock

        def wrapped(inst):
            real(inst)
            raise KeyboardInterrupt                                         # as if SIGINT arrived right after
        return mock.patch.object(S.Store, "_lock", wrapped)

    def test_interrupt_right_after_the_lock(self):
        with self.interrupt_after_lock():
            with self.assertRaises(KeyboardInterrupt):
                S.Store.create(self.root, SPEC)
        self.assertTrue((self.root / "LOCK").exists())                     # the window Codex found...
        s = S.Store(self.root)
        s._lock()                                                           # ...is reclaimed: it names this process
        s.close()                                                           # and no live instance holds it
        other = self.scratch / "b"
        st = S.Store.create(other, SPEC)
        st.writer("events").append(0, ev(0))
        st.publish(archive(self.scratch))
        st.close()
        with self.interrupt_after_lock():
            with self.assertRaises(KeyboardInterrupt):
                S.Store.open(other)
        S.Store.open(other).close()

    def test_a_real_sigint(self):
        import signal
        if not hasattr(signal, "SIGINT") or os.name == "nt":
            self.skipTest("POSIX signals only")
        s = self.history(1, saves=(1,))
        s.close()
        real = S.Store._lock

        def wrapped(inst):
            real(inst)
            os.kill(os.getpid(), signal.SIGINT)
        with mock.patch.object(S.Store, "_lock", wrapped):
            with self.assertRaises(KeyboardInterrupt):
                S.Store.open(self.root)
        S.Store.open(self.root).close()

    def test_instance_lost_at_return(self):
        s = self.history(1, saves=(1,))
        s.close()
        S.Store.open(self.root)                                             # returned, then dropped unclosed
        import gc
        gc.collect()
        S.Store.open(self.root).close()

    def test_live_instance_and_other_processes_still_exclude(self):
        s = self.history(1, saves=(1,))
        with self.assertRaises(S.StoreError):
            S.Store.open(self.root)                                         # held by a live instance here
        s.close()
        (self.root / "LOCK").write_text("12345@elsewhere")
        with self.assertRaises(S.StoreError):
            S.Store.open(self.root)                                         # another process: removed by hand
        self.assertEqual((self.root / "LOCK").read_text(), "12345@elsewhere")


class Recheck059Fifth(Base):
    """Codex's fifth recheck of review 059: exclusive ownership."""

    def published_store(self):
        s = S.Store.create(self.root, SPEC)
        s.writer("events").append(0, ev(0))
        s.publish(archive(self.scratch))
        s.close()

    # 5a
    def test_overlapping_open_in_another_thread(self):
        import threading
        self.published_store()
        real = os.link
        linked, go = threading.Event(), threading.Event()

        def paused(src, dst):
            real(src, dst)
            if threading.current_thread().name == "A":
                linked.set()
                go.wait(5)
        results = {}

        def opener(tag):
            try:
                results[tag] = S.Store.open(self.root)
            except S.StoreError as e:
                results[tag] = e
        with mock.patch.object(S.os, "link", paused):
            a = threading.Thread(target=opener, args=("A",), name="A")
            a.start()
            self.assertTrue(linked.wait(5))
            b = threading.Thread(target=opener, args=("B",), name="B")
            b.start()
            b.join(0.5)
            self.assertTrue(b.is_alive())                                  # B waits: acquisition is one step
            go.set()
            a.join(5)
            b.join(5)
        self.assertIsInstance(results["A"], S.Store)
        self.assertIsInstance(results["B"], S.StoreError)                  # A holds it
        results["A"].close()

    # 5b
    def test_forked_child_cannot_write_or_release(self):
        if not hasattr(os, "fork"):
            self.skipTest("POSIX fork only")
        self.published_store()
        s = S.Store.open(self.root)
        r, w = os.pipe()
        pid = os.fork()
        if pid == 0:                                                       # the child
            code = 0
            try:
                try:
                    s.writer("events")
                    code |= 1
                except S.StoreError:
                    pass
                try:
                    s.publish(archive(self.scratch, text="child"), name="child")
                    code |= 2
                except S.StoreError:
                    pass
                try:
                    S.Store.open(self.root)
                    code |= 4
                except S.StoreError:
                    pass
                s.close()                                                  # must not release the parent's lock
            except BaseException:
                code |= 8
            os.write(w, bytes([code]))
            os._exit(0)
        os.close(w)
        code = os.read(r, 1)[0]
        os.close(r)
        os.waitpid(pid, 0)
        self.assertEqual(code, 0)
        self.assertTrue((self.root / "LOCK").exists())                    # the parent still holds it
        self.assertFalse((self.root / "generations" / "child").exists())
        s.writer("events").append(1, ev(1))
        s.publish(archive(self.scratch, text="parent"))
        s.close()

    # 5c
    def test_lock_vanishing_on_every_attempt_is_not_acquired(self):
        self.published_store()
        lock = self.root / "LOCK"
        real_link, real_read = os.link, S.Path.read_text

        def link(src, dst):
            if Path(dst) == lock:
                lock.write_text("competitor")
                raise FileExistsError(dst)
            return real_link(src, dst)

        def read(path, *a, **k):
            if path == lock:
                lock.unlink()
                raise FileNotFoundError(path)
            return real_read(path, *a, **k)
        with mock.patch.object(S.os, "link", link), mock.patch.object(S.Path, "read_text", read):
            with self.assertRaises(S.StoreError):
                S.Store.open(self.root)
        self.assertFalse(lock.exists())
        S.Store.open(self.root).close()

    def test_cleanup_removes_private_lock_files(self):
        self.published_store()
        (self.root / ".LOCK-1@x-0000").write_text("1@x")
        s = S.Store.open(self.root)
        self.assertIn(".LOCK-1@x-0000", s.cleanup())
        self.assertEqual(list(self.root.glob(".LOCK-*")), [])
        s.close()


class OwnChecks059(Base):
    """Claude's own checks after the fifth recheck: interrupts inside acquisition must never hang a later open."""

    def test_interrupt_at_every_line_of_lock_never_hangs(self):
        import sys
        import threading
        s = S.Store.create(self.root, SPEC)
        s.writer("events").append(0, ev(0))
        s.publish(archive(self.scratch))
        s.close()
        code = S.Store._lock.__code__
        old_wait = S._Acquire.WAIT
        S._Acquire.WAIT = 1.0
        try:
            for k in range(1, 100):
                count = [0]

                def tr(frame, event, arg):
                    if frame.f_code is code:
                        def lt(f, e, a):
                            if e == "line":
                                count[0] += 1
                                if count[0] == k:
                                    raise KeyboardInterrupt
                            return lt
                        return lt
                sys.settrace(tr)
                try:
                    S.Store.open(self.root).close()
                    done = True
                except KeyboardInterrupt:
                    done = False
                finally:
                    sys.settrace(None)
                import gc
                gc.collect()
                other = []

                def opener():
                    try:
                        S.Store.open(self.root).close()
                        other.append("opened")
                    except S.StoreError:
                        other.append("refused")
                t = threading.Thread(target=opener, daemon=True)
                t.start()
                t.join(5)
                self.assertTrue(other, f"another thread hung after an interrupt at line event {k}")
                S.Store.open(self.root).close()                         # the interrupted thread recovers
                if done:
                    break
        finally:
            S._Acquire.WAIT = old_wait


if __name__ == "__main__":
    unittest.main()
