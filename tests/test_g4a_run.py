"""Faults found by the G4a run itself (run 47338682252, 5 December 2026)."""
import unittest

from origins.state import World
from origins.worldgen import generate
from origins.sim import bands, groups


def world():
    return World.new(1, 1, generate(1))


class GhostGroup(unittest.TestCase):
    """Planet 2 seed 3 and planet 5 seed 9 stopped in stage 1: 'group rows [...] hold people but their bands have
    ended'. In fission_and_merge a group that was empty when the pass began, and was joined by people moving in from a
    neighbouring group earlier in the same pass (groups.transfer), was ended as 'no surviving members' with them
    inside, from the size taken at the start. Reproduced on planet 5 seed 9 at tick 10551 (year 2638): band 79958
    ended with 29 people in its group row; the next births pass raised. Before the per-band rows were folded
    (November 2026) nothing raised: such people lived on in a row with no band."""

    def test_a_band_with_people_in_its_group_row_does_not_end(self):
        w = world()
        b = w.living_bands()[0]
        groups.fold(w, b)
        self.assertGreater(w.groups.total(b.group), 0)
        with self.assertRaises(RuntimeError):
            bands.end_band(w, b, "no surviving members")
        self.assertTrue(b.alive)

    def test_a_group_joined_after_the_pass_began_lives_on(self):
        w = world()
        b = w.living_bands()[0]
        groups.fold(w, b)
        n = w.groups.total(b.group)
        ids, pos = w.live_index()
        real = w.live_sizes

        calls = []

        def stale():                       # the fission pass's sizes, taken as it began: b empty, before people
            out = real().copy()            # moved in; the merge pass that follows reads them afresh
            if not calls:
                out[pos[b.id]] = 0.0
            calls.append(1)
            return out
        w.live_sizes = stale
        try:
            bands.fission_and_merge(w)
        finally:
            del w.live_sizes
        self.assertTrue(b.alive)
        self.assertEqual(w.groups.total(b.group), n)
        rows = w.groups.rows()
        live = {x.id for x in w.living_bands()}
        held = rows[(w.groups.F[rows].sum(1) + w.groups.M[rows].sum(1)) > 0]
        self.assertTrue(all(int(w.groups.band[r]) in live for r in held))   # nobody in a row without a band


if __name__ == "__main__":
    unittest.main()


class Review050(unittest.TestCase):
    """Codex review 050: a group row holding people whose band has ended passed every check (finding 1), and
    live_sizes credited it to the last living band."""

    def _ghost(self):
        w = world()
        b = w.living_bands()[0]
        groups.fold(w, b)
        n = w.groups.total(b.group)
        b.alive = False                        # ended with its people inside, as the old fission pass could
        w.bands_changed()
        return w, b, n

    def test_people_in_an_ended_bands_group_row_are_an_invariant_failure(self):
        from origins.sim import observe
        w, b, n = self._ghost()
        self.assertGreater(n, 0)
        before = len(w.invariant_failures)
        observe.begin_tick(w)
        observe.end_tick(w)
        self.assertTrue(any("group rows of ended bands" in f for f in w.invariant_failures[before:]))

    def test_live_sizes_does_not_credit_them_to_another_band(self):
        w, b, n = self._ghost()
        with self.assertRaises(RuntimeError):
            w.live_sizes()

    def test_a_clean_world_passes(self):
        from origins.sim import observe
        w = world()
        groups.fold(w, w.living_bands()[0])
        before = len(w.invariant_failures)
        observe.begin_tick(w)
        observe.end_tick(w)
        self.assertEqual(w.invariant_failures[before:], [])


