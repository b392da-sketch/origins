"""Profile a few years of a history from a gate checkpoint (G4a, 1 December 2026: planet 4 slowed by about a fifth a
stage after year 9,000, and a late checkpoint is too large to restore outside the runners).

    python -m gates.profile_ckpt <checkpoint.zip> <planet> <years> <out prefix>

Writes <prefix>.pstats, and <prefix>.txt with: seconds a year unprofiled (one year), the time per engine phase, and
cProfile's cumulative and own-time tables over the profiled years. Measurement only: nothing is saved back.
"""
import cProfile
import pstats
import sys
import time

from origins import engine, persist
from gates.g0 import _planet


def main():
    src, planet, years, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    from gates import memguard                            # a lost runner keeps no log (4 December 2026)
    memguard.start("profile", every=120)
    t0 = time.time()
    w = persist.from_file(src, _planet(planet))
    print(f"restored year {w.year} in {time.time() - t0:.0f} s; {w.population():,} people, "
          f"{len(w.living_bands()):,} bands", flush=True)
    pl = w.polity_log
    alive = sum(1 for p in w.polities.values() if getattr(p, "alive", True))
    print(f"polity log: {len(pl):,} rows kept (limit {getattr(pl, 'limit', '?'):,}), first year "
          f"{pl[0][0] if len(pl) else None}, {len(getattr(pl, 'folded', {})):,} polities folded; "
          f"{w.next_polity:,} polities made, {alive:,} alive", flush=True)
    if getattr(w, "load_warning", ""):                    # measured anyway, but marked (second recheck of 044)
        print(f"WARNING, arithmetic or versions differ from the checkpoint's: {w.load_warning}", flush=True)
    if years < 0:                                         # -1: finish the history as the gate would (review 049)
        import json as _json
        from pathlib import Path as _P
        from gates import g4
        meta = _P(src).with_suffix(".json")
        pr = _json.loads(meta.read_text())["probe"] if meta.exists() else {}
        g4.OUT = _P(out).parent / "records"
        t0 = time.time()
        g4.finish(w, int(w.world_seed), int(w.run_seed), 0.0, pr, "")
        print(f"finished the record in {time.time() - t0:.0f} s, {g4._rss():.2f} GB peak", flush=True)
        return
    if years == 0:
        return
    engine.step(w, 4)                                     # one year to warm caches
    t0 = time.time()
    engine.step(w, 4)
    print(f"one year unprofiled: {time.time() - t0:.1f} s", flush=True)
    # the gate's own yearly work (g2.probe and g4.census), as the gate runs it, from the checkpoint's probe
    import json
    from pathlib import Path
    from gates import g2, g4
    meta = Path(src).with_suffix(".json")
    probe = json.loads(meta.read_text())["probe"] if meta.exists() else g2.new_probe()
    t_eng = t_gate = 0.0
    pr = cProfile.Profile()
    pr.enable()
    for _ in range(years):
        t0 = time.time()
        engine.step(w, 4)
        t1 = time.time()
        g2.probe(w, probe)
        g4.census(w, probe)
        t_eng += t1 - t0
        t_gate += time.time() - t1
    pr.disable()
    print(f"profiled: engine {t_eng / years:.1f} s a year, gate probe and census {t_gate / years:.1f} s a year",
          flush=True)
    pr.dump_stats(out + ".pstats")
    with open(out + ".txt", "w") as f:
        st = pstats.Stats(pr, stream=f)
        f.write(f"year {w.year}; {years} profiled years; engine {t_eng / years:.1f} s a year, gate probe and census "
                f"{t_gate / years:.1f} s a year (profiled)\n")
        st.sort_stats("cumulative").print_stats(90)
        st.sort_stats("tottime").print_stats(60)
    print(open(out + ".txt").read()[:20000])


if __name__ == "__main__":
    main()
