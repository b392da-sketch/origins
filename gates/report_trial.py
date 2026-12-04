"""The aggregate report on many copies of one real record (Codex review 049, finding 1: the report's memory with
twenty planet-4 records had not been measured).

    python -m gates.report_trial parts <record.json>            memory of each top-level part once loaded
    python -m gates.report_trial report <record.json> <copies> <folder> [<deepen>]
    python -m gates.report_trial stage <record.json> <copies> <folder> [<deepen>]    the report job's input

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


def deepen(r: dict, times: int):
    """The record as if its polity log reached further back: `times` earlier copies of the kept polity rows, each
    shifted back by the log's span under new polity numbers, with their lifetimes. The trial's record came from a
    checkpoint whose log was cut at 3 million rows (from year 9,790), and a gate history started fresh keeps rows
    from its first polity on (Codex's recheck of review 049, finding 2). A stress shape for the report's size and
    time, not a history."""
    if times <= 0:
        return r
    pl = r["polity_log"]
    y0, y1 = pl[0][0], pl[-1][0]
    span = (y1 - y0) // 10 * 10 + 10
    off = 10 ** (len(str(max(x[1] for x in pl))) + 1)
    rows, life = [], []
    for k in range(times, 0, -1):
        rows += [[x[0] - k * span, x[1] + k * off] + x[2:] for x in pl]
        life += [[x[0] + k * off, x[1] - k * span, x[2] - k * span] + x[3:] for x in r["polity_lifetimes"]]
    r["polity_log"] = rows + pl
    r["polity_lifetimes"] = life + r["polity_lifetimes"]
    r["polity_log_coverage"] = {"rows": len(r["polity_log"]), "truncated": False, "from_year": y0 - times * span}
    return r


def report(src: Path, n: int, d: Path, times: int = 0):
    memguard.start(f"report x{n}", every=30)
    d.mkdir(parents=True, exist_ok=True)
    text = src.read_text()
    # the G4a roster's twenty histories of a planet (main seeds 1-10, then the arms), planet 4 first, then the
    # other four planets: 100 copies stand for a whole roster as large as planet 4's records (the worst case)
    names = [(ws, s, a) for ws in (4, 1, 2, 3, 5) for s, a in
             [(s, "") for s in range(1, 11)] + [(s, "nopop") for s in range(1, 5)] +
             [(s, a) for a in ("nocuration", "noprestige", "fourpartners") for s in (1, 2)]]
    r = deepen(json.loads(text), times)
    if times:
        print(f"polity log deepened {times} times: {len(r['polity_log']):,} rows from year "
              f"{r['polity_log_coverage']['from_year']}", flush=True)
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


def stage(src: Path, n: int, d: Path, times: int = 0):
    """The stages' downloaded results as the report job finds them (gates/report_job.sh): each of n copies of the
    record, deepened, as a distinct history of the G4a roster in its own artifact folder, so the rehearsal runs the
    job's real path on 100 distinct records (Codex's recheck of review 049, finding 2)."""
    r = deepen(json.loads(src.read_text()), times)
    for k in ("world_seed", "run_seed", "arm"):
        r.pop(k, None)
    rest = json.dumps(r)
    del r
    gc.collect()
    names = [(ws, s, a) for ws in (4, 1, 2, 3, 5) for s, a in
             [(s, "") for s in range(1, 11)] + [(s, "nopop") for s in range(1, 5)] +
             [(s, a) for a in ("nocuration", "noprestige", "fourpartners") for s in (1, 2)]]
    for ws, rs, arm in names[:n]:
        kind = "run_" + arm if arm else "run"
        f = d / f"{kind}-w{ws}-s{rs}" / (f"run_w{ws}_s{rs}" + (f"_{arm}" if arm else "") + ".json")
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(f'{{"world_seed": {ws}, "run_seed": {rs}, "arm": {json.dumps(arm)}, ' + rest[1:])
    print(f"{n} records of {len(rest) / 2 ** 20:.0f} MiB staged in {d}", flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "parts":
        parts(Path(sys.argv[2]))
    elif sys.argv[1] == "stage":
        stage(Path(sys.argv[2]), int(sys.argv[3]), Path(sys.argv[4]), int(sys.argv[5]) if len(sys.argv) > 5 else 0)
    else:
        report(Path(sys.argv[2]), int(sys.argv[3]), Path(sys.argv[4]), int(sys.argv[5]) if len(sys.argv) > 5 else 0)