class Recheck050(unittest.TestCase):
    """Codex's recheck of review 050."""

    def test_1_a_record_written_without_a_tick_still_checks_owners(self):
        from gates import g2, g4
        w = world()
        b = w.living_bands()[0]
        groups.fold(w, b)
        b.alive = False                               # an old checkpoint's ghost, continued with nothing left to run
        w.bands_changed()
        import json
        import tempfile
        from pathlib import Path
        pr = g2.new_probe()
        pr["arm"] = ""
        out, g4.OUT = g4.OUT, Path(tempfile.mkdtemp())
        try:
            try:
                g4.finish(w, 1, 1, 0.0, pr, "")
            except RuntimeError as e:                 # a writer that stops on it is as good as one that records it
                self.assertIn("not living", str(e))
                return
            rec = json.loads((g4.OUT / "run_w1_s1.json").read_text())
        finally:
            g4.OUT = out
        self.assertGreater(rec["invariant_failures"], 0)
        self.assertTrue(any("group rows of ended bands" in f for f in rec["invariant_examples"]))

    def test_2_a_negative_owner_id_is_not_counted_under_another_band(self):
        w = world()
        b = w.living_bands()[0]
        groups.fold(w, b)
        w.groups.band[b.group] = -1
        with self.assertRaises(RuntimeError):
            w.live_sizes()


class Recheck051(unittest.TestCase):
    """Codex's recheck of review 051: three reporter edge cases."""

    def test_3_an_empty_traceability_sample_is_not_a_pass(self):
        import inspect
        from gates import g2_report
        src = inspect.getsource(g2_report)
        self.assertIn("(chk == res) if chk > 0 else None", src)

    def test_4_the_ceiling_is_computed_from_the_run(self):
        import numpy as np
        from gates import g4_report as R
        # Codex's case: 95 rows at 100 people with no invention, 5 at 1,000 with one: a perfect ordering
        rows = [[1000, b, 0, 100, 0, 0, 1, 0, 0.0] for b in range(95)] + \
               [[1000, 95 + b, 0, 1000, 0, 0, 1, 0, 0.0] for b in range(5)]
        inv = {(95 + b, 1000): 1 for b in range(5)}
        real_rows, real_by = R._rows, R._by_century
        R._rows, R._by_century = (lambda r: rows), (lambda r: (inv, {}))
        try:
            self.assertAlmostEqual(R.invention_ceiling({}), 1.0, places=6)
            self.assertAlmostEqual(R.invention_rho({}, 3)[0], 1.0, places=6)
        finally:
            R._rows, R._by_century = real_rows, real_by

    def test_5_an_upper_bound_in_the_band_does_not_pass(self):
        import inspect
        from gates import g3_report
        src = inspect.getsource(g3_report)
        self.assertIn("ok7 = (False if min(shares) < 0.02 or float(np.median(shares)) < 0.05 else None)", src)


class Recheck051b(unittest.TestCase):
    """Codex's second recheck of review 051, finding 1: an unmeasured G2 check became an inherited PASS."""

    def _row1(self, g2_rows):
        import json
        from pathlib import Path
        from gates import g2_report, g3_report
        r = json.loads((Path(__file__).resolve().parent / "fixtures" / "g4_small_record.json").read_text())
        table = "| Check | Result | Evidence |\n|---|---|---|\n" + "\n".join(g2_rows)
        real = g2_report.report
        g2_report.report = lambda *a, **k: table
        try:
            txt = g3_report.report(None, records=[r])
        finally:
            g2_report.report = real
        return next(l for l in txt.splitlines() if l.startswith("| 1."))

    def test_unmeasured_is_not_a_pass_and_a_failure_still_wins(self):
        passing = ["| 1. M0 and M1 still hold | PASS | x |", "| 11. Speed | — | y |"]
        self.assertIn("| PASS |", self._row1(passing))
        empty = passing + ["| 10. Traceable transition | — | 0 of 0 |"]
        row = self._row1(empty)
        self.assertIn("| — |", row)                         # (PASS, "all pass", before)
        self.assertIn("unmeasured: 10. Traceable transition", row)
        self.assertIn("| FAIL |", self._row1(empty + ["| 2. Farming needs its conditions | FAIL | z |"]))


