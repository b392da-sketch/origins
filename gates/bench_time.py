"""Time and profile one benchmark window: restore a fixture checkpoint, run it for a number of years exactly as the
gate's worker does, and save it as the worker does (docs/SCALE_DESIGN_NOTE.md, section 2; approved by Ben on
12 December 2026; Codex review 056).

    python -m gates.bench_time verify <fixture dir>
    python -m gates.bench_time time   <fixture dir> <out.json> [--years 20] [--profile <out.pstats>] [--no-reopen]

`verify` checks the bundle (its files, SHA256SUMS, and the sidecar's own archive hash, as the worker checks it) and
writes VERIFIED.json. The workflow then clears the file cache, and `time` reads nothing of the archive before the
restore timer starts: it checks only that the files' sizes and times are those verified (review 056, finding 1).

`time` uses the worker's set-up (gate overrides, institutions, the gate's observers), restores the saved planet and
the archive, runs the worker's yearly loop (engine step, probe, census) and saves as the worker does: the planet, the
archive, the sidecar with the probe and the archive's sha256, and the renames. The run must advance exactly 4 ticks a
year (review 056).

Memory: the process's peak resident set (VmHWM, which counts resident mapped pages) is read and then reset at each
boundary, so every moment of the process belongs to one interval: setup, restore, run, save, after. A reset is
checked by reading VmHWM again; if one fails, that interval's peak is marked unavailable (review 056, finding 2).
`peak_gb` is the highest of all intervals that were measured.

Replay fingerprints are computed after the save, outside the timers: persist.digest, the probe's hash, a hash of
the complete ordered event list and polity log, and a hash of the explanation chains of fixed events (the first,
quartiles, the last). With reopening (the default) the saved archive is then restored and must give the same
fingerprints (review 056, finding 3). With --profile the run phase is profiled; profiled timings are not speed
figures.
"""
import argparse
import cProfile
import gc
import hashlib
import json
import math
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


BENCH_INTERVALS = ("restore", "run", "save")


class Peaks:
    """Each interval's own peak: VmHWM read at its end, then reset and checked."""

    def __init__(self):
        self.intervals = {}
        self.current = None
        self.ok = True

    def boundary(self, next_name):
        if self.current is not None:
            v = _status("VmHWM") if self.ok else float("nan")
            self.intervals[self.current] = round(v, 3) if math.isfinite(v) else None   # NaN: unavailable
        try:
            Path("/proc/self/clear_refs").write_text("5")
            hwm, rss = _status("VmHWM"), _status("VmRSS")
            # after a reset the high-water mark is the current resident set (allowing for pages touched meanwhile)
            self.ok = math.isfinite(hwm) and hwm <= rss + 0.05
        except OSError:
            self.ok = False
        self.current = next_name

    def finish(self):
        self.boundary(None)
        bench = [self.intervals.get(k) for k in BENCH_INTERVALS]
        return {"intervals_gb": self.intervals,
                "all_reset": all(v is not None for v in self.intervals.values()),
                # the target's scope: restore, run and save; "after" (replay verification) is reported apart
                # (Codex recheck of 056, finding 1)
                "peak_gb": max(bench) if all(v is not None for v in bench) else None,
                "verify_peak_gb": self.intervals.get("after")}


def _files(d: Path):
    return {f: [(d / f).stat().st_size, (d / f).stat().st_mtime_ns] for f in bench_check.FILES}


def verify(d: Path):
    """The bundle, read in full (before the file cache is cleared): returns and records its identity."""
    bench_check.whole(d)
    listed = dict(reversed(l.split()) for l in (d / "SHA256SUMS").read_text().splitlines() if l.strip())
    sums = {f: bench_check.sha(d / f) for f in bench_check.FILES}
    for f in bench_check.FILES:
        if listed.get(f) != sums[f]:
            bench_check.fail(f"{f} does not match SHA256SUMS")
    meta = json.loads((d / "w4_s9.json").read_text())
    if meta.get("archive_sha256") != sums["w4_s9.zip"]:
        bench_check.fail("the sidecar was not written with this archive")
    prov = json.loads((d / "PROVENANCE.json").read_text())
    rec = {"input_sha256": sums, "files": _files(d), "provenance": prov}
    (d / "VERIFIED.json").write_text(json.dumps(rec, indent=1))
    print(f"verified fixture stage {prov['stage']}, year {prov['year']}", flush=True)
    return rec


