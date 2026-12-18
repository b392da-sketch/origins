"""The history store (docs/HISTORY_STORE_CONTRACT.md, version 4; approved by Ben on 14 December 2026).

A history's growing record is kept as immutable segments beside its checkpoints, instead of being re-encoded into
every save. This module is the store itself and its checks (build piece 1). It knows nothing of the simulation; later
pieces connect `state.EventStore`, the compact, disease and polity logs, and the gate's worker to it.

Layout of a store folder:

    LOCK                      held by the one process using the store (G6)
    CURRENT                   {"generation": name, "sha256": hash of its GENERATION.json} (G5)
    generations/<name>/       one checkpoint: the caller's files, manifest.json, GENERATION.json
    streams/<stream>/         segments: <branch>-<seq>.seg (+ .idx and .kind for events)

Streams are of two kinds (G4, section 4):
- "events": lines framed as  number TAB kind-code TAB json-without-id-and-kind NEWLINE.  The frame is the only place
  the event's number and kind are stored; the reader rebuilds the event with keys id, t, kind, then the rest, so it
  is byte-identical (compact JSON) to the event written. An index of byte offsets (.idx, int64) and kind codes (.kind,
  uint16) accompanies each segment. Events sealed after later numbers were passed (outbreaks that ended) are written
  into the newest segment and listed in the manifest's late table.
- "array": raw rows of a fixed dtype and width after a fixed header; the row count follows from the size.

A generation's manifest names every segment it uses with its records, bytes and SHA-256; GENERATION.json binds the
generation's identity (history, branch, number, parent) to the hashes of its files; the archive and the manifest carry
the identity too, and CURRENT names the generation and the hash of its GENERATION.json. Every restore checks every
named byte and the event frames against the index (G4). Publication is durable and atomic at the rename of CURRENT
(G5). Nothing a complete generation names is ever moved or changed; clean-up removes only what no complete generation
names, under the lock (G6). The content digest is defined over the logical records in order, the same however the
history was segmented (G7).
"""
import hashlib
import json
import os
import types
from pathlib import Path

import numpy as np

FORMAT = 1
MAGIC = b"ORIGSEG1"
HEADER = 64                       # magic, then a JSON header padded with spaces to 64 bytes
_KEYS = ("id", "t", "kind")


class StoreError(Exception):
    """A store that cannot be used as asked: names the file or rule at fault."""


def _dumps(x):
    return json.dumps(x, separators=(",", ":"))


def _fsync_dir(p):
    try:
        fd = os.open(str(p), os.O_RDONLY)
    except OSError:                                   # Windows cannot open folders; renames there are durable
        return
    try:
        os.fsync(fd)
    except OSError:
        pass
    finally:
        os.close(fd)


def _sha_file(p, upto=None):
    h = hashlib.sha256()
    left = upto
    with open(p, "rb") as f:
        while True:
            n = 1 << 22 if left is None else min(1 << 22, left)
            if n == 0:
                break
            b = f.read(n)
            if not b:
                break
            h.update(b)
            if left is not None:
                left -= len(b)
    return h.hexdigest()


def freeze(x):
    """A read-only view of a sealed event: dicts become mapping proxies, lists tuples, all the way down (G2)."""
    if isinstance(x, dict):
        return types.MappingProxyType({k: freeze(v) for k, v in x.items()})
    if isinstance(x, list):
        return tuple(freeze(v) for v in x)
    return x


# ---------------------------------------------------------------- segment writers

class _ArrayWriter:
    def __init__(self, path, dtype, width):
        self.path, self.dtype, self.width = Path(path), np.dtype(dtype), int(width)
        head = _dumps({"format": FORMAT, "dtype": self.dtype.str, "width": self.width}).encode()
        if len(MAGIC) + len(head) > HEADER:
            raise StoreError(f"header too long for {path}")
        self._f = open(self.path, "xb")
        self._h = hashlib.sha256()
        self._write(MAGIC + head.ljust(HEADER - len(MAGIC), b" "))
        self.rows = 0

    def _write(self, b):
        self._f.write(b)
        self._h.update(b)

    def append(self, rows):
        a = np.ascontiguousarray(rows, dtype=self.dtype)
        if a.ndim == 1:
            a = a.reshape(-1, self.width) if self.width > 1 else a.reshape(-1, 1)
        if a.shape[1] != self.width:
            raise StoreError(f"{self.path.name}: rows of width {a.shape[1]}, stream width {self.width}")
        self._write(a.tobytes())
        self.rows += a.shape[0]

    def seal(self):
        self._f.flush()
        os.fsync(self._f.fileno())
        self._f.close()
        _fsync_dir(self.path.parent)
        return {"file": self.path.name, "rows": self.rows, "bytes": self.path.stat().st_size,
                "sha256": self._h.hexdigest()}


