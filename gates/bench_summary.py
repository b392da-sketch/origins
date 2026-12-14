"""Summarise benchmark windows (gates/bench_time.py results) against the scale target (docs/SCALE_DESIGN_NOTE.md,
section 2, approved by Ben on 12 December 2026; Codex review 056).

    python -m gates.bench_summary <folder of result json> <summary.md> [--expect 3,1] [--fixtures N]
                                  [--baseline <baseline.json>] [--write-baseline <baseline.json>]

Results are grouped by their exact input archive (sha256), not by year. Every group must hold the expected roster
(by default three timed runs and one profiled run), one code, one window length and one tick interval; every run must
have measured all its memory intervals and reopened its saved world to the same state; and every run of a group,
the profiled one included, must end in the same state: persist.digest, the probe's hash, the complete history's hash
and the fixed explanations' hash. With --baseline those end states must also equal a frozen baseline's for the same
input (how faster code is checked for unchanged results). Any failure is reported and the exit status is 1.

Per fixture: speed is the median of the timed runs' mean seconds per simulated year; memory is the highest
interval peak of any timed run; restore plus save is the median. Growth with history compares the fixtures near years
11,000 and 13,500 and is a projection: their speed ratio converted to 5,000 years at a constant proportional rate.
"""
import argparse
import json
import math
import statistics
import sys
from pathlib import Path

TARGET = {"s_per_year": 15.0, "peak_gb": 8.0, "restore_plus_save_s": 300.0, "growth_5000": 0.10}
END = ("verifier", "t", "digest", "probe_sha256", "history_sha256", "explain_sha256")   # verifier: the format
FROZEN = ("params", "arith")                     # the model and arithmetic every run of a fixture shares
INTERVALS = ("restore", "run", "save")           # the target's memory scope; "after" is replay verification


def input_key(r):
    """A fixture's identity: the whole verified bundle (archive, sidecar, planet), not the archive alone."""
    s = r["fixture"]["input_sha256"]
    return "|".join(s[f] for f in ("w4_s9.zip", "w4_s9.json", "w4_s9.planet"))


def load(folder):
    return [json.loads(p.read_text()) for p in sorted(Path(folder).rglob("result.json"))]


def summarise(runs, expect=(3, 1), fixtures=None, baseline=None, conversion=None):
    """conversion: {new input key: original input key}, from a reviewed fixture conversion's manifest, so that a
    converted fixture is compared with its original's frozen baseline (Codex recheck of 056, finding 3)."""
    bad, rows, base_out = [], [], {}
    if not runs:
        bad.append("no results")
    groups = {}
    for r in runs:
        groups.setdefault(input_key(r), []).append(r)
    if fixtures is not None and len(groups) != fixtures:
        bad.append(f"{len(groups)} fixtures, {fixtures} expected")
    years = {}
    for key, rs in groups.items():
        y = rs[0]["fixture"]["year"]
        part = [r for r in rs if r.get("memory", {}).get("partial") or "after" not in r]
        if part:
            # timings kept from a run whose verification failed: reported, never a baseline (second recheck of 056)
            bad.append(f"fixture {y}: {len(part)} run(s) measured but not verified (partial results)")
        rs = [r for r in rs if r not in part]
        if not rs:
            continue
        years.setdefault(y, []).append(key)
        timed = [r for r in rs if not r["profiled"]]
        prof = [r for r in rs if r["profiled"]]
        tag = f"fixture {y} ({key[:12]})"
        if (len(timed), len(prof)) != tuple(expect):
            bad.append(f"{tag}: {len(timed)} timed and {len(prof)} profiled runs, {expect[0]} and {expect[1]} expected")
        for field, vals in (("code", {r["code"] for r in rs}), ("window", {r["years"] for r in rs}),
                            ("ticks", {tuple(r["run"]["ticks"]) for r in rs}),
                            *((f, {r["env"].get(f) for r in rs}) for f in FROZEN)):
            if len(vals) != 1:
                bad.append(f"{tag}: runs differ in {field}: {sorted(map(str, vals))}")
        for r in rs:
            m = r.get("memory", {})
            iv = m.get("intervals_gb", {})
            ok = not m.get("partial") and m.get("all_reset") and all(
                isinstance(iv.get(k), (int, float)) and math.isfinite(iv[k]) for k in (*INTERVALS, "after"))
            if not ok:
                bad.append(f"{tag}: a run's memory intervals were not all measured ({iv})")
            if not r.get("reopen", {}).get("same"):
                bad.append(f"{tag}: a run's saved world did not reopen to the same state")
        missing = sorted({k for r in rs for k in END if k != "verifier" and r["after"].get(k) in (None, "")})
        if missing:
            # every fingerprint is required; only the format marker has a default (third recheck of 056)
            bad.append(f"{tag}: results lack the fingerprint(s) {', '.join(missing)}")
        ends = {tuple(r["after"].get(k, 1 if k == "verifier" else None) for k in END) for r in rs}
        if len(ends) != 1 and not missing:      # a missing value is not a divergence (fifth recheck of 056)
            bad.append(f"{tag}: {len(rs)} runs end in {len(ends)} different states")
        if not missing:     # no candidate end state from an incomplete fixture; its error stands (fourth recheck of 056)
            end = dict(zip(END, sorted(ends, key=lambda e: tuple(map(str, e)))[0]))
            base_out[key] = {"year": y, "window": rs[0]["years"], "ticks": rs[0]["run"]["ticks"],
                             "params": rs[0]["env"].get("params"), "arith": rs[0]["env"].get("arith"), **end}
            if baseline is not None:
                b = baseline.get(key) or baseline.get((conversion or {}).get(key, ""))
                if b is None:
                    bad.append(f"{tag}: no baseline for this input")
                elif any(b.get(k) in (None, "") for k in END if k != "verifier"):
                    bad.append(f"{tag}: the baseline lacks fingerprints")
                else:
                    diff = [k for k in ("window", "ticks", *FROZEN, *END)
                            if b.get(k, 1 if k == "verifier" else None) != base_out[key].get(k)]
                    if b.get("verifier", 1) != base_out[key]["verifier"]:
                        bad.append(f"{tag}: the baseline's fingerprints are format {b.get('verifier', 1)}, these format "
                                   f"{base_out[key]['verifier']}: not comparable")
                    elif diff:
                        bad.append(f"{tag}: differs from the baseline in {', '.join(diff)}")
        if not timed:
            continue
        rows.append({"year": y, "n": len(timed), "bands": timed[0]["world"]["bands"],
                     "people": timed[0]["world"]["people"], "events": timed[0]["world"]["events"],
                     "s_per_year": statistics.median(r["run"]["s_per_year_mean"] for r in timed),
                     "s_per_year_runs": [r["run"]["s_per_year_mean"] for r in timed],
                     "peak_gb": max(max(r["memory"]["intervals_gb"].get(k) or float("nan") for k in INTERVALS)
                                    for r in timed),
                     "intervals": {k: max((r["memory"].get("intervals_gb", {}).get(k) or 0) for r in timed)
                                   for k in (*INTERVALS, "after")},
                     "restore_plus_save_s": statistics.median(r["restore_plus_save_s"] for r in timed),
                     "code": sorted({r["code"] for r in rs}), "cpus": sorted({r["env"].get("cpu", "") for r in timed})})
    for y, keys in years.items():
        if len(keys) > 1:
            bad.append(f"year {y}: {len(keys)} different input archives")
    rows.sort(key=lambda r: r["year"])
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
    return rows, growth, bad, base_out


