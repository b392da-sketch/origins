"""The aggregate report on many copies of one real record (Codex review 049, finding 1: the report's memory with
twenty planet-4 records had not been measured).

    python -m gates.report_trial <record.json> <copies> <folder>

Writes the copies as distinct histories (planet 4, seeds 1-10, then the arms, as the G4a roster names them), then runs
the G4 report on them and prints its time and peak memory. Measurement only."""
import json
import resource
import sys
import time
from pathlib import Path


def main():
    src, n, d = Path(sys.argv[1]), int(sys.argv[2]), Path(sys.argv[3])
    d.mkdir(parents=True, exist_ok=True)
    text = src.read_text()
    names = [(4, s, "") for s in range(1, 11)] + [(4, s, "nopop") for s in range(1, 5)] + \
            [(4, s, a) for a in ("nocuration", "noprestige", "fourpartners") for s in (1, 2)]
    r = json.loads(text)
    for ws, rs, arm in names[:n]:
        r["world_seed"], r["run_seed"], r["arm"] = ws, rs, arm or None
        (d / (f"run_w{ws}_s{rs}" + (f"_{arm}" if arm else "") + ".json")).write_text(json.dumps(r))
    del r, text
    print(f"{n} copies of {src.stat().st_size / 2 ** 20:.0f} MiB written; peak so far "
          f"{resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6:.2f} GB", flush=True)
    from gates import g4_report
    t0 = time.time()
    txt = g4_report.report(d)
    (d / "report.md").write_text(txt)
    print(f"report in {time.time() - t0:.0f} s; peak memory {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6:.2f} GB",
          flush=True)


if __name__ == "__main__":
    main()