class _EventWriter:
    def __init__(self, path, first, kinds):
        self.path = Path(path)
        self.first = int(first)
        self.kinds = kinds                             # the store's kind table, shared, appended to
        self._f = open(self.path, "xb")
        self._h = hashlib.sha256()
        self._pos = 0
        self.offs, self.codes, self.numbers = [], [], []
        self.late = []                                 # (number, offset) of events sealed after their number passed

    def _code(self, kind):
        try:
            return self.kinds.index(kind)
        except ValueError:
            self.kinds.append(kind)
            return len(self.kinds) - 1

    def _line(self, number, e):
        keys = list(e)
        if keys[:3] != list(_KEYS):
            raise StoreError(f"event {number}: its keys begin {keys[:3]}, not id, t, kind")
        if e["id"] != number:
            raise StoreError(f"event {number}: its id is {e['id']}")
        code = self._code(e["kind"])
        body = {k: v for k, v in e.items() if k not in ("id", "kind")}
        b = f"{number}\t{code}\t".encode() + _dumps(body).encode() + b"\n"
        off = self._pos
        self._f.write(b)
        self._h.update(b)
        self._pos += len(b)
        return off, code

    def append(self, number, e):
        """The next event in number order (G3)."""
        expect = self.first + len(self.numbers)
        if number != expect:
            raise StoreError(f"event {number} sealed out of order (expected {expect})")
        off, code = self._line(number, e)
        self.offs.append(off)
        self.codes.append(code)
        self.numbers.append(number)

    def hole(self, number, kind):
        """A number whose event is kept in memory (a spreading outbreak): indexed, not yet written."""
        expect = self.first + len(self.numbers)
        if number != expect:
            raise StoreError(f"event {number} out of order (expected {expect})")
        self.offs.append(-1)
        self.codes.append(self._code(kind))
        self.numbers.append(number)

    def append_late(self, number, e):
        """An event whose number was passed while it was kept in memory, sealed now with its final contents."""
        off, _ = self._line(number, e)
        self.late.append((int(number), off))

    def seal(self):
        self._f.flush()
        os.fsync(self._f.fileno())
        self._f.close()
        idx = self.path.with_suffix(".idx")
        kin = self.path.with_suffix(".kind")
        np.asarray(self.offs, dtype="<i8").tofile(idx)
        np.asarray(self.codes, dtype="<u2").tofile(kin)
        for p in (idx, kin):
            with open(p, "rb+") as f:
                os.fsync(f.fileno())
        _fsync_dir(self.path.parent)
        return {"file": self.path.name, "first": self.first, "rows": len(self.numbers),
                "bytes": self.path.stat().st_size, "sha256": self._h.hexdigest(),
                "index": {"file": idx.name, "bytes": idx.stat().st_size, "sha256": _sha_file(idx)},
                "kinds_file": {"file": kin.name, "bytes": kin.stat().st_size, "sha256": _sha_file(kin)},
                "late": [[n, o] for n, o in self.late]}


# ---------------------------------------------------------------- the store

