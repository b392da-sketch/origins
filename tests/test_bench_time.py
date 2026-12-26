"""The benchmark harness and summary (gates/bench_time.py, gates/bench_summary.py; Codex review 056)."""
import copy
import json
import pickle
import types
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

from gates import bench_check, bench_summary as S, bench_time as T


def run(year=11157, spy=10.0, rs=100.0, profiled=False, key="k1", code="c", years=20, ticks=(1, 81),
        reset=True, reopen=True, history="h", peak=3.0, sidecar="s", params="p", after=1.0):
    return {"fixture": {"year": year, "input_sha256": {"w4_s9.zip": key, "w4_s9.json": sidecar,
                                                       "w4_s9.planet": "pl"}},
            "profiled": profiled, "code": code, "years": years, "env": {"cpu": "x", "params": params, "arith": "a"},
            "world": {"bands": 49000, "people": 6_000_000, "events": 1},
            "run": {"s_per_year_mean": spy, "ticks": list(ticks)},
            "memory": {"all_reset": reset, "peak_gb": peak if reset else None,
                       "intervals_gb": {"setup": 1, "restore": 2, "run": peak, "save": 2, "after": after}},
            "restore_plus_save_s": rs, "reopen": {"same": reopen},
            "after": {"verifier": 2, "t": ticks[1], "digest": "d", "probe_sha256": "p", "history_sha256": history,
                      "explain_sha256": "x"}}


def roster(**kw):
    return [run(spy=10, **kw), run(spy=30, **kw), run(spy=12, rs=400, **kw), run(spy=99, profiled=True, **kw)]