def fmt(rows, growth, bad):
    out = ["# Scale benchmark", "",
           "Targets (approved 12 December 2026, for 10 million people): at most 15 s a simulated year, 8 GB peak, "
           "300 s restore plus save, and at most 10% growth over 5,000 years of history. These worlds have "
           "the people shown below (at most about 6.5 million): the figures are measured at those sizes; the 10-million "
           "figure is not measured here. Restore is from a cold file cache; save is timed as the gate's worker saves.",
           "",
           "Peak memory is the highest of restore, run and save; the replay verification afterwards is shown apart and is "
           "not part of the target.", "",
           "| Fixture year | People | Bands | Events | Runs | s a year (median; runs) | Peak GB (restore/run/save; verification)"
           " | Restore + save s | Meets |",
           "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        iv = r["intervals"]
        meets = [r["s_per_year"] <= TARGET["s_per_year"], r["peak_gb"] <= TARGET["peak_gb"],
                 r["restore_plus_save_s"] <= TARGET["restore_plus_save_s"]]
        out.append(f"| {r['year']:,} | {r['people']:,} | {r['bands']:,} | {r['events']:,} | {r['n']} | "
                   f"{r['s_per_year']:.2f}; {', '.join(f'{x:.2f}' for x in r['s_per_year_runs'])} | "
                   f"{r['peak_gb']:.2f} ({iv['restore']:.2f}/{iv['run']:.2f}/{iv['save']:.2f}; {iv['after']:.2f}) | "
                   f"{r['restore_plus_save_s']:.0f} | speed {'yes' if meets[0] else 'no'}, memory "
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
    out.append("Checks (roster, one code and window per fixture, memory intervals, reopening, identical end states"
               " including the complete history and fixed explanations): " +
               ("all passed." if not bad else "**FAILED**: " + "; ".join(bad)))
    out.append("")
    out.append(f"Code timed: {', '.join(sorted({c for r in rows for c in r['code']}))}. CPUs: "
               f"{'; '.join(sorted({c for r in rows for c in r['cpus']}))}.")
    out.append("")
    out.append("Parameter values are tunable starting values (params.py), not facts.")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("results")
    ap.add_argument("summary")
    ap.add_argument("--expect", default="3,1")
    ap.add_argument("--fixtures", type=int, default=None)
    ap.add_argument("--baseline", default="")
    ap.add_argument("--write-baseline", default="")
    ap.add_argument("--conversion", default="", help="a reviewed conversion manifest: {new input key: original}")
    a = ap.parse_args()
    base = json.loads(Path(a.baseline).read_text()) if a.baseline else None
    if a.conversion and not a.baseline:
        # a converted fixture is checked against its original's baseline, or not at all (third recheck of 056)
        sys.exit("--conversion needs --baseline: a converted fixture must be compared with its original")
    conv = json.loads(Path(a.conversion).read_text()) if a.conversion else None
    rows, growth, bad, out = summarise(load(a.results), tuple(int(x) for x in a.expect.split(",")), a.fixtures, base,
                                       conv)
    text = fmt(rows, growth, bad)
    Path(a.summary).write_text(text)
    if a.write_baseline and not bad:                 # only a validated result set can become a baseline (finding 3)
        Path(a.write_baseline).write_text(json.dumps(out, indent=1))
    print(text)
    sys.exit(1 if bad else 0)