def history_hashes(w):
    """The complete ordered history and fixed explanations (persist.digest covers only recent events)."""
    from origins import explain
    from origins.sim import polity
    h = hashlib.sha256()
    for e in w.events:
        h.update(json.dumps(e, sort_keys=True, default=str).encode())
        h.update(b"\n")
    # the polity log from its stored arrays, not expanded into rows (Codex recheck of 056, finding 1)
    h.update(json.dumps(polity.to_json(w, with_log=False), sort_keys=True, default=str).encode())
    import numpy as np
    for k, v in sorted(polity.log_arrays(w).items()):
        h.update(k.encode())
        h.update(np.ascontiguousarray(v).tobytes())
    n = len(w.events)
    ids = sorted({0, n // 4, n // 2, 3 * n // 4, n - 1}) if n else []
    x = hashlib.sha256()
    for i in ids:
        x.update(json.dumps(explain.chain(w, {"event": i}, depth=5), sort_keys=True, default=str).encode())
    return {"history_sha256": h.hexdigest(), "explain_sha256": x.hexdigest(), "explained_events": ids}


VERIFIER = 2      # the fingerprint's format: 2 hashes the polity log from its arrays (1, at b268db5, from its rows)


def fingerprint(w, pr):
    from origins import persist
    return {"verifier": VERIFIER, "t": int(w.t), "year": int(w.year), "people": int(w.population()), "bands": len(w.living_bands()),
            "events": len(w.events), "digest": persist.digest(w),
            "probe_sha256": hashlib.sha256(json.dumps(pr, sort_keys=True, default=str).encode()).hexdigest(),
            **history_hashes(w)}


def time_window(d: Path, out: Path, years: int, profile: str, reopen: bool):
    ver = json.loads((d / "VERIFIED.json").read_text())
    if ver["files"] != _files(d):
        bench_check.fail("the fixture's files changed after verification")
    peaks = Peaks()
    peaks.boundary("setup")
    from origins import engine, params, persist
    from gates.g0 import _env

    g2.apply_overrides()
    params.INSTITUTIONS = True
    g4.install_observers()
    cp = d / "w4_s9.zip"
    meta = json.loads((d / "w4_s9.json").read_text())
    prov = ver["provenance"]
    res = {"fixture": {"stage": prov["stage"], "year": prov["year"], "run": prov["run"], "chain": prov.get("chain"),
                       "input_sha256": ver["input_sha256"], "converted_from": ver.get("converted_from")},
           "env": {**_env(), "params": g4._params_digest(), "machine": platform.machine(), "cpu": _cpu()},
           "code": os.environ.get("BENCH_CODE", ""), "years": years, "profiled": bool(profile)}

    # restore: the saved planet, then the archive
    gc.collect()
    peaks.boundary("restore")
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
                      "archive_mib": round(cp.stat().st_size / 2 ** 20, 1)}
    res["world"] = {"t": int(w.t), "year": int(w.year), "people": int(w.population()),
                    "bands": len(w.living_bands()), "events": len(w.events)}
    print(f"restored year {w.year} in {t2 - t0:.0f} s", flush=True)

    # run: the worker's yearly loop, observers included
    pr = meta["probe"]
    g4._PR["pr"] = pr
    gc.collect()
    peaks.boundary("run")
    per_year, obs = [], []
    prof = cProfile.Profile() if profile else None
    t_start, end = int(w.t), w.year + years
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
    if len(per_year) != years or int(w.t) != t_start + 4 * years:
        bench_check.fail(f"the window ended after {len(per_year)} of {years} years (tick {w.t}, expected "
                         f"{t_start + 4 * years})")
    res["run"] = {"s": round(run_s, 2), "s_per_year_mean": round(run_s / years, 3),
                  "s_per_year_median": round(statistics.median(per_year), 3), "per_year": per_year,
                  "observers_s": round(sum(obs), 2), "ticks": [t_start, int(w.t)]}
    print(f"ran {years} years in {run_s:.0f} s ({res['run']['s_per_year_mean']} s a year)", flush=True)

    # save: as the worker saves (gates/g4.py, worker): planet, archive, sidecar with the archive's hash, renames
    tmpd = Path(tempfile.mkdtemp(dir=d.parent))
    try:
        peaks.boundary("save")
        scp, smeta = tmpd / "w4_s9.zip", tmpd / "w4_s9.json"
        ts = time.perf_counter()
        g2.save_planet(scp, w.planet)
        gc.collect()
        t0 = time.perf_counter()
        tmp, mtmp = scp.with_suffix(".tmp"), smeta.with_suffix(".jtmp")
        persist.to_file(w, tmp, fast=True)
        t1 = time.perf_counter()
        mtmp.write_text(json.dumps({"t": int(w.t), "seconds": 0.0, "year": w.year, "ws": 4, "rs": 9, "arm": "",
                                    "probe": pr, "archive_sha256": g4._sha256(tmp)}))
        tmp.replace(scp)
        mtmp.replace(smeta)
        t2 = time.perf_counter()
        res["save"] = {"s": round(t2 - t0, 2), "archive_s": round(t1 - t0, 2), "planet_and_gc_s": round(t0 - ts, 2),
                       "archive_mib": round(scp.stat().st_size / 2 ** 20, 1)}
        peaks.boundary("after")
        res["restore_plus_save_s"] = round(res["restore"]["s"] + res["save"]["s"], 2)
        res["memory"] = {"intervals_gb": dict(peaks.intervals), "partial": True}
        out.write_text(json.dumps(res, indent=1))          # the timings survive a failure in the verification
        if prof:
            _dump_profile(prof, profile)
        res["after"] = fingerprint(w, pr)
        if reopen:                                        # the saved world restores to the same state
            fp = res["after"]
            del w
            g4._PR["pr"] = None
            gc.collect()
            t0 = time.perf_counter()
            w2 = persist.from_file(scp, g2.resume_planet(scp, 4))
            res["reopen"] = {"s": round(time.perf_counter() - t0, 2)}
            back = fingerprint(w2, json.loads(smeta.read_text())["probe"])
            res["reopen"]["same"] = back == fp
            if not res["reopen"]["same"]:
                res["reopen"]["differs"] = {k: (fp[k], back[k]) for k in fp if fp[k] != back.get(k)}
    finally:
        shutil.rmtree(tmpd, ignore_errors=True)
    res["memory"] = peaks.finish()
    out.write_text(json.dumps(res, indent=1))
    print(f"saved in {res['save']['s']:.0f} s; memory {res['memory']}; digest {res['after']['digest']}; "
          f"reopened same: {res.get('reopen', {}).get('same')}", flush=True)
    if reopen and not res["reopen"]["same"]:
        bench_check.fail(f"the saved world restores differently: {res['reopen']['differs']}")


def _dump_profile(prof, path):
    import io
    import pstats
    prof.dump_stats(path)
    for key in ("cumulative", "tottime"):
        s = io.StringIO()
        pstats.Stats(path, stream=s).sort_stats(key).print_stats(60)
        Path(path).with_suffix(f".{key}.txt").write_text(s.getvalue())


def _cpu():
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["verify", "time"])
    ap.add_argument("fixture")
    ap.add_argument("out", nargs="?")
    ap.add_argument("--years", type=int, default=20)
    ap.add_argument("--profile", default="")
    ap.add_argument("--no-reopen", action="store_true")
    a = ap.parse_args()
    if a.what == "verify":
        verify(Path(a.fixture))
    else:
        time_window(Path(a.fixture), Path(a.out), a.years, a.profile, not a.no_reopen)


if __name__ == "__main__":
    main()