class Summary(unittest.TestCase):
    def test_median_max_and_profile_excluded(self):
        rows, growth, bad, base = S.summarise(roster())
        r = rows[0]
        self.assertEqual((r["n"], r["s_per_year"], r["restore_plus_save_s"]), (3, 12, 100))
        self.assertEqual(bad, [])
        self.assertEqual(base["k1|s|pl"]["history_sha256"], "h")
        self.assertEqual(rows[0]["peak_gb"], 3.0)
        rs = roster()
        rs[0]["memory"]["intervals_gb"]["after"] = 50.0                     # verification is outside the target
        self.assertEqual(S.summarise(rs)[0][0]["peak_gb"], 3.0)

    def test_failures(self):
        cases = {
            "empty": [],
            "roster": roster()[:1],
            "code": roster()[:3] + [run(profiled=True, code="other")],
            "window": roster()[:3] + [run(profiled=True, years=2, ticks=(1, 9))],
            "memory": roster()[:3] + [run(profiled=True, reset=False)],
            "reopen": roster()[:3] + [run(profiled=True, reopen=False)],
            "history": roster()[:3] + [run(profiled=True, history="other")],
            "two inputs one year": roster() + roster(key="k2"),
            "nan interval": roster()[:3] + [run(profiled=True, after=float("nan"))],
            "other sidecar": roster()[:3] + [run(profiled=True, sidecar="s2")],
            "other params": roster()[:3] + [run(profiled=True, params="p2")],
        }
        for name, runs in cases.items():
            self.assertTrue(S.summarise(runs)[2], name)
        self.assertTrue(S.summarise(roster(), fixtures=2)[2])

    def test_baseline(self):
        _, _, _, base = S.summarise(roster())
        self.assertEqual(S.summarise(roster(), baseline=base)[2], [])
        self.assertTrue(S.summarise(roster(history="changed"), baseline=base)[2])
        self.assertTrue(S.summarise(roster(key="k9"), baseline=base)[2])           # no baseline for the input
        b2 = {"k1|s|pl": {**base["k1|s|pl"], "params": "other"}}
        self.assertTrue(S.summarise(roster(), baseline=b2)[2])                    # frozen parameters differ
        # a converted fixture, mapped by its conversion manifest to the original's baseline
        self.assertTrue(S.summarise(roster(key="conv"), baseline=base)[2])
        self.assertEqual(S.summarise(roster(key="conv"), baseline=base, conversion={"conv|s|pl": "k1|s|pl"})[2], [])

    def test_partial_and_verifier_format(self):
        rs = roster()
        rs[3] = {k: v for k, v in rs[3].items() if k not in ("after", "reopen")}
        rs[3]["memory"] = {"intervals_gb": {"restore": 2, "run": 3, "save": 2}, "partial": True}
        rows, _, bad, _ = S.summarise(rs)                                    # no KeyError: reported
        self.assertTrue(any("partial" in b for b in bad))
        self.assertEqual(rows[0]["n"], 3)
        _, _, _, base = S.summarise(roster())
        old = {k: {**v, "verifier": 1} for k, v in base.items()}
        bad = S.summarise(roster(), baseline=old)[2]
        self.assertTrue(any("not comparable" in b for b in bad))
        v1 = roster()
        for r in v1:
            del r["after"]["verifier"]                                        # results from b268db5
        self.assertEqual(S.summarise(v1)[3]["k1|s|pl"]["verifier"], 1)

    def test_missing_fingerprint(self):
        rs = roster()
        for r in rs:
            del r["after"]["history_sha256"]
        rows, _, bad, _ = S.summarise(rs)
        self.assertTrue(any("lack the fingerprint" in b for b in bad))
        _, _, _, base = S.summarise(roster())
        hole = {k: {**v, "digest": None} for k, v in base.items()}
        self.assertTrue(any("baseline lacks" in b for b in S.summarise(roster(), baseline=hole)[2]))

    def test_one_missing_fingerprint_still_reports(self):
        import subprocess
        import sys
        with TemporaryDirectory() as t:
            rs = roster()
            del rs[0]["after"]["history_sha256"]
            for i, r in enumerate(rs):
                d = Path(t) / "res" / str(i)
                d.mkdir(parents=True)
                (d / "result.json").write_text(json.dumps(r))
            p = subprocess.run([sys.executable, "-m", "gates.bench_summary", str(Path(t) / "res"),
                                str(Path(t) / "s.md"), "--write-baseline", str(Path(t) / "b.json")],
                               capture_output=True, text=True, cwd=Path(__file__).resolve().parents[1])
            self.assertEqual(p.returncode, 1, p.stderr)
            self.assertIn("lack the fingerprint(s) history_sha256", (Path(t) / "s.md").read_text())
            self.assertNotIn("different states", (Path(t) / "s.md").read_text())
            self.assertFalse((Path(t) / "b.json").exists())

    def test_conversion_needs_baseline(self):
        import subprocess
        import sys
        with TemporaryDirectory() as t:
            for i, r in enumerate(roster(key="conv")):
                d = Path(t) / "res" / str(i)
                d.mkdir(parents=True)
                (d / "result.json").write_text(json.dumps(r))
            (Path(t) / "map.json").write_text(json.dumps({"conv|s|pl": "k1|s|pl"}))
            p = subprocess.run([sys.executable, "-m", "gates.bench_summary", str(Path(t) / "res"),
                                str(Path(t) / "s.md"), "--conversion", str(Path(t) / "map.json"),
                                "--write-baseline", str(Path(t) / "b.json")],
                               capture_output=True, text=True, cwd=Path(__file__).resolve().parents[1])
            self.assertNotEqual(p.returncode, 0)
            self.assertFalse((Path(t) / "b.json").exists())

    def test_no_baseline_from_a_failed_set(self):
        import subprocess
        import sys
        with TemporaryDirectory() as t:
            for i, r in enumerate(roster()[:2]):
                d = Path(t) / "res" / str(i)
                d.mkdir(parents=True)
                (d / "result.json").write_text(json.dumps(r))
            p = subprocess.run([sys.executable, "-m", "gates.bench_summary", str(Path(t) / "res"),
                                str(Path(t) / "s.md"), "--write-baseline", str(Path(t) / "b.json")],
                               capture_output=True, text=True, cwd=Path(__file__).resolve().parents[1])
            self.assertEqual(p.returncode, 1)
            self.assertFalse((Path(t) / "b.json").exists())

    def test_growth_projection(self):
        rs = roster(year=11157) + roster(year=13689, key="k2")
        for r in rs[4:]:
            r["run"]["s_per_year_mean"] *= 1.04
        rows, g, bad, _ = S.summarise(rs)
        self.assertEqual(g["delta"], 2532)
        self.assertAlmostEqual(g["projected_5000"], 1.04 ** (5000 / 2532) - 1)
        self.assertIn(": meets", S.fmt(rows, g, bad))
        for r in rs[4:]:
            r["run"]["s_per_year_mean"] *= 1.06 / 1.04
        rows, g, bad, _ = S.summarise(rs)
        self.assertIn("does not meet", S.fmt(rows, g, bad))


