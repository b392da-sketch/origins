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
    t0 = time.time()
    w = persist.from_file(src, _planet(planet))
    print(f"restored year {w.year} in {time.time() - t0:.0f} s; {w.population():,} people, "
          f"{len(w.living_bands()):,} bands", flush=True)
    engine.step(w, 4)                                     # one year to warm caches
    t0 = time.time()
    engine.step(w, 4)
    print(f"one year unprofiled: {time.time() - t0:.1f} s", flush=True)
    pr = cProfile.Profile()
    pr.enable()
    engine.step(w, 4 * years)
    pr.disable()
    pr.dump_stats(out + ".pstats")
    with open(out + ".txt", "w") as f:
        st = pstats.Stats(pr, stream=f)
        f.write(f"year {w.year}; {years} profiled years\n")
        st.sort_stats("cumulative").print_stats(90)
        st.sort_stats("tottime").print_stats(60)
    print(open(out + ".txt").read()[:20000])


if __name__ == "__main__":
    main()
