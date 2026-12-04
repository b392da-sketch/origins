"""Moving a finished history's result out of a stage: the record and the files beside it, checked at every copy
(Codex's recheck of review 049, finding 1: run_job.sh checked only the record, copied the files beside it with errors
ignored, and then retired the history's checkpoint, so a short write could publish a history whose evidence was cut).

    python -m gates.companions stage <results> <out> <evidence>

For each record run_w…_s…[_arm].json in <results>: the record must read as JSON; each file it names under
`companions` (gates/g3.py write_record: its size and sha256) must be present and whole; then the record is copied to
<out> and its companions to <evidence>, and each copy is checked against the size and sha256 again. A history that
fails any of this has nothing of it left in <out> or <evidence>, so it does not count as finished and its checkpoint
is kept (run_job.sh decides from <out>). Exit 1 if any history failed. Records written before the record named its
companions (4 December 2026) are copied with whatever companions they have, unchecked."""
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

RECORD = re.compile(r"run_w\d+_s\d+(_[a-z0-9]+)?\.json")


def digest(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def whole(p: Path, want: dict) -> bool:
    return p.is_file() and p.stat().st_size == want["bytes"] and digest(p) == want["sha256"]


def manifest(d: Path) -> int:
    """Print one row per file in d, sorted: name, bytes, sha256. Any file that cannot be read whole stops it with
    exit 1 and no rows, so a failed hash is never a blank field that matches another blank (Codex's fourth recheck of
    review 049: two failed sha256sum runs compared equal)."""
    try:
        rows = []
        for f in sorted(d.iterdir()):
            if f.is_file():
                h = digest(f)
                if len(h) != 64 or any(c not in "0123456789abcdef" for c in h):
                    raise ValueError(f"{f.name}: no digest")
                rows.append(f"{f.name}\t{f.stat().st_size}\t{h}")
    except (OSError, ValueError) as e:
        print(f"manifest of {d}: {e}", file=sys.stderr)
        return 1
    sys.stdout.write("".join(r + "\n" for r in rows))
    return 0


def stage(src: Path, out: Path, ev: Path) -> int:
    out.mkdir(parents=True, exist_ok=True)
    ev.mkdir(parents=True, exist_ok=True)
    bad = 0
    for rec in sorted(f for f in src.glob("run_*.json") if RECORD.fullmatch(f.name)):
        made = []
        try:
            text = rec.read_bytes()
            comp = json.loads(text).get("companions")
            stem = rec.name[:-len(".json")]
            if comp is None:                         # an older record: its companions as found
                names = {p.name: None for p in src.glob(stem + ".*") if p.name != rec.name and RECORD.fullmatch(
                    p.name) is None and not p.name.endswith(".part")}
            else:
                names = comp
            for name, want in names.items():
                p = src / name
                if want is not None and not whole(p, want):
                    raise ValueError(f"{name} is missing or not as written")
                d = ev / name
                made.append(d)
                shutil.copyfile(p, d)
                if want is not None and not whole(d, want):
                    raise ValueError(f"the copy of {name} is not whole")
            d = out / rec.name
            made.append(d)
            shutil.copyfile(rec, d)
            if d.read_bytes() != text:
                raise ValueError("the copy of the record is not whole")
            print(f"{rec.name}: record and {len(names)} companion files staged")
        except Exception as e:                       # (OSError from a short disk, ValueError, JSON errors)
            bad = 1
            for d in made:
                d.unlink(missing_ok=True)
            print(f"{rec.name}: NOT staged ({type(e).__name__}: {e}); the history keeps its checkpoint", flush=True)
    return bad


if __name__ == "__main__":
    if sys.argv[1] == "manifest":
        sys.exit(manifest(Path(sys.argv[2])))
    if sys.argv[1] != "stage":
        sys.exit(f"unknown command {sys.argv[1]}")
    sys.exit(stage(Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4])))
