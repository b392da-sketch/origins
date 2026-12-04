"""Build a G4a record from a checkpoint with two versions of the code and compare them (Codex review 049, finding 3:
the record builder now reads only the events it uses and sums check 10's disease rows; this shows that every other
part of the record is unchanged, and that the rows kept beside the record and their sums equal the old rows).

    python -m gates.record_compare build <code folder> <checkpoint.zip> <planet> <out folder>
    python -m gates.record_compare compare <old out> <new out> [<old code folder>]   (with the folder: both reports)

Measurement only."""
import json
import sys
import time
from pathlib import Path


def build(code, ckpt, planet, out):
    from gates import memguard
    memguard.start(f"build {code}", every=120)
    sys.path.insert(0, code)
    for m in [m for m in sys.modules if m.startswith(("origins", "gates"))]:
        del sys.modules[m]
    from origins import persist
    from gates.g0 import _planet
    from gates import g2, g4
    w = persist.from_file(ckpt, _planet(planet))
    meta = Path(ckpt).with_suffix(".json")
    pr = json.loads(meta.read_text())["probe"] if meta.exists() else g2.new_probe()
    g4.OUT = Path(out)
    t = time.time()
    g4.finish(w, int(w.world_seed), int(w.run_seed), 0.0, pr, "")
    print(f"{code}: record built and written in {time.time() - t:.0f} s; {len(w.events):,} events", flush=True)


def _report(code, folder):
    """The G4 report on one folder, with the code in `code` (its own process)."""
    import subprocess
    src = ("import sys; sys.path.insert(0, sys.argv[1]); from pathlib import Path; from gates import g4_report; "
           "print(g4_report.report(Path(sys.argv[2])))")
    return subprocess.run([sys.executable, "-c", src, code, folder], capture_output=True, text=True, check=True).stdout


def compare(old, new, old_code=None):
    import gzip
    import numpy as np
    from gates.g3 import contact_tally, spell_tally
    a = json.loads(next(Path(old).glob("run_*.json")).read_text())
    bp = next(p for p in Path(new).glob("run_*.json"))
    b = json.loads(bp.read_text())
    stem = bp.name[:-len(".json")]
    det = {}
    dp = bp.with_name(stem + ".detail.json.gz")
    if dp.exists():
        with gzip.open(dp, "rt") as f:
            det = json.load(f)
    arrays = {p.name[len(stem) + 1:-len(".npz")]: np.load(p)["rows"] for p in bp.parent.glob(stem + ".*.npz")}
    timing = {"record_seconds", "seconds", "env", "stage_envs"}
    moved = {"disease_log", "disease_spells"} | set(det)
    added = {"disease_contact", "disease_log_rows", "disease_spell_tally", "tech_rows", "census_counts",
             "census_counts_fields"}
    diff = [k for k in sorted(set(a) | set(b)) if k not in timing | moved | added and a.get(k) != b.get(k)]
    print(f"parts: old {len(a)}, new {len(b)}; differing (other than timing and parts moved beside it): {diff or 'none'}")
    for k in diff:
        print(f"  {k}: old {str(a.get(k))[:300]}\n  {' ' * len(k)}  new {str(b.get(k))[:300]}")
    for k in sorted(det):
        print(f"{k}: {len(det[k]):,} rows in the file of detail; identical to the old record's: {det[k] == a.get(k)}")
    if "disease_log" in a:
        rows, oldr = arrays["disease_log"], np.array(a["disease_log"], dtype=np.float64).reshape(-1, 17)
        print(f"disease rows: {len(rows):,} beside the record; identical to the old record's: {np.array_equal(oldr, rows)}")
        print(f"check 10 contact sums from the old rows equal the record's: "
              f"{contact_tally(a['disease_log']) == b.get('disease_contact')}")
    if "disease_spells" in a:
        sp = arrays["disease_spells"]
        print(f"disease spells: {len(sp):,} beside the record; identical to the old record's: "
              f"{sp.tolist() == a['disease_spells']}")
        print(f"check 10 spell sums from the old spells equal the record's: "
              f"{spell_tally(a, a['disease_spells'], a.get('end_year', 10 ** 9)) == b.get('disease_spell_tally')}")
    print(f"events by kind: {len(a.get('events', {}))} kinds, {sum(a.get('events', {}).values()):,} in all")
    print(f"record size: old {next(Path(old).glob('run_*.json')).stat().st_size / 2 ** 20:.1f} MiB, "
          f"new {bp.stat().st_size / 2 ** 20:.1f} MiB; beside it "
          + ", ".join(f"{p.name[len(stem):]} {p.stat().st_size / 2 ** 20:.1f} MiB" for p in sorted(bp.parent.glob(stem + ".*"))
                      if p != bp))
    if old_code:                                   # the whole report, old code on the old record, this code on the new
        ro, rn = _report(old_code, old), _report(str(Path(__file__).resolve().parent.parent), new)
        same = ro == rn
        print(f"G4 report on the one history: identical text: {same}")
        if not same:
            import difflib
            print("".join(list(difflib.unified_diff(ro.splitlines(True), rn.splitlines(True), "old", "new"))[:80]))


if __name__ == "__main__":
    if sys.argv[1] == "build":
        build(sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5])
    else:
        compare(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else None)
