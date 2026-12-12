"""Usage: python -I gates/g4a_rescore_extract.py <release folder> <rows folder>. Extract the scored rows of check 2 from each released record: (year, band, connected people, farming, invention).
The filter is gates/g4_report.py::invention_rho's: whole centuries (_rows), techniques it could invent > 0, a recorded
connected population; non-finite values are left out and counted."""
import sys, gzip, json, math, re
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from gates import g4_report as R

src, out = Path(sys.argv[1]), Path(sys.argv[2])
for f in sorted(src.glob("run_w*_s*.json.gz")):
    m = re.match(r"run_w(\d+)_s(\d+)(?:_([a-z0-9]+))?\.json\.gz$", f.name)
    if not m:
        continue
    dst = out / (f.name[:-8] + ".npz")
    if dst.exists():
        continue
    r = json.loads(gzip.decompress(f.read_bytes()))
    inv = R._by_century(r)[0]
    rows, nonfinite, missing = [], 0, 0
    for row in R._rows(r):
        if row[6] <= 0:
            continue
        if row[3] is None:
            missing += 1
            continue
        x = float(row[3])
        if not math.isfinite(x):
            nonfinite += 1
            continue
        rows.append((row[0], row[1], x, 1 if row[8] >= 0.5 else 0, 1 if inv.get((row[1], row[0]), 0) > 0 else 0))
    a = np.array(rows, dtype=float).reshape(-1, 5)
    np.savez(dst, rows=a, planet=int(m.group(1)), seed=int(m.group(2)), arm=m.group(3) or "",
             missing=missing, nonfinite=nonfinite, inventions=int(sum(1 for y, b, t in r.get("inventions_by_band", []))) if "inventions_by_band" in r else -1)
    print(f.name, len(a), int(a[:, 4].sum()) if len(a) else 0, "missing", missing, "nonfinite", nonfinite, flush=True)
    del r