class Store:
    """One history's store, used by one process at a time (G6).

        s = Store.create(root, streams={"events": {"kind": "events"},
                                        "dz": {"kind": "array", "dtype": "<f4", "width": 5}})
        w = s.writer("dz"); w.append(rows) ...
        gen = s.publish({"archive.zip": path, ...}, identity_extra={...})
        s = Store.open(root);  m = s.restore()          # checks every byte and frame (G4)
    """

    def __init__(self, root):
        self.root = Path(root)
        self.streams_dir = self.root / "streams"
        self.gens_dir = self.root / "generations"
        self._locked = False
        self._writers = {}
        self.manifest = None            # the generation this process continues from (None: a new history)
        self.kinds = []

    # ---- lock (G6)
    def _lock(self):
        p = self.root / "LOCK"
        try:
            fd = os.open(str(p), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            raise StoreError(f"{p} exists (held by process {p.read_text().strip() or '?'}); "
                             "if that process has ended, remove the lock by hand")
        with os.fdopen(fd, "w") as f:
            f.write(str(os.getpid()))
        self._locked = True

    def close(self):
        if self._writers:
            raise StoreError(f"closing with open segments: {sorted(self._writers)}; publish or abandon first")
        if self._locked:
            (self.root / "LOCK").unlink()
            self._locked = False

    def abandon(self):
        """Drop open segments without publishing (they stay on disk, unreferenced, until clean-up)."""
        for w in self._writers.values():
            try:
                w._f.close()
            except OSError:
                pass
        self._writers = {}

    # ---- creating and opening
    @classmethod
    def create(cls, root, streams):
        s = cls(root)
        s.root.mkdir(parents=True, exist_ok=False)
        s._lock()
        s.streams_dir.mkdir()
        s.gens_dir.mkdir()
        for name, spec in streams.items():
            (s.streams_dir / name).mkdir()
        s.history = os.urandom(8).hex()               # not a simulation draw: the store's own identity
        s.branch = "b0"
        s.number = 0
        s.parent = None
        s.spec = {k: dict(v) for k, v in streams.items()}
        s.segments = {k: [] for k in streams}
        s.late = {}
        s.fold = {}
        s.kept = {}
        _fsync_dir(s.root)
        return s

    @classmethod
    def open(cls, root, generation=None, branch=None):
        """Open a store at CURRENT (or a named generation) and check it fully (G4). Continuing from a generation
        that is not the newest of its branch, or naming `branch`, starts a new branch (G6)."""
        s = cls(root)
        if not s.root.is_dir():
            raise StoreError(f"no store at {root}")
        s._lock()
        try:
            m = s.restore(generation)
        except Exception:
            s.close()
            raise
        s.history, s.spec = m["history"], m["streams_spec"]
        s.segments = {k: list(v) for k, v in m["segments"].items()}
        s.late = {k: [list(x) for x in v] for k, v in m["late"].items()}
        s.fold = dict(m.get("fold", {}))
        s.kept = {k: list(v) for k, v in m.get("kept", {}).items()}
        s.kinds = list(m["kinds"])
        s.parent = [m["branch"], m["number"]]
        newest = max((g for g in s._complete() if g["branch"] == m["branch"]), key=lambda g: g["number"])
        if branch is not None or newest["number"] != m["number"]:
            used = {g["branch"] for g in s._complete()}
            s.branch = branch or next(f"b{i}" for i in range(1, 10 ** 6) if f"b{i}" not in used)
            if s.branch in used:
                raise StoreError(f"branch {s.branch} already exists")
        else:
            s.branch = m["branch"]
        s.number = max((g["number"] for g in s._complete() if g["branch"] == s.branch), default=m["number"])
        s.manifest = m
        return s

    # ---- writing
    def _seq(self, stream):
        used = {p.name.split(".")[0] for p in (self.streams_dir / stream).iterdir()}
        i = 0
        while f"{self.branch}-{i:06d}" in used:
            i += 1
        return f"{self.branch}-{i:06d}"

    def writer(self, stream):
        if stream in self._writers:
            return self._writers[stream]
        spec = self.spec[stream]
        path = self.streams_dir / stream / f"{self._seq(stream)}.seg"
        if spec["kind"] == "array":
            w = _ArrayWriter(path, spec["dtype"], spec["width"])
        else:
            w = _EventWriter(path, self.count(stream), self.kinds)
        self._writers[stream] = w
        return w

    def count(self, stream):
        """Records in a stream: sealed, plus those in its open segment."""
        n = sum(seg["rows"] for seg in self.segments[stream])
        w = self._writers.get(stream)
        return n + (len(w.numbers) if isinstance(w, _EventWriter) else w.rows if w else 0)

    def next_identity(self):
        """The identity the next published generation will have, for the caller to write into its archive before
        publishing (G4: the archive records it, and a restore checks it with `check_identity`)."""
        return {"history": self.history, "branch": self.branch, "number": self.number + 1, "parent": self.parent}

    @staticmethod
    def check_identity(manifest, recorded):
        """The identity an archive recorded must be its generation's (G4)."""
        want = {k: manifest[k] for k in ("history", "branch", "number", "parent")}
        if recorded != want:
            raise StoreError(f"the archive records identity {recorded}, its generation is {want}")

    def set_kept(self, stream, numbers):
        """Event numbers whose dicts are held in the generation's mutable part (spreading outbreaks, G2)."""
        self.kept[stream] = sorted(int(n) for n in numbers)

    def set_fold(self, stream, offset):
        """A reader's start offset over unchanged files (the polity log's fold, G2, G3)."""
        if not 0 <= offset <= self.count(stream):
            raise StoreError(f"fold offset {offset} outside {stream}'s {self.count(stream)} rows")
        self.fold[stream] = int(offset)

    def publish(self, files, identity_extra=None, name=None, fail_at=None):
        """Seal the open segments and publish one generation holding `files` ({name: path}), durably and atomically
        (G5). Returns the generation's name. `fail_at` stops at a named step (crash tests only)."""
        def step(s):
            if fail_at == s:
                raise _Crash(s)
        for stream, w in sorted(self._writers.items()):
            info = w.seal()
            late = info.pop("late", [])
            self.segments[stream].append(info)
            if late:
                self.late.setdefault(stream, []).extend([n, info["file"], o] for n, o in late)
        self._writers = {}
        step("sealed")
        number = self.number + 1
        gname = name or f"{self.branch}-{number:06d}"
        final = self.gens_dir / gname
        if final.exists():
            raise StoreError(f"generation {gname} exists")
        tmp = self.gens_dir / f".tmp-{gname}-{os.urandom(4).hex()}"      # never reused after a crash
        tmp.mkdir()
        identity = self.next_identity()
        hashes = {}
        for fname, src in sorted(files.items()):
            dst = tmp / fname
            with open(src, "rb") as a, open(dst, "wb") as b:
                while True:
                    chunk = a.read(1 << 22)
                    if not chunk:
                        break
                    b.write(chunk)
                b.flush()
                os.fsync(b.fileno())
            hashes[fname] = _sha_file(dst)
        step("files")
        manifest = {"format": FORMAT, **identity, "streams_spec": self.spec, "segments": self.segments,
                    "late": self.late, "fold": self.fold, "kept": self.kept, "kinds": self.kinds, "extra": identity_extra or {}}
        (tmp / "manifest.json").write_text(_dumps(manifest))
        hashes["manifest.json"] = _sha_file(tmp / "manifest.json")
        (tmp / "GENERATION.json").write_text(_dumps({**identity, "files": hashes}))
        for p in ("manifest.json", "GENERATION.json"):
            with open(tmp / p, "rb+") as f:
                os.fsync(f.fileno())
        _fsync_dir(tmp)
        step("generation")
        os.replace(tmp, final)
        _fsync_dir(self.gens_dir)
        step("renamed")
        cur = {"generation": gname, "sha256": _sha_file(final / "GENERATION.json")}
        ctmp = self.root / "CURRENT.tmp"
        ctmp.write_text(_dumps(cur))
        with open(ctmp, "rb+") as f:
            os.fsync(f.fileno())
        os.replace(ctmp, self.root / "CURRENT")
        _fsync_dir(self.root)
        step("current")
        self.number = number
        self.parent = [self.branch, number]
        self.manifest = manifest
        return gname

    # ---- reading and checking (G4)
    def _complete(self):
        out = []
        for d in sorted(self.gens_dir.iterdir()):
            if d.name.startswith(".tmp-") or not (d / "GENERATION.json").is_file():
                continue
            try:
                g = json.loads((d / "GENERATION.json").read_text())
            except ValueError:
                continue
            out.append({**g, "name": d.name})
        return out

    def restore(self, generation=None):
        """The manifest of CURRENT (or `generation`), after checking that the generation's parts agree, every byte
        of every named file, and the event frames against the index. Raises StoreError naming what failed."""
        if generation is None:
            cur = self.root / "CURRENT"
            if not cur.is_file():
                raise StoreError("no CURRENT: nothing has been published")
            c = json.loads(cur.read_text())
            generation, want = c["generation"], c["sha256"]
        else:
            want = None
        d = self.gens_dir / generation
        gfile = d / "GENERATION.json"
        if not gfile.is_file():
            raise StoreError(f"generation {generation} is missing or incomplete")
        if want is not None and _sha_file(gfile) != want:
            raise StoreError(f"{gfile} does not match CURRENT")
        g = json.loads(gfile.read_text())
        for fname, h in g["files"].items():
            p = d / fname
            if not p.is_file() or _sha_file(p) != h:
                raise StoreError(f"{p} is missing or does not match GENERATION.json")
        m = json.loads((d / "manifest.json").read_text())
        for k in ("history", "branch", "number", "parent"):
            if m.get(k) != g.get(k):
                raise StoreError(f"manifest of {generation} names {k} {m.get(k)!r}, GENERATION.json {g.get(k)!r}")
        if m.get("format") != FORMAT:
            raise StoreError(f"manifest of {generation} has format {m.get('format')}, this code reads {FORMAT}")
        self._check(m)
        m["generation"] = generation
        return m

    def _check(self, m):
        for stream, segs in m["segments"].items():
            spec = m["streams_spec"][stream]
            sdir = self.streams_dir / stream
            if spec["kind"] == "array":
                rowb = np.dtype(spec["dtype"]).itemsize * spec["width"]
                for seg in segs:
                    p = sdir / seg["file"]
                    self._bytes(p, seg)
                    head = p.open("rb").read(HEADER)
                    if not head.startswith(MAGIC):
                        raise StoreError(f"{p}: not a segment")
                    h = json.loads(head[len(MAGIC):].decode())
                    if (np.dtype(h["dtype"]) != np.dtype(spec["dtype"]) or h["width"] != spec["width"]
                            or (seg["bytes"] - HEADER) != seg["rows"] * rowb):
                        raise StoreError(f"{p}: header or size disagrees with the manifest")
            else:
                self._check_events(m, stream, sdir, segs)
            fold = m.get("fold", {}).get(stream)
            if fold is not None and not 0 <= fold <= sum(s["rows"] for s in segs):
                raise StoreError(f"{stream}: fold offset {fold} outside its rows")

    @staticmethod
    def _bytes(p, seg):
        if not p.is_file():
            raise StoreError(f"{p} is missing")
        if p.stat().st_size != seg["bytes"]:
            raise StoreError(f"{p} has {p.stat().st_size} bytes, the manifest {seg['bytes']}")
        if _sha_file(p) != seg["sha256"]:
            raise StoreError(f"{p} does not match its hash")

    def _check_events(self, m, stream, sdir, segs):
        nk = len(m["kinds"])
        kept = set(m.get("kept", {}).get(stream, []))
        late = {}
        for n, f, o in m["late"].get(stream, []):
            if n in late:
                raise StoreError(f"{stream}: event {n} sealed late twice")
            late[n] = (f, o)
        allcodes = []
        expect = 0
        for seg in segs:                                   # bytes and index shape first
            p = sdir / seg["file"]
            self._bytes(p, seg)
            for key in ("index", "kinds_file"):
                self._bytes(sdir / seg[key]["file"], seg[key])
            offs = np.fromfile(sdir / seg["index"]["file"], dtype="<i8")
            codes = np.fromfile(sdir / seg["kinds_file"]["file"], dtype="<u2")
            if seg["first"] != expect or len(offs) != seg["rows"] or len(codes) != seg["rows"]:
                raise StoreError(f"{p}: index does not cover events {expect}.. in order ({seg['rows']} rows)")
            if len(codes) and int(codes.max()) >= nk:
                raise StoreError(f"{p}: kind code beyond the kind table")
            allcodes.append(codes)
            expect += seg["rows"]
        total = expect
        allcodes = np.concatenate(allcodes) if allcodes else np.zeros(0, "<u2")
        for n, (f, o) in late.items():
            if not 0 <= n < total:
                raise StoreError(f"{stream}: late event {n} beyond the index")
        for seg in segs:                                   # then every line's frame (G4)
            p = sdir / seg["file"]
            offs = np.fromfile(sdir / seg["index"]["file"], dtype="<i8")
            want = {}
            for i, off in enumerate(offs.tolist()):
                num = seg["first"] + i
                if off >= 0:
                    want[off] = (num, int(allcodes[num]))
                elif num not in late and num not in kept:
                    raise StoreError(f"{p}: event {num} is a gap with no late entry and is not kept")
                elif num in late and num in kept:
                    raise StoreError(f"{p}: event {num} is both sealed late and kept")
            for n, (f, o) in late.items():
                if f == seg["file"]:
                    if o in want:
                        raise StoreError(f"{p}: late event {n} overlaps another line")
                    want[o] = (n, int(allcodes[n]))
            pos = 0
            with open(p, "rb") as fh:
                for line in fh:
                    t1 = line.find(b"\t")
                    t2 = line.find(b"\t", t1 + 1)
                    if t1 < 1 or t2 < 0 or not line.endswith(b"\n"):
                        raise StoreError(f"{p}: malformed line at byte {pos}")
                    got = (int(line[:t1]), int(line[t1 + 1:t2]))
                    if want.pop(pos, None) != got:
                        raise StoreError(f"{p}: the line at byte {pos} (event {got[0]}, kind {got[1]}) is not the "
                                         "record its index names")
                    pos += len(line)
            if want:
                raise StoreError(f"{p}: {len(want)} index entries name no line")
        for n in late:
            if offs_of(n, segs, sdir) != -1:
                raise StoreError(f"{stream}: late event {n} also has an ordinary index entry")

    # ---- clean-up (G6)
    def cleanup(self):
        """Remove every segment and temporary generation that no complete generation names. Requires the lock and
        no open segments (so no save is in progress in this process, and no other process holds the store)."""
        if not self._locked:
            raise StoreError("clean-up needs the store's lock")
        if self._writers:
            raise StoreError("clean-up refused while segments are open")
        keep = set()
        for g in self._complete():
            m = json.loads((self.gens_dir / g["name"] / "manifest.json").read_text())
            for stream, segs in m["segments"].items():
                for seg in segs:
                    keep.add((stream, seg["file"]))
                    for key in ("index", "kinds_file"):
                        if key in seg:
                            keep.add((stream, seg[key]["file"]))
        removed = []
        for sd in self.streams_dir.iterdir():
            for p in sd.iterdir():
                if (sd.name, p.name) not in keep:
                    p.unlink()
                    removed.append(f"{sd.name}/{p.name}")
        for d in self.gens_dir.iterdir():
            if d.name.startswith(".tmp-"):
                for p in d.iterdir():
                    p.unlink()
                d.rmdir()
                removed.append(f"generations/{d.name}")
        return sorted(removed)


class _Crash(Exception):
    pass


def offs_of(num, segs, sdir):
    for seg in segs:
        if seg["first"] <= num < seg["first"] + seg["rows"]:
            return int(np.fromfile(sdir / seg["index"]["file"], dtype="<i8")[num - seg["first"]])
    return None


# ---------------------------------------------------------------- readers

class EventReader:
    """The sealed events of one generation, by number (G3, G8). Reading parses one line; the event is rebuilt with
    keys id, t, kind, then the rest (byte-identical as compact JSON to the event written). A stored JSON holding id or
    kind is a format error (G4). Gaps (kept events) return None: their dicts live in the checkpoint."""

    def __init__(self, store_root, manifest, stream="events"):
        self.sdir = Path(store_root) / "streams" / stream
        self.kinds = manifest["kinds"]
        self.segs = manifest["segments"][stream]
        self.late = {n: (f, o) for n, f, o in manifest["late"].get(stream, [])}
        self._offs = [np.fromfile(self.sdir / s["index"]["file"], dtype="<i8") for s in self.segs]
        self._codes = [np.fromfile(self.sdir / s["kinds_file"]["file"], dtype="<u2") for s in self.segs]
        self._fh = {}
        self.n = sum(s["rows"] for s in self.segs)

    def __len__(self):
        return self.n

    def _where(self, num):
        if num in self.late:
            return self.late[num]
        for s, offs in zip(self.segs, self._offs):
            if s["first"] <= num < s["first"] + s["rows"]:
                o = int(offs[num - s["first"]])
                return (s["file"], o) if o >= 0 else None
        raise IndexError(num)

    def kind(self, num):
        for s, codes in zip(self.segs, self._codes):
            if s["first"] <= num < s["first"] + s["rows"]:
                return self.kinds[int(codes[num - s["first"]])]
        raise IndexError(num)

    def _line(self, f, o):
        fh = self._fh.get(f)
        if fh is None:
            fh = self._fh[f] = open(self.sdir / f, "rb")
        fh.seek(o)
        return fh.readline()

    def get(self, num, frozen=True):
        w = self._where(num)
        if w is None:
            return None
        line = self._line(*w)
        t1 = line.index(b"\t")
        t2 = line.index(b"\t", t1 + 1)
        n, code = int(line[:t1]), int(line[t1 + 1:t2])
        if n != num:
            raise StoreError(f"{w[0]}: the line for event {num} carries {n}")
        body = json.loads(line[t2 + 1:])
        if "id" in body or "kind" in body:
            raise StoreError(f"{w[0]}: event {num} repeats its id or kind in its JSON")
        e = {"id": n, "t": body.pop("t"), "kind": self.kinds[code]}
        e.update(body)
        return freeze(e) if frozen else e

    def close(self):
        for fh in self._fh.values():
            fh.close()
        self._fh = {}


class ArrayReader:
    """The rows of an array stream across its segments, mapped, not loaded (G8, G9)."""

    def __init__(self, store_root, manifest, stream):
        spec = manifest["streams_spec"][stream]
        sdir = Path(store_root) / "streams" / stream
        self.dtype, self.width = np.dtype(spec["dtype"]), spec["width"]
        self.parts = [np.memmap(sdir / s["file"], dtype=self.dtype, mode="r", offset=HEADER,
                                shape=(s["rows"], self.width)) if s["rows"] else
                      np.zeros((0, self.width), self.dtype) for s in manifest["segments"][stream]]
        self.starts = np.cumsum([0] + [len(p) for p in self.parts])
        self.fold = manifest.get("fold", {}).get(stream, 0)

    def __len__(self):
        return int(self.starts[-1])

    def row(self, i):
        """Row by physical number (G3)."""
        k = int(np.searchsorted(self.starts, i, side="right") - 1)
        return self.parts[k][i - self.starts[k]]

    def rows(self):
        for p in self.parts:
            yield from (p[j:j + 65536] for j in range(0, len(p), 65536))


def content_digest(store_root, manifest, kept=None):
    """The whole-history digest over logical content in a fixed order (G7): every stream in name order; events in
    number order as rebuilt (kept events taken from `kept` {stream: {number: event}}), arrays as rows with their dtype
    and width, and each stream's fold offset. Independent of how the history was segmented or saved."""
    h = hashlib.sha256()
    kept = kept or {}
    for stream in sorted(manifest["streams_spec"]):
        spec = manifest["streams_spec"][stream]
        h.update(_dumps({"stream": stream, "kind": spec["kind"], "fold": manifest.get("fold", {}).get(stream, 0)})
                 .encode())
        if spec["kind"] == "events":
            r = EventReader(store_root, manifest, stream)
            mine = kept.get(stream, {})
            for num in range(len(r)):
                e = r.get(num, frozen=False)
                if e is None:
                    e = mine.get(num)
                    if e is None:
                        raise StoreError(f"{stream}: event {num} is kept but was not supplied")
                h.update(_dumps(e).encode())
                h.update(b"\n")
            r.close()
        else:
            r = ArrayReader(store_root, manifest, stream)
            h.update(_dumps({"dtype": r.dtype.str, "width": r.width}).encode())
            for chunk in r.rows():
                h.update(np.ascontiguousarray(chunk).tobytes())
    return h.hexdigest()
