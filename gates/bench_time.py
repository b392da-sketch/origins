"""Time and profile one benchmark window: restore a fixture checkpoint, run it for a number of years exactly as the
gate's worker does, and save it (docs/SCALE_DESIGN_NOTE.md, section 2; approved by Ben on 12 December 2026).

    python -m gates.bench_time <fixture dir> <out.json> [--years 20] [--profile <out.pstats>]

The fixture dir holds one bench chain bundle (w4_s9.zip, .json, .planet, SHA256SUMS, PROVENANCE.json; see
gates/bench_check.py). The world is restored, run and saved through the same calls as gates/g4.py's worker: the gate's
parameter overrides, institutions on, the gate's observers (probe and census) every year. Each phase is timed and its
own peak memory measured: the process's peak resident set is reset (/proc/self/clear_refs) before each phase and read
(VmHWM) after it, so a phase is not credited with an earlier phase's peak. The saved archive goes to a temporary
folder and is deleted after its size is recorded.

The output also records persist.digest of the world after the window and a hash of the probe: a faster version of the
code must give the same values from the same fixture (exact replay), which is how speed work is checked for changed
results. With --profile the run phase is profiled with cProfile; profiled timings are not used as speed figures.
"""
import argparse
import cProfile
import gc
import hashlib
import json
import os
import platform
import shutil
import statistics
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from gates import bench_check, g2, g4  # noqa: E402


def _status(key):
    for line in Path("/proc/self/status").read_text().splitlines():
        if line.startswith(key + ":"):
            return int(line.split()[1]) / 1e6          # kB to GB
    return float("nan")


def _reset_peak():
    """Reset the process's peak resident set (Linux 4.0+), so the next VmHWM is this phase's own peak."""
    try:
        Path("/proc/self/clear_refs").write_text("5")
        return True
    except OSError:
        return False


def _phase_mem():
    return {"peak_gb": round(_status("VmHWM"), 3), "rss_gb": round(_status("VmRSS"), 3),
            "anon_gb": round(_status("RssAnon"), 3)}