class Harness(unittest.TestCase):
    def test_peaks_intervals_and_failed_reset(self):
        # setup: reset checked (hwm 5 > rss 2: failed); restore: setup unavailable, reset checked (3, 3: fine);
        # finish: restore's peak read (7), then a last reset (1, 1)
        vals = iter([5.0, 2.0, 3.0, 3.0, 7.0, 1.0, 1.0])
        with mock.patch.object(T, "_status", lambda key: next(vals)), \
                mock.patch.object(Path, "write_text", lambda self, s: None):
            p = T.Peaks()
            p.boundary("setup")
            p.boundary("restore")
            out = p.finish()
        self.assertEqual(out["intervals_gb"], {"setup": None, "restore": 7.0})
        self.assertFalse(out["all_reset"])
        self.assertIsNone(out["peak_gb"])                                     # run and save were not measured

    def test_nan_reading_is_unavailable(self):
        vals = iter([1.0, 1.0, float("nan"), 1.0, 1.0])
        with mock.patch.object(T, "_status", lambda key: next(vals)), \
                mock.patch.object(Path, "write_text", lambda self, s: None):
            p = T.Peaks()
            p.boundary("restore")
            p.boundary("run")
        self.assertIsNone(p.intervals["restore"])

    def test_reset_refused(self):
        def refuse(self, s):
            raise OSError("not permitted")
        with mock.patch.object(Path, "write_text", refuse):
            p = T.Peaks()
            p.boundary("setup")
            p.boundary("restore")
        self.assertIsNone(p.intervals["setup"])
        out = {**p.intervals}
        self.assertIn("setup", out)

    def _bundle(self, d):
        d.mkdir()
        (d / "w4_s9.zip").write_bytes(b"archive")
        (d / "w4_s9.planet").write_bytes(pickle.dumps(types.SimpleNamespace(fingerprint="f")))
        (d / "w4_s9.json").write_text(json.dumps({"archive_sha256": bench_check.sha(d / "w4_s9.zip"), "t": 1}))
        (d / "SHA256SUMS").write_text("".join(f"{bench_check.sha(d / f)}  {f}\n" for f in bench_check.FILES))
        (d / "PROVENANCE.json").write_text(json.dumps({"stage": 3, "year": 9103, "run": 1, "chain": ["1"]}))

    def test_verify_and_changed_files(self):
        with TemporaryDirectory() as t:
            d = Path(t) / "f"
            self._bundle(d)
            rec = T.verify(d)
            self.assertIn("w4_s9.zip", rec["input_sha256"])
            (d / "w4_s9.zip").write_bytes(b"archivX")                         # same size, new time
            with self.assertRaises(SystemExit):
                T.time_window(d, Path(t) / "o.json", 1, "", False)
            self._bundle(Path(t) / "g")
            m = json.loads((Path(t) / "g" / "w4_s9.json").read_text())
            m["archive_sha256"] = "0" * 64
            (Path(t) / "g" / "w4_s9.json").write_text(json.dumps(m))
            p = Path(t) / "g"
            (p / "SHA256SUMS").write_text("".join(f"{bench_check.sha(p / f)}  {f}\n" for f in bench_check.FILES))
            with self.assertRaises(SystemExit):                                # the sidecar names another archive
                T.verify(p)

    def test_history_hash_sees_old_events(self):
        from origins import persist
        from origins.frozen import thaw
        from tests.test_m0 import world
        w = world(years=15)
        self.assertGreater(len(w.events), 2)
        before = T.history_hashes(w)
        d0 = persist.digest(w)
        e = w.events[0]
        self.assertLess(e["t"], w.t - 10 * 4)                                 # older than the digest's window
        e = thaw(e)                                                           # (sealed: replaced behind the store's back)
        e["data"]["note"] = "edited"                                          # an old event, outside the recent window
        w.events._hot[0] = e
        self.assertEqual(persist.digest(w), d0)                               # the digest does not see it
        self.assertNotEqual(T.history_hashes(w)["history_sha256"], before["history_sha256"])
        w2 = copy.deepcopy(w)
        self.assertEqual(T.history_hashes(w2), T.history_hashes(w))


if __name__ == "__main__":
    unittest.main()
