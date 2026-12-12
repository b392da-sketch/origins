"""Usage: python -I gates/g4a_rescore_extract.py <release folder> <records.tsv> <new rows folder>.
(Each record must also name its own planet, seed and arm as its file name does, and be completed.)

Extract the scored rows of check 2 from each released record: (year, band, connected people, farming, invention).
The filter is gates/g4_report.py::invention_rho's: whole centuries (_rows), techniques it could invent > 0, a recorded
connected population; non-finite values are left out and counted.

Fail-closed (Codex review 053, finding 1): every file named in the manifest must be present and match its size and
sha256 before anything is extracted; the output folder must be new or empty, so no extraction from another source is
reused; each extraction records the sha256 of the record it came from."""
import gzip
import hashlib
import json
import math
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from gates import g4_report as R  # noqa: E402

NAME = re.compile(r"run_w(\d+)_s(\d+)(?:_([a-z0-9]+))?\.json\.gz$")


def main(src, manifest, out):
    rows_m = [l.rstrip("\n").split("\t") for l in manifest.read_text().splitlines() if l.strip()]
    want = {name: (int(size), sha) for name, size, sha in rows_m}
    bad = []
    for name, (size, sha) in sorted(want.items()):
        f = src / name
        if not f.is_file():
            bad.append(f"{name}: missing")
            continue
        b = f.read_bytes()
        if len(b) != size or hashlib.sha256(b).hexdigest() != sha:
            bad.append(f"{name}: does not match the manifest")
    if bad:
        sys.exit("not extracted: " + "; ".join(bad))
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        sys.exit(f"not extracted: {out} is not empty; extract into a new folder")
    for name in sorted(want):
        m = NAME.match(name)
        if not m:
            continue
        raw = (src / name).read_bytes()
        r = json.loads(gzip.decompress(raw))
        ident = (int(r.get("world_seed", -1)), int(r.get("run_seed", -1)), r.get("arm") or "")
        if ident != (int(m.group(1)), int(m.group(2)), m.group(3) or "") or r.get("status") != "completed":
            # the record's own identity and completion, not only its file name (Codex's recheck of review 053, 2)
            sys.exit(f"not extracted: {name} records planet {ident[0]} seed {ident[1]} arm '{ident[2]}', "
                     f"status {r.get('status')!r}")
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
        np.savez(out / (name[:-8] + ".npz"), rows=a, planet=int(m.group(1)), seed=int(m.group(2)),
                 arm=m.group(3) or "", missing=missing, nonfinite=nonfinite, source=name,
                 source_sha256=want[name][1])
        print(name, len(a), int(a[:, 4].sum()) if len(a) else 0, "missing", missing, "nonfinite", nonfinite,
              flush=True)
        del r


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