class Review053(unittest.TestCase):
    """Codex review 053, finding 1: the re-score scripts must refuse partial or stale inputs."""

    ROOT = __import__("pathlib").Path(__file__).resolve().parent.parent

    def _run(self, *args):
        import subprocess
        import sys
        return subprocess.run([sys.executable, "-I", *map(str, args)], capture_output=True, text=True)

    def test_the_scorer_refuses_an_incomplete_roster(self):
        import json
        import tempfile
        import numpy as np
        from pathlib import Path
        d = Path(tempfile.mkdtemp())
        rows = np.array([[100, b, float(b), 0, 1.0 if b > 15 else 0.0] for b in range(25)])
        for s in range(1, 6):                          # 5 main histories, not the 50 the request names
            np.savez(d / f"run_w1_s{s}.npz", rows=rows, planet=1, seed=s, arm="", missing=0, nonfinite=0,
                     source=f"run_w1_s{s}.json.gz", source_sha256="0" * 64)
        req = d / "req.json"
        req.write_text(json.dumps({"planets": "1-5", "seeds": "1-10", "arms": {"nopop": "1-4"}}))
        man = d / "records.tsv"
        man.write_text("".join(f"run_w1_s{s}.json.gz\t1\t{'0' * 64}\n" for s in range(1, 6)))
        p = self._run(self.ROOT / "gates" / "g4a_rescore.py", d, req, man)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("roster is incomplete", p.stderr)
        self.assertNotIn("PASS", p.stdout)

    def test_the_scorer_refuses_an_extraction_without_its_source(self):
        import json
        import tempfile
        import numpy as np
        from pathlib import Path
        d = Path(tempfile.mkdtemp())
        np.savez(d / "run_w1_s1.npz", rows=np.zeros((0, 5)), planet=1, seed=1, arm="", missing=0, nonfinite=0)
        req = d / "req.json"
        req.write_text(json.dumps({"planets": "1", "seeds": "1", "arms": {"nopop": "1"}}))
        man = d / "records.tsv"
        man.write_text(f"run_w1_s1.json.gz\t1\t{'0' * 64}\n")
        p = self._run(self.ROOT / "gates" / "g4a_rescore.py", d, req, man)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("manifest-checked", p.stderr)

    def test_the_extractor_checks_the_manifest_and_refuses_a_used_folder(self):
        import gzip
        import hashlib
        import json
        import tempfile
        from pathlib import Path
        src, out = Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp())
        b = gzip.compress(json.dumps({"census": [], "census_counts": [], "end_year": 100}).encode())
        (src / "run_w1_s1.json.gz").write_bytes(b)
        man = src / "records.tsv"
        man.write_text(f"run_w1_s1.json.gz\t{len(b)}\t{'0' * 64}\n")          # a wrong digest
        p = self._run(self.ROOT / "gates" / "g4a_rescore_extract.py", src, man, out)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("does not match the manifest", p.stderr)
        man.write_text(f"run_w1_s1.json.gz\t{len(b)}\t{hashlib.sha256(b).hexdigest()}\n")
        (out / "stale.npz").write_bytes(b"x")                                 # a folder already used
        p = self._run(self.ROOT / "gates" / "g4a_rescore_extract.py", src, man, out)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("not empty", p.stderr)



