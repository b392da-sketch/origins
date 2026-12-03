"""Stop a measurement before it starves the machine (4 December 2026: the review-049 trial took its runner down with
it, and a lost runner keeps no log at all).

    from gates import memguard; memguard.start("label")

A background thread reads this process's memory that cannot be dropped (anonymous pages) and the machine's available
memory a few times a second. It prints a line every `every` seconds, keeps the peak, and ends the process with code 9
and a last line naming the peak when available memory falls under ORIGINS_MEM_FLOOR_GB (default 1.5) or anonymous
memory passes ORIGINS_MEM_LIMIT_GB (if set). Measurement only; nothing in a gate uses it.
"""
import os
import sys
import threading
import time

PEAK = [0.0]


def _anon() -> float:
    try:
        for line in open("/proc/self/status"):
            if line.startswith("RssAnon:"):
                return int(line.split()[1]) / 1e6
    except OSError:
        pass
    return 0.0


def _available() -> float:
    try:
        for line in open("/proc/meminfo"):
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) / 1e6
    except OSError:
        pass
    return float("inf")


def peak() -> float:
    return max(PEAK[0], _anon())


def start(label: str, every: float = 30.0) -> None:
    floor = float(os.environ.get("ORIGINS_MEM_FLOOR_GB", 1.5))
    limit = float(os.environ.get("ORIGINS_MEM_LIMIT_GB", "inf"))
    t0 = time.time()

    def run():
        last = 0.0
        while True:
            a, av = _anon(), _available()
            PEAK[0] = max(PEAK[0], a)
            now = time.time() - t0
            if av < floor or a > limit:
                print(f"[memguard {label}] STOPPED at {now:.0f} s: {a:.2f} GB anon (peak {PEAK[0]:.2f}), "
                      f"{av:.2f} GB available", flush=True)
                sys.stdout.flush()
                os._exit(9)
            if now - last >= every:
                print(f"[memguard {label}] {now:.0f} s: {a:.2f} GB anon (peak {PEAK[0]:.2f}), {av:.2f} GB available",
                      flush=True)
                last = now
            time.sleep(0.2)

    threading.Thread(target=run, daemon=True).start()
