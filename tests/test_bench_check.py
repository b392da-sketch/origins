"""The benchmark chain's checks (gates/bench_check.py; Codex review 055)."""
import json
import pickle
import subprocess
import sys
import types
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from gates import bench_check as B

ROOT = Path(__file__).resolve().parents[1]


def bundle(d, year=9049, env=None, fp=B.REF_PLANET):
    d.mkdir(parents=True, exist_ok=True)
    (d / "w4_s9.zip").write_bytes(b"archive")
    (d / "w4_s9.json").write_text(json.dumps({"year": year, "archive_sha256": B.sha(d / "w4_s9.zip"),
                                              "probe": {"stage_envs": [env or dict(B.REF_ENV)]}}))
    (d / "w4_s9.planet").write_bytes(pickle.dumps(types.SimpleNamespace(fingerprint=fp)))


def run(*a):
    return subprocess.run([sys.executable, str(ROOT / "gates" / "bench_check.py"), *map(str, a)],
                          capture_output=True, text=True, cwd=ROOT)


LOG_OK = "w4 s9: year 9000, 5,030,609 people, x"   # not a full line: ignored
REF = ROOT / "gates" / "requests" / "bench_reference.tsv"


def line(y):
    for l in REF.read_text().splitlines():
        r = l.split("\t")
        if int(r[0]) == y:
            return f"w4 s9: year {y}, {int(r[1]):,} people, {int(r[2]):,} events, {int(r[3]):,} bands living\n"


class BenchCheck(unittest.TestCase):
    def test_chain(self):
        with TemporaryDirectory() as t:
            d, log = Path(t) / "c", Path(t) / "log"
            bundle(d, 8101)
            log.write_text(line(8000))
            r = run("verify-out", d, log, 1, "a" * 40, 11, "", REF)
            self.assertEqual(r.returncode, 0, r.stdout)
            self.assertEqual(json.loads((d / "PROVENANCE.json").read_text())["progress_lines_matched"], 1)
            self.assertEqual(run("verify-in", d, 2, "a" * 40).returncode, 0)
            self.assertNotEqual(run("verify-in", d, 3, "a" * 40).returncode, 0)        # wrong stage
            self.assertNotEqual(run("verify-in", d, 2, "b" * 40).returncode, 0)        # wrong commit
            bundle(d, 8662)                                                             # stage 2 saved over it
            log.write_text("")
            self.assertEqual(run("verify-out", d, log, 2, "a" * 40, 12, 11, REF).returncode, 0)
            bundle(d, 8500)                                                             # earlier than incoming
            self.assertNotEqual(run("verify-out", d, log, 3, "a" * 40, 13, 12, REF).returncode, 0)

    def test_failures(self):
        with TemporaryDirectory() as t:
            log = Path(t) / "log"
            log.write_text(line(9000).replace("people", "people").replace(" bands", "0 bands"))
            for k, kw in (("progress", {}), ("env", {"env": {**B.REF_ENV, "numpy": "2.5.6"}}),
                          ("planet", {"fp": "0" * 16})):
                d = Path(t) / k
                bundle(d, 9049, **kw)
                if k != "progress":
                    log.write_text("")
                self.assertNotEqual(run("verify-out", d, log, 1, "a" * 40, 1, "", REF).returncode, 0, k)
            d = Path(t) / "nofile"
            bundle(d)
            (d / "w4_s9.planet").unlink()
            log.write_text("")
            self.assertNotEqual(run("verify-out", d, log, 1, "a" * 40, 1, "", REF).returncode, 0)
            d = Path(t) / "changed"
            bundle(d, 8101)
            run("verify-out", d, log, 1, "a" * 40, 1, "", REF)
            (d / "w4_s9.zip").write_bytes(b"other")
            self.assertNotEqual(run("verify-in", d, 2, "a" * 40).returncode, 0)

    def test_bootstrap(self):
        with TemporaryDirectory() as t:
            d, log = Path(t) / "c", Path(t) / "log"
            bundle(d, 8101)
            (d / "SHA256SUMS").write_text("".join(f"{B.sha(d / f)}  {f}\n" for f in B.FILES))
            log.write_text("2026-12-12T10:00:00Z " + line(8000))
            self.assertNotEqual(run("verify-in", d, 2, "a" * 40, "999", log).returncode, 0)   # not the run named
            r = run("verify-in", d, 2, "a" * 40, B.BOOTSTRAP_RUN, log)
            self.assertEqual(r.returncode, 0, r.stdout)
            self.assertEqual(json.loads((d / "PROVENANCE.json").read_text())["stage"], 1)


if __name__ == "__main__":
    unittest.main()
