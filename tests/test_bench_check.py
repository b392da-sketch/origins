"""The benchmark chain's checks (gates/bench_check.py; Codex review 055 and its recheck). Run as the workflow runs
them: the script from a separate control copy (ctl/gates), from the simulation checkout, with no PYTHONPATH, on a
real origins.worldgen.Planet pickle."""
import json
import os
import pickle
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from gates import bench_check as B
from origins.worldgen import Planet

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / "gates" / "requests" / "bench_reference.tsv"
SHA = "a" * 40
ROWS = {int(r[0]): r[1:4] for r in (l.split("\t") for l in REF.read_text().splitlines() if l.strip())}


def bundle(d, year=9049, env=None, fp=B.REF_PLANET):
    d.mkdir(parents=True, exist_ok=True)
    (d / "w4_s9.zip").write_bytes(b"archive")
    (d / "w4_s9.json").write_text(json.dumps({"year": year, "archive_sha256": B.sha(d / "w4_s9.zip"),
                                              "probe": {"stage_envs": [env or dict(B.REF_ENV)]}}))
    p = Planet.__new__(Planet)
    p.fingerprint = fp
    (d / "w4_s9.planet").write_bytes(pickle.dumps(p, protocol=4))


def log(path, lo, hi, prefix="", alter=None):
    """run 2's progress lines for years after lo up to hi, as the worker prints them."""
    out = []
    for y in sorted(ROWS):
        if lo < y <= hi:
            pe, ev, ba = (int(x) for x in ROWS[y])
            if alter == y:
                ba += 1
            out.append(f"{prefix}w4 s9: year {y}, {pe:,} people, {ev:,} events, {ba:,} bands living, x\n")
    path.write_text("".join(out))
    return path


