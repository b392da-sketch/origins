"""The aggregate report on many copies of one real record (Codex review 049, finding 1: the report's memory with
twenty planet-4 records had not been measured).

    python -m gates.report_trial parts <record.json>            memory of each top-level part once loaded
    python -m gates.report_trial report <record.json> <copies> <folder>

`parts` loads each top-level part of the record on its own and prints the memory it takes as Python objects, largest
first, with the size of its text. `report` writes the copies as distinct histories (planet 4, seeds 1-10, then the
arms, as the G4a roster names them), then runs the G4 report on them and prints its time and peak memory. Both run
under gates/memguard, so a run that would exhaust the machine stops with its peak printed instead (4 December 2026).
Measurement only."""
import gc
import json
import sys
import time
from pathlib import Path

from gates import memguard


def parts(src: Path):
    memguard.start("parts", every=60)
    text = src.read_text()
    r = json.loads(text)
    keys = list(r)
    del text
    gc.collect()
    rows, sizes = [], {}
    for k in keys:
        frag = json.dumps(r[k])                              # the part's text alone
        sizes[k] = len(frag)
        gc.collect()
        a0 = memguard._anon()
        v = json.loads(frag)
        del frag
        gc.collect()
        a1 = memguard._anon()
        rows.append((a1 - a0, sizes[k], k, type(v).__name__, len(v) if hasattr(v, "__len__") else 1))
        del v
        gc.collect()
    rows.sort(reverse=True)
    tot = sum(r[0] for r in rows)
    print(f"record {src.stat().st_size / 2 ** 20:.0f} MiB of text; its parts take about {tot:.2f} GB loaded", flush=True)
    for mem, size, k, t, n in rows[:25]:
        print(f"part {k}: {mem * 1e3:.0f} MB loaded, {size / 2 ** 20:.1f} MiB text, {t} of {n:,}", flush=True)


def report(src: Path, n: int, d: Path):
    memguard.start(f"report x{n}", every=30)
    d.mkdir(parents=True, exist_ok=True)
    text = src.read_text()
    # the G4a roster's twenty histories of a planet (main seeds 1-10, then the arms), planet 4 first, then the
    # other four planets: 100 copies stand for a whole roster as large as planet 4's records (the worst case)
    names = [(ws, s, a) for ws in (4, 1, 2, 3, 5) for s, a in
             [(s, "") for s in range(1, 11)] + [(s, "nopop") for s in range(1, 5)] +
             [(s, a) for a in ("nocuration", "noprestige", "fourpartners") for s in (1, 2)]]
    r = json.loads(text)
    for ws, rs, arm in names[:n]:
        r["world_seed"], r["run_seed"], r["arm"] = ws, rs, arm      # ("" for the main arm, as the gate writes)
        (d / (f"run_w{ws}_s{rs}" + (f"_{arm}" if arm else "") + ".json")).write_text(json.dumps(r))
    del r, text
    gc.collect()
    print(f"{n} copies of {src.stat().st_size / 2 ** 20:.0f} MiB written; {memguard._anon():.2f} GB anon now",
          flush=True)
    from gates import g4_report
    t0 = time.time()
    txt = g4_report.report(d)
    (d / "report.md").write_text(txt)
    import hashlib
    print(f"report x{n} in {time.time() - t0:.0f} s; peak {memguard.peak():.2f} GB anon; text "
          f"{hashlib.sha256(txt.encode()).hexdigest()[:16]}", flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "parts":
        parts(Path(sys.argv[2]))
    else:
        report(Path(sys.argv[2]), int(sys.argv[3]), Path(sys.argv[4]))
