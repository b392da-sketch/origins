"""Summarise benchmark windows (gates/bench_time.py results) against the scale target (docs/SCALE_DESIGN_NOTE.md,
section 2, approved by Ben on 12 December 2026).

    python -m gates.bench_summary <folder of result json> <summary.md>

Per fixture, over its unprofiled runs: speed is the median of the runs' mean seconds per simulated year; memory is
the highest peak of any phase of any run; restore plus save is the median. Every run from one fixture must end with
the same digest and probe hash (exact replay across runners); a disagreement is reported and fails. Growth with
history compares the fixtures near years 11,000 and 13,500 and is a projection: their speed ratio is converted to a
5,000-year figure assuming constant proportional growth, and judged against 10%.
"""
import json
import statistics
import sys
from pathlib import Path

TARGET = {"s_per_year": 15.0, "peak_gb": 8.0, "restore_plus_save_s": 300.0, "growth_5000": 0.10}


def load(folder):
    runs = [json.loads(p.read_text()) for p in sorted(Path(folder).rglob("*.json"))]
    by = {}
    for r in runs:
        by.setdefault(r["fixture"]["year"], []).append(r)
    return by


def summarise(by):
    rows, bad = [], []
    for year in sorted(by):
        rs = [r for r in by[year] if not r["profiled"]]
        allr = by[year]
        ends = {(r["after"]["digest"], r["after"]["probe_sha256"]) for r in allr}
        if len(ends) != 1:
            bad.append(f"fixture {year}: {len(allr)} runs end in {len(ends)} different states")
        if not rs:
            bad.append(f"fixture {year}: no unprofiled run")
            continue
        rows.append({"year": year, "n": len(rs), "bands": rs[0]["world"]["bands"], "people": rs[0]["world"]["people"],
                     "events": rs[0]["world"]["events"],
                     "s_per_year": statistics.median(r["run"]["s_per_year_mean"] for r in rs),
                     "s_per_year_runs": [r["run"]["s_per_year_mean"] for r in rs],
                     "peak_gb": max(r["peak_gb"] for r in rs),
                     "peaks": {k: max(r[k]["peak_gb"] for r in rs) for k in ("restore", "run", "save")},
                     "restore_plus_save_s": statistics.median(r["restore_plus_save_s"] for r in rs),
                     "code": sorted({r["code"] for r in allr}), "cpus": sorted({r["env"].get("cpu", "") for r in rs})})
    growth = None
    mid = [r for r in rows if 11000 <= r["year"] <= 11500]
    late = [r for r in rows if 13500 <= r["year"] <= 13829]
    if mid and late:
        a, b = mid[0], late[0]
        delta = b["year"] - a["year"]
        ratio = b["s_per_year"] / a["s_per_year"]
        growth = {"from": a["year"], "to": b["year"], "delta": delta, "ratio": ratio,
                  "bound": 1.10 ** (delta / 5000) - 1, "projected_5000": ratio ** (5000 / delta) - 1,
                  "bands": (a["bands"], b["bands"])}
    return rows, growth, bad


def fmt(rows, growth, bad):
    out = ["# Scale benchmark", "",
           "Targets (approved 12 December 2026, for 10 million people): at most 15 s a simulated year, 8 GB peak, "
           "300 s restore plus save, and at most 10% growth over 5,000 years of history. These worlds have "
           "the people shown below (at most about 6.5 million): the figures are measured at those sizes; the 10-million "
           "figure is not measured here.", "",
           "| Fixture year | People | Bands | Events | Runs | s a year (median; runs) | Peak GB (restore/run/save) "
           "| Restore + save s | Meets |",
           "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        meets = [r["s_per_year"] <= TARGET["s_per_year"], r["peak_gb"] <= TARGET["peak_gb"],
                 r["restore_plus_save_s"] <= TARGET["restore_plus_save_s"]]
        out.append(f"| {r['year']:,} | {r['people']:,} | {r['bands']:,} | {r['events']:,} | {r['n']} | "
                   f"{r['s_per_year']:.2f}; {', '.join(f'{x:.2f}' for x in r['s_per_year_runs'])} | "
                   f"{r['peak_gb']:.2f} ({r['peaks']['restore']:.2f}/{r['peaks']['run']:.2f}/{r['peaks']['save']:.2f})"
                   f" | {r['restore_plus_save_s']:.0f} | speed {'yes' if meets[0] else 'no'}, memory "
                   f"{'yes' if meets[1] else 'no'}, restore+save {'yes' if meets[2] else 'no'} |")
    out.append("")
    if growth:
        ok = growth["ratio"] - 1 <= growth["bound"]
        out.append(f"**Growth with history (projection):** from year {growth['from']:,} to {growth['to']:,} "
                   f"({growth['delta']:,} years; bands {growth['bands'][0]:,} and {growth['bands'][1]:,}), time a "
                   f"year changed by {100 * (growth['ratio'] - 1):+.1f}%, against a bound of "
                   f"{100 * growth['bound']:.1f}% for this separation; projected over 5,000 years at a constant "
                   f"proportional rate: {100 * growth['projected_5000']:+.1f}% (target at most 10%): "
                   f"{'meets' if ok else 'does not meet'}. Similar band counts are not identical workloads.")
    else:
        out.append("**Growth with history:** not computed (needs the fixtures near 11,000 and 13,500).")
    out.append("")
    out.append("Exact replay across runners: " + ("every run of a fixture ended in the same state." if not bad else
                                                   "**FAILED**: " + "; ".join(bad)))
    out.append("")
    out.append(f"Code timed: {', '.join(sorted({c for r in rows for c in r['code']}))}. CPUs: "
               f"{'; '.join(sorted({c for r in rows for c in r['cpus']}))}.")
    out.append("")
    out.append("Parameter values are tunable starting values (params.py), not facts.")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    rows, growth, bad = summarise(load(sys.argv[1]))
    text = fmt(rows, growth, bad)
    Path(sys.argv[2]).write_text(text)
    print(text)
    sys.exit(1 if bad else 0)