class Recheck053(unittest.TestCase):
    """Codex's recheck of review 053: the scorer's roster, digests and empty case; the extractor's record identity."""

    ROOT = __import__("pathlib").Path(__file__).resolve().parent.parent

    def _run(self, *args):
        import subprocess
        import sys
        return subprocess.run([sys.executable, "-I", *map(str, args)], capture_output=True, text=True)

    def _roster(self, rows_of, extra=(), digest=lambda name: __import__("hashlib").sha256(name.encode()).hexdigest()):
        """The 50 main and 20 nopop histories of a small request, each with rows_of(arm, planet, seed), and a
        manifest whose digests the extractions carry."""
        import json
        import tempfile
        import numpy as np
        from pathlib import Path
        d = Path(tempfile.mkdtemp())
        keys = [("", p, s) for p in range(1, 6) for s in range(1, 11)] + \
               [("nopop", p, s) for p in range(1, 6) for s in range(1, 5)] + list(extra)
        man = []
        for a, p, s in keys:
            name = f"run_w{p}_s{s}{'_' + a if a else ''}.json.gz"
            man.append(f"{name}\t1\t{digest(name)}\n")
            np.savez(d / (name[:-8] + ".npz"), rows=rows_of(a, p, s), planet=p, seed=s, arm=a, missing=0,
                     nonfinite=0, source=name, source_sha256=digest(name))
        req = d / "req.json"
        req.write_text(json.dumps({"planets": "1-5", "seeds": "1-10", "arms": {"nopop": "1-4"}}))
        mf = d / "records.tsv"
        mf.write_text("".join(man))
        return d, req, mf

    @staticmethod
    def _stratum(bottom, top):
        """One comparable stratum of 100 rows: `bottom` inventions in the lowest fifth, `top` in the highest."""
        import numpy as np
        y = np.zeros(100)
        y[:bottom] = 1
        y[99 - top + 1:] = 1 if top else 0
        return np.column_stack([np.full(100, 100.0), np.arange(100.0), np.arange(100.0), np.zeros(100), y])

    def test_1_an_extra_history_is_refused(self):
        d, req, mf = self._roster(lambda a, p, s: self._stratum(1, 2))
        self.assertIn("VERDICT: PASS", self._run(self.ROOT / "gates" / "g4a_rescore.py", d, req, mf).stdout)
        d, req, mf = self._roster(lambda a, p, s: self._stratum(20, 0) if s == 11 else self._stratum(1, 2),
                                  extra=[("", 1, 11)])
        p = self._run(self.ROOT / "gates" / "g4a_rescore.py", d, req, mf)
        self.assertNotEqual(p.returncode, 0)                  # (FAIL at R = 1.4595 before)
        self.assertIn("outside the request's roster", p.stderr)

    def test_2_a_digest_must_be_the_manifests(self):
        d, req, mf = self._roster(lambda a, p, s: self._stratum(1, 2))
        mf.write_text(mf.read_text().replace("run_w1_s1.json.gz\t1\t", "run_w1_s1.json.gz\t1\tX", 1))
        p = self._run(self.ROOT / "gates" / "g4a_rescore.py", d, req, mf)
        self.assertNotEqual(p.returncode, 0)                  # (64 zeros were enough before)
        self.assertIn("manifest's digest", p.stderr)

    def test_2_the_extractor_checks_the_record_itself(self):
        import gzip
        import hashlib
        import json
        import tempfile
        from pathlib import Path
        src, out = Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp()) / "rows"
        b = gzip.compress(json.dumps({"world_seed": 2, "run_seed": 7, "arm": "nopop", "status": "running",
                                      "census": [], "census_counts": [], "end_year": 100}).encode())
        (src / "run_w1_s1.json.gz").write_bytes(b)
        man = src / "records.tsv"
        man.write_text(f"run_w1_s1.json.gz\t{len(b)}\t{hashlib.sha256(b).hexdigest()}\n")
        p = self._run(self.ROOT / "gates" / "g4a_rescore_extract.py", src, man, out)
        self.assertNotEqual(p.returncode, 0)                  # (emitted as planet 1 seed 1 main before)
        self.assertIn("records planet 2 seed 7", p.stderr)

    def test_3_no_measurable_history_is_insufficient_evidence(self):
        import numpy as np
        d, req, mf = self._roster(lambda a, p, s: np.zeros((0, 5)))
        p = self._run(self.ROOT / "gates" / "g4a_rescore.py", d, req, mf)
        self.assertEqual(p.returncode, 0, p.stderr)           # (ValueError before)
        self.assertIn("VERDICT: INSUFFICIENT EVIDENCE", p.stdout)

    def test_4_the_table_holds_every_fifth(self):
        d, req, mf = self._roster(lambda a, p, s: self._stratum(1, 2))
        t = d / "t.tsv"
        self._run(self.ROOT / "gates" / "g4a_rescore.py", d, req, mf, t)
        head, first = t.read_text().splitlines()[:2]
        self.assertIn("events by fifth (1..5)", head)
        self.assertEqual(first.split("\t")[6], "1.0000 0.0000 0.0000 0.0000 2.0000")
