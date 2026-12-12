"""Checks for the scale benchmark's checkpoint chain (.github/workflows/bench.yml; Codex review 055).

    python ctl/gates/bench_check.py verify-in  <ckpt dir> <stage> <ref> [<prev run> <prev log>]
    python ctl/gates/bench_check.py verify-out <ckpt dir> <log> <stage> <ref> <run id> <prev run> <reference tsv>

verify-in, before a stage runs: the incoming bundle has its three files (archive, sidecar, saved planet), they match
its SHA256SUMS, and its PROVENANCE.json names the previous stage of the same chain and commit.

verify-out, after a stage saved: the bundle is whole; every stage's environment in the sidecar is G4a run 2's
(Python, NumPy, arithmetic recipe and fingerprint, parameter digest); the saved planet is run 2's; every 500-year
progress line in the stage's log equals run 2's at that year (people, events, bands); the checkpoint year is later than
the incoming one. It then writes SHA256SUMS and PROVENANCE.json beside the files. Run from the simulation checkout
(the saved planet is unpickled with its own code). Any failure exits non-zero, so nothing is uploaded or started.
"""
import hashlib
import json
import pickle
import re
import sys
from pathlib import Path

FILES = ("w4_s9.zip", "w4_s9.json", "w4_s9.planet")
REF_ENV = {"python": "3.13.18", "numpy": "2.5.5", "arith": "3fdd0a42c607b327", "arith_recipe": 2,
           "params": "d829a64b8b19756a"}            # all 24 stages of run 47519964342, planet 4 seed 9 (its record)
REF_PLANET = "8bca73700ef39490"
BOOTSTRAP_RUN = "48954250701"                       # stage 1, started on the first version of bench.yml
LINE = re.compile(r"w4 s9: year (\d+), ([\d,]+) people, ([\d,]+) events, ([\d,]+) bands living")


def fail(msg):
    print(f"BENCH CHECK FAILED: {msg}", flush=True)
    sys.exit(1)


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def whole(d):
    missing = [f for f in FILES if not (d / f).is_file()]
    if missing:
        fail(f"bundle in {d} lacks {', '.join(missing)}")


def verify_in(d, stage, ref, prev="", log=""):
    whole(d)
    sums = d / "SHA256SUMS"
    prov = d / "PROVENANCE.json"
    if stage == 2 and prev == BOOTSTRAP_RUN and sums.is_file() and not prov.is_file():
        # stage 1 ran on the first version of bench.yml, which wrote no PROVENANCE.json and checked nothing: its
        # bundle and log are checked here in full instead, once (Codex review 055)
        listed = dict(reversed(l.split()) for l in sums.read_text().splitlines() if l.strip())
        for f in FILES:
            if listed.get(f) != sha(d / f):
                fail(f"stage 1's {f} is missing from or does not match its SHA256SUMS")
        year, seen = check_bundle(d, log)
        prov.write_text(json.dumps({"stage": 1, "year": year, "from_year": None, "ref": ref, "run": prev,
                                    "prev_run": None, "progress_lines_matched": seen,
                                    "note": "checked by stage 2 (first workflow version)"}, indent=1))
        print(f"stage 1's bundle verified by stage 2: year {year}, {seen} progress line(s) equal run 2's", flush=True)
        return year
    if not sums.is_file() or not prov.is_file():
        fail("incoming bundle has no SHA256SUMS or PROVENANCE.json")
    listed = dict(reversed(l.split()) for l in sums.read_text().splitlines() if l.strip())
    if sorted(listed) != sorted(FILES):
        fail(f"SHA256SUMS lists {sorted(listed)}, not {sorted(FILES)}")
    for f in FILES:
        if sha(d / f) != listed[f]:
            fail(f"{f} does not match SHA256SUMS")
    p = json.loads(prov.read_text())
    if int(p["stage"]) != stage - 1:
        fail(f"incoming checkpoint is stage {p['stage']}, not stage {stage - 1}")
    if p["ref"] != ref:
        fail(f"incoming checkpoint was made at {p['ref']}, not {ref}")
    if int(json.loads((d / "w4_s9.json").read_text())["year"]) != int(p["year"]):
        fail("sidecar year differs from PROVENANCE.json")
    print(f"incoming bundle verified: stage {p['stage']}, year {p['year']}, run {p['run']}", flush=True)
    return int(p["year"])


def check_bundle(d, log, reftsv=None):
    """The sidecar's environments, the saved planet, the archive's hash and the log's progress lines against run 2."""
    whole(d)
    meta = json.loads((d / "w4_s9.json").read_text())
    envs = meta["probe"].get("stage_envs", [])
    if not envs:
        fail("sidecar records no stage environment")
    for i, e in enumerate(envs):
        bad = {k: (e.get(k), v) for k, v in REF_ENV.items() if e.get(k) != v}
        if bad:
            fail(f"stage environment {i} differs from run 2's: {bad}")
    fp = pickle.loads((d / "w4_s9.planet").read_bytes()).fingerprint
    if fp != REF_PLANET:
        fail(f"saved planet fingerprint {fp}, run 2's {REF_PLANET}")
    if meta.get("archive_sha256") and meta["archive_sha256"] != sha(d / "w4_s9.zip"):
        fail("archive does not match the sidecar's sha256")
    reftsv = reftsv or Path(__file__).resolve().parent / "requests" / "bench_reference.tsv"
    ref_rows = {int(r[0]): tuple(int(x) for x in r[1:4])
                for r in (l.split("\t") for l in Path(reftsv).read_text().splitlines() if l.strip())}
    seen = set()
    for m in LINE.finditer(Path(log).read_text(errors="replace")):
        y, got = int(m.group(1)), tuple(int(m.group(k).replace(",", "")) for k in (2, 3, 4))
        if y in ref_rows:
            if got != ref_rows[y]:
                fail(f"year {y}: (people, events, bands) {got}, run 2 {ref_rows[y]}")
            seen.add(y)
    return int(meta["year"]), len(seen)


def verify_out(d, log, stage, ref, run, prev, reftsv):
    year, seen = check_bundle(d, log, reftsv)
    prev_year = None
    old = d / "PROVENANCE.json"
    if old.is_file():                                    # the incoming bundle's, still here: the stage restored it
        prev_year = int(json.loads(old.read_text())["year"])
        if year <= prev_year:
            fail(f"checkpoint year {year} is not later than the incoming {prev_year}")
    elif stage != 1:
        fail("a later stage without the incoming PROVENANCE.json")
    (d / "SHA256SUMS").write_text("".join(f"{sha(d / f)}  {f}\n" for f in FILES))
    (d / "PROVENANCE.json").write_text(json.dumps({"stage": stage, "year": year, "from_year": prev_year,
                                                   "ref": ref, "run": run, "prev_run": prev or None,
                                                   "progress_lines_matched": seen}, indent=1))
    print(f"stage {stage} verified: year {year} (from {prev_year}), environments and planet as run 2's, "
          f"{seen} progress line(s) equal run 2's", flush=True)


if __name__ == "__main__":
    a = sys.argv
    if a[1] == "verify-in":
        verify_in(Path(a[2]), int(a[3]), a[4], *a[5:7])
    elif a[1] == "verify-out":
        verify_out(Path(a[2]), a[3], int(a[4]), a[5], a[6], a[7], a[8])
    else:
        fail(f"unknown command {a[1]}")