def _verify(d: Path):
    """The bundle is whole and matches its SHA256SUMS; returns its PROVENANCE.json."""
    bench_check.whole(d)
    listed = dict(reversed(l.split()) for l in (d / "SHA256SUMS").read_text().splitlines() if l.strip())
    for f in bench_check.FILES:
        if listed.get(f) != bench_check.sha(d / f):
            bench_check.fail(f"{f} does not match SHA256SUMS")
    return json.loads((d / "PROVENANCE.json").read_text())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("fixture")
    ap.add_argument("out")
    ap.add_argument("--years", type=int, default=20)
    ap.add_argument("--profile", default="")
    a = ap.parse_args()
    d = Path(a.fixture)
    prov = _verify(d)
    from origins import engine, params, persist
    from gates.g0 import _env

    # the worker's set-up (gates/g4.py, worker)
    g2.apply_overrides()
    params.INSTITUTIONS = True
    g4.install_observers()
    cp, meta = d / "w4_s9.zip", json.loads((d / "w4_s9.json").read_text())
    resettable = _reset_peak()
    res = {"fixture": {"stage": prov["stage"], "year": prov["year"], "run": prov["run"], "chain": prov.get("chain")},
           "env": {**_env(), "params": g4._params_digest(), "machine": platform.machine(),
                   "cpu": _cpu(), "peak_reset": resettable},
           "code": os.environ.get("BENCH_CODE", ""), "years": a.years, "profiled": bool(a.profile)}

    # restore: the planet (computed here, compared with the saved one), then the archive
    gc.collect()
    _reset_peak()
    t0 = time.perf_counter()
    planet = g2.resume_planet(cp, 4)
    t1 = time.perf_counter()
    w = persist.from_file(cp, planet)
    t2 = time.perf_counter()
    if getattr(w, "load_warning", ""):
        bench_check.fail(f"restore warns: {w.load_warning}")
    if int(meta["t"]) != int(w.t) or (int(w.world_seed), int(w.run_seed)) != (4, 9):
        bench_check.fail("the archive is not the sidecar's planet 4 seed 9 at its tick")
    if meta["probe"]["stage_envs"][-1].get("params") != g4._params_digest():
        bench_check.fail("the fixture ran under other model parameters than this code's")
    res["restore"] = {"planet_s": round(t1 - t0, 2), "archive_s": round(t2 - t1, 2), "s": round(t2 - t0, 2),
                      "archive_mib": round(cp.stat().st_size / 2 ** 20, 1), **_phase_mem()}
    res["world"] = {"year": int(w.year), "people": int(w.population()), "bands": len(w.living_bands()),
                    "events": len(w.events)}
    print(f"restored year {w.year} in {t2 - t0:.0f} s ({res['restore']})", flush=True)

    # run: the worker's yearly loop, observers included
    pr = meta["probe"]
    g4._PR["pr"] = pr
    gc.collect()
    _reset_peak()
    per_year, obs = [], []
    prof = cProfile.Profile() if a.profile else None
    end = w.year + a.years
    t0 = time.perf_counter()
    while w.year < end and not g4.g3.done(w):
        ta = time.perf_counter()
        if prof:
            prof.enable()
        engine.step(w, 4)
        tb = time.perf_counter()
        g2.probe(w, pr)
        g4.census(w, pr)
        if prof:
            prof.disable()
        tc = time.perf_counter()
        per_year.append(round(tc - ta, 3))
        obs.append(round(tc - tb, 3))
    run_s = time.perf_counter() - t0
    if len(per_year) != a.years:
        bench_check.fail(f"the history ended after {len(per_year)} of {a.years} years")
    res["run"] = {"s": round(run_s, 2), "s_per_year_mean": round(run_s / len(per_year), 3),
                  "s_per_year_median": round(statistics.median(per_year), 3), "per_year": per_year,
                  "observers_s": round(sum(obs), 2), **_phase_mem()}
    res["after"] = {"year": int(w.year), "people": int(w.population()), "bands": len(w.living_bands()),
                    "events": len(w.events), "digest": persist.digest(w),
                    "probe_sha256": hashlib.sha256(json.dumps(pr, sort_keys=True, default=str).encode()).hexdigest()}
    print(f"ran {len(per_year)} years in {run_s:.0f} s ({res['run']['s_per_year_mean']} s a year)", flush=True)
    if prof:
        prof.dump_stats(a.profile)
        import io
        import pstats
        for key in ("cumulative", "tottime"):
            s = io.StringIO()
            pstats.Stats(a.profile, stream=s).sort_stats(key).print_stats(60)
            Path(a.profile).with_suffix(f".{key}.txt").write_text(s.getvalue())

    # save: as the worker saves, to a temporary folder on the same disk
    tmpd = Path(tempfile.mkdtemp(dir=d.parent))
    try:
        gc.collect()
        _reset_peak()
        t0 = time.perf_counter()
        persist.to_file(w, tmpd / "w4_s9.zip", fast=True)
        t1 = time.perf_counter()
        res["save"] = {"s": round(t1 - t0, 2), "archive_mib": round((tmpd / "w4_s9.zip").stat().st_size / 2 ** 20, 1),
                       **_phase_mem()}
    finally:
        shutil.rmtree(tmpd, ignore_errors=True)
    res["restore_plus_save_s"] = round(res["restore"]["s"] + res["save"]["s"], 2)
    res["peak_gb"] = max(res[k]["peak_gb"] for k in ("restore", "run", "save"))
    Path(a.out).write_text(json.dumps(res, indent=1))
    print(f"saved in {res['save']['s']:.0f} s; peaks restore/run/save "
          f"{res['restore']['peak_gb']}/{res['run']['peak_gb']}/{res['save']['peak_gb']} GB; "
          f"digest {res['after']['digest']}", flush=True)


def _cpu():
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return ""


if __name__ == "__main__":
    main()
