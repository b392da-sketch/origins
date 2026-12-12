"""Checks for the scale benchmark's checkpoint chain (.github/workflows/bench.yml; Codex review 055).

    python ctl/gates/bench_check.py verify-in  <ckpt dir> <stage> <ref> [<prev run> <prev log>]
    python ctl/gates/bench_check.py verify-out <ckpt dir> <log> <stage> <ref> <run id> <prev run> <reference tsv>
    python ctl/gates/bench_check.py fixtures   <artifact listing> <FIXTURES.json> <last PROVENANCE.json>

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
import os
import pickle
import re
import sys
from pathlib import Path

# the saved planet is an origins.worldgen.Planet: unpickling imports the simulation's own code, from the checkout this
# is run in (the script's own folder, ctl/gates, is what Python puts on the path; Codex recheck of 055, finding 1)
sys.path.insert(0, os.getcwd())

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
        text = Path(log).read_text(errors="replace")
        if ref not in text:                              # the stage-1 job's own checkout (recheck of 055, finding 3)
            fail(f"stage 1's job log does not show a checkout of {ref}")
        year, seen = check_bundle(d, log, from_year=0)
        prov.write_text(json.dumps({"stage": 1, "year": year, "from_year": 0, "ref": ref, "run": prev,
                                    "prev_run": None, "progress_lines_matched": seen, "chain": [str(prev)],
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
    if str(p["run"]) != str(prev):
        fail(f"incoming checkpoint's provenance names run {p['run']}, not the requested {prev}")
    if int(json.loads((d / "w4_s9.json").read_text())["year"]) != int(p["year"]):
        fail("sidecar year differs from PROVENANCE.json")
    print(f"incoming bundle verified: stage {p['stage']}, year {p['year']}, run {p['run']}", flush=True)
    return int(p["year"])


def check_bundle(d, log, reftsv=None, from_year=None):
    """The sidecar's environments, the saved planet, the archive's hash and the log's progress lines against run 2:
    every reference year after from_year up to the checkpoint's year must appear in the log and match (Codex recheck
    of 055, finding 2: an empty or cut log passed)."""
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
    year = int(meta["year"])
    if from_year is None:
        fail("the stage's starting year is not known, so its progress lines cannot be required")
    want = {y for y in ref_rows if from_year < y <= year}
    if want - seen:
        fail(f"the log lacks run 2's progress lines for years {sorted(want - seen)}")
    return year, len(seen)


def verify_out(d, log, stage, ref, run, prev, reftsv):
    old = d / "PROVENANCE.json"
    chain = []
    if old.is_file():                                    # the incoming bundle's, still here: the stage restored it
        inc = json.loads(old.read_text())
        prev_year = int(inc["year"])
        chain = [str(x) for x in inc.get("chain", [inc["run"]])]
    elif stage == 1:
        prev_year = 0
    else:
        fail("a later stage without the incoming PROVENANCE.json")
    year, seen = check_bundle(d, log, reftsv, from_year=prev_year)
    if year <= prev_year:
        fail(f"checkpoint year {year} is not later than the incoming {prev_year}")
    (d / "SHA256SUMS").write_text("".join(f"{sha(d / f)}  {f}\n" for f in FILES))
    (d / "PROVENANCE.json").write_text(json.dumps({"stage": stage, "year": year, "from_year": prev_year,
                                                   "ref": ref, "run": run, "prev_run": prev or None,
                                                   "progress_lines_matched": seen,
                                                   "chain": chain + [str(run)]}, indent=1))
    print(f"stage {stage} verified: year {year} (from {prev_year}), environments and planet as run 2's, "
          f"{seen} progress line(s) equal run 2's", flush=True)


WINDOWS = ((9000, 9500), (11000, 11500), (13500, 13829))   # the note's fixtures: the first checkpoint in each


def fixtures(listing, out, prov=None):
    """The chain's three benchmark fixtures, from a listing of its checkpoint artifacts (one "name<TAB>run id<TAB>
    artifact id" per line, names bench-ckpt-s<stage>-y<year>): the first checkpoint at or after each window's start,
    which must lie inside the window. Writes FIXTURES.json; fails if any is missing (Codex recheck of 055, finding 4)."""
    # only this chain's runs, from the last checkpoint's PROVENANCE.json (Codex's second recheck of 055)
    chain = set(json.loads(Path(prov).read_text())["chain"]) if prov else None
    if chain is not None and not chain:
        fail("the provenance names no runs")
    rows = []
    for l in Path(listing).read_text().splitlines():
        m = re.fullmatch(r"bench-ckpt-s(\d+)-y(\d+)\t(\d+)\t(\d+)", l.strip())
        if m and (chain is None or m.group(3) in chain):
            rows.append((int(m.group(2)), int(m.group(1)), m.group(3), m.group(4)))
    rows.sort()
    chosen = []
    for lo, hi in WINDOWS:
        first = next((r for r in rows if r[0] >= lo), None)
        if first is None or first[0] > hi:
            fail(f"no checkpoint between years {lo} and {hi} (first at or after {lo}: {first and first[0]})")
        chosen.append({"window": [lo, hi], "year": first[0], "stage": first[1], "run": first[2], "artifact": first[3]})
    Path(out).write_text(json.dumps(chosen, indent=1))
    print("fixtures: " + ", ".join(f"year {c['year']} (stage {c['stage']}, run {c['run']})" for c in chosen), flush=True)


if __name__ == "__main__":
    a = sys.argv
    if a[1] == "verify-in":
        verify_in(Path(a[2]), int(a[3]), a[4], *a[5:7])
    elif a[1] == "fixtures":
        fixtures(Path(a[2]), a[3], a[4] if len(a) > 4 else None)
    elif a[1] == "verify-out":
        verify_out(Path(a[2]), a[3], int(a[4]), a[5], a[6], a[7], a[8])
    else:
        fail(f"unknown command {a[1]}")
