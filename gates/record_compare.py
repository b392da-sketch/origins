"""Build a G4a record from a checkpoint with two versions of the code and compare them (Codex review 049, finding 3:
the record builder now reads only the events it uses and sums check 10's disease rows; this shows that every other
part of the record is unchanged, and that the rows kept beside the record and their sums equal the old rows).

    python -m gates.record_compare build <code folder> <checkpoint.zip> <planet> <out folder>
    python -m gates.record_compare compare <old out> <new out>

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


def compare(old, new):
    import numpy as np
    from gates.g3 import contact_tally
    a = json.loads(next(Path(old).glob("run_*.json")).read_text())
    bp = next(Path(new).glob("run_*.json"))
    b = json.loads(bp.read_text())
    timing = {"record_seconds", "seconds", "env", "stage_envs"}
    diff = [k for k in sorted(set(a) | set(b)) if k not in timing | {"disease_log", "disease_contact", "disease_log_rows"}
            and a.get(k) != b.get(k)]
    print(f"parts: old {len(a)}, new {len(b)}; differing (other than timing and the disease rows): {diff or 'none'}")
    for k in diff:
        print(f"  {k}: old {str(a.get(k))[:300]}\n  {' ' * len(k)}  new {str(b.get(k))[:300]}")
    if "disease_log" in a:
        rows = np.load(bp.with_name(bp.name[:-len(".json")] + ".disease_log.npz"))["rows"]
        oldr = np.array(a["disease_log"], dtype=np.float64).reshape(-1, 17)
        print(f"disease rows: old {len(oldr):,} in the record, new {len(rows):,} beside it; "
              f"identical: {np.array_equal(oldr, rows)}; record says {b.get('disease_log_rows')}")
        print(f"check 10 sums from the old rows equal the new record's: {contact_tally(a['disease_log']) == b.get('disease_contact')}"
              f" ({b.get('disease_contact')})")
    print(f"events by kind: {len(a.get('events', {}))} kinds, {sum(a.get('events', {}).values()):,} in all")
    print(f"record size: old {next(Path(old).glob('run_*.json')).stat().st_size / 2 ** 20:.1f} MiB, "
          f"new {bp.stat().st_size / 2 ** 20:.1f} MiB")


if __name__ == "__main__":
    if sys.argv[1] == "build":
        build(sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5])
    else:
        compare(sys.argv[2], sys.argv[3])