class BenchCheck(unittest.TestCase):
    def setUp(self):
        self.t = TemporaryDirectory()
        self.tmp = Path(self.t.name)
        ctl = self.tmp / "ctl" / "gates"
        ctl.mkdir(parents=True)
        shutil.copy(ROOT / "gates" / "bench_check.py", ctl)
        (ctl / "requests").mkdir()
        shutil.copy(REF, ctl / "requests")
        self.script = ctl / "bench_check.py"

    def tearDown(self):
        self.t.cleanup()

    def run_(self, *a):
        env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
        return subprocess.run([sys.executable, str(self.script), *map(str, a)], capture_output=True, text=True,
                              cwd=ROOT, env=env)

    def test_chain(self):
        d = self.tmp / "c"
        bundle(d, 8101)
        r = self.run_("verify-out", d, log(self.tmp / "l1", 0, 8101), 1, SHA, 11, "", REF)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(json.loads((d / "PROVENANCE.json").read_text())["progress_lines_matched"], 16)
        self.assertEqual(self.run_("verify-in", d, 2, SHA, 11).returncode, 0)
        self.assertEqual(json.loads((d / "PROVENANCE.json").read_text())["chain"], ["11"])
        self.assertNotEqual(self.run_("verify-in", d, 3, SHA, 11).returncode, 0)        # wrong stage
        self.assertNotEqual(self.run_("verify-in", d, 2, "b" * 40, 11).returncode, 0)   # wrong commit
        self.assertNotEqual(self.run_("verify-in", d, 2, SHA, 99).returncode, 0)        # wrong run
        bundle(d, 8662)                                                                  # stage 2 saved over it
        r = self.run_("verify-out", d, log(self.tmp / "l2", 8101, 8662), 2, SHA, 12, 11, REF)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual(json.loads((d / "PROVENANCE.json").read_text())["chain"], ["11", "12"])
        bundle(d, 8800)                                       # a stage between two 500-year lines needs none
        self.assertEqual(self.run_("verify-out", d, log(self.tmp / "l3", 8662, 8800), 3, SHA, 13, 12, REF).returncode, 0)
        bundle(d, 8700)                                                                  # earlier than incoming
        self.assertNotEqual(self.run_("verify-out", d, self.tmp / "l3", 4, SHA, 14, 13, REF).returncode, 0)

    def test_missing_lines(self):
        d = self.tmp / "c"
        bundle(d, 8101)
        empty = self.tmp / "empty"
        empty.write_text("")
        self.assertNotEqual(self.run_("verify-out", d, empty, 1, SHA, 1, "", REF).returncode, 0)
        cut = log(self.tmp / "cut", 0, 7600)                                             # lacks year 8,000
        self.assertNotEqual(self.run_("verify-out", d, cut, 1, SHA, 1, "", REF).returncode, 0)

    def test_failures(self):
        full = log(self.tmp / "full", 0, 9049)
        for k, kw, lg in (("progress", {}, log(self.tmp / "bad", 0, 9049, alter=9000)),
                          ("env", {"env": {**B.REF_ENV, "numpy": "2.5.6"}}, full),
                          ("planet", {"fp": "0" * 16}, full)):
            d = self.tmp / k
            bundle(d, 9049, **kw)
            self.assertNotEqual(self.run_("verify-out", d, lg, 1, SHA, 1, "", REF).returncode, 0, k)
        d = self.tmp / "nofile"
        bundle(d)
        (d / "w4_s9.planet").unlink()
        self.assertNotEqual(self.run_("verify-out", d, full, 1, SHA, 1, "", REF).returncode, 0)
        d = self.tmp / "changed"
        bundle(d, 9049)
        self.assertEqual(self.run_("verify-out", d, full, 1, SHA, 1, "", REF).returncode, 0)
        (d / "w4_s9.zip").write_bytes(b"other")
        self.assertNotEqual(self.run_("verify-in", d, 2, SHA, 1).returncode, 0)

    def test_bootstrap(self):
        d = self.tmp / "c"
        bundle(d, 8101)
        (d / "SHA256SUMS").write_text("".join(f"{B.sha(d / f)}  {f}\n" for f in B.FILES))
        lg = log(self.tmp / "job", 0, 8101, prefix="2026-12-12T10:00:00.0Z ")
        with open(lg, "a") as f:
            f.write(f"2026-12-12T05:00:00Z /usr/bin/git checkout --progress --force {SHA}\n")
        self.assertNotEqual(self.run_("verify-in", d, 2, SHA, "999", lg).returncode, 0)   # not the run named
        self.assertNotEqual(self.run_("verify-in", d, 2, "c" * 40, B.BOOTSTRAP_RUN, lg).returncode, 0)  # other SHA
        empty = self.tmp / "empty"
        empty.write_text(f"checkout {SHA}\n")
        self.assertNotEqual(self.run_("verify-in", d, 2, SHA, B.BOOTSTRAP_RUN, empty).returncode, 0)  # no lines
        r = self.run_("verify-in", d, 2, SHA, B.BOOTSTRAP_RUN, lg)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        p = json.loads((d / "PROVENANCE.json").read_text())
        self.assertEqual((p["stage"], p["progress_lines_matched"], p["run"]), (1, 16, B.BOOTSTRAP_RUN))

    def test_fixtures(self):
        ls = self.tmp / "a.tsv"
        ls.write_text("bench-ckpt-s1-y8101\t1\t10\nbench-ckpt-s3-y9049\t3\t30\nbench-ckpt-s11-y11157\t11\t110\n"
                      "bench-ckpt-s23-y13689\t23\t230\nbench-log-s1\t1\t11\n")
        out = self.tmp / "F.json"
        self.assertEqual(self.run_("fixtures", ls, out).returncode, 0)
        self.assertEqual([f["year"] for f in json.loads(out.read_text())], [9049, 11157, 13689])
        ls.write_text("bench-ckpt-s3-y9049\t3\t30\nbench-ckpt-s12-y11600\t12\t120\nbench-ckpt-s23-y13689\t23\t230\n")
        self.assertNotEqual(self.run_("fixtures", ls, out).returncode, 0)                # 11,000 window missed
        # another chain's checkpoint in the 11,000 window is not taken
        ls.write_text("bench-ckpt-s3-y9049\t3\t30\nbench-ckpt-s11-y11157\t911\t110\nbench-ckpt-s23-y13689\t23\t230\n")
        prov = self.tmp / "P.json"
        prov.write_text(json.dumps({"chain": ["1", "3", "11", "23"]}))
        self.assertNotEqual(self.run_("fixtures", ls, out, prov).returncode, 0)
        prov.write_text(json.dumps({"chain": ["1", "3", "911", "23"]}))
        self.assertEqual(self.run_("fixtures", ls, out, prov).returncode, 0)


if __name__ == "__main__":
    unittest.main()
