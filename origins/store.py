"""The history store (docs/HISTORY_STORE_CONTRACT.md, version 4; approved by Ben on 14 December 2026).

A history's growing record is kept as immutable segments beside its checkpoints, instead of being re-encoded into
every save. This module is the store itself and its checks (build piece 1; revised after Codex review 059). It knows
nothing of the simulation; later pieces connect `state.EventStore`, the compact, disease and polity logs, and the
gate's worker to it.

Layout of a store folder:

    LOCK                      held by the one process using the store (G6)
    CURRENT                   {"generation": name, "sha256": hash of its GENERATION.json} (G5)
    generations/<name>/       one checkpoint: the caller's files, manifest.json, GENERATION.json
    streams/<stream>/         segments: <branch>-<seq>.seg (+ .idx and .kind for events)

Streams are of two kinds (G4, section 4):
- "events": lines framed as  number TAB kind-code TAB json-without-id-and-kind NEWLINE.  The frame is the only place
  the event's number and kind are stored; the reader rebuilds the event with keys id, t, kind, then the rest, so it
  is byte-identical (compact JSON) to the event written. Each segment has an index of byte offsets (.idx, int64) and
  kind codes (.kind, uint16). Events of the stream's kept kinds (spreading outbreaks) are indexed gaps while they
  change: listed as kept, their dicts in the caller's checkpoint; when they end they are sealed late into the newest
  segment and listed in the late table.
- "array": raw rows of a fixed dtype and width after a fixed header; the row count follows from the size.

A generation's manifest names every segment it uses with its records, bytes and SHA-256. GENERATION.json binds the
generation's identity (history, branch, number, parent) to the hashes of all its files, the manifest included; the
caller writes the identity into its archive (`next_identity`) and checks it (`check_identity`); CURRENT names the
generation and the hash of its GENERATION.json. Every restore checks every named byte, the event frames against the
index, and every gap's kept or late entry (G4). Publication is durable and atomic at the rename of CURRENT (G5); a
failed flush is an error, never ignored. Nothing a complete generation names is moved or changed; clean-up removes
only what no generation names, refuses to run if any generation cannot be read and verified, and needs the lock (G6).
The content digest is defined over the logical records in order, framed by stream and count, the same however the
history was segmented (G7).
"""
import array
import copy
import hashlib
import json
import os
import re
import socket
import threading
import time
import types
import weakref
from pathlib import Path

import numpy as np

FORMAT = 1
MAGIC = b"ORIGSEG1"
HEADER = 64                       # magic, then a JSON header padded with spaces to 64 bytes
_KEYS = ("id", "t", "kind")
def _owner():
    """Who holds a lock this process takes (computed each time: a forked child is another owner)."""
    return f"{os.getpid()}@{socket.gethostname()}"


_HELD = {}                                           # store root -> weak reference to the instance claiming it


class _Acquire:
    """Makes lock acquisition one step within this process (recheck 5 of 059, 5a), without ever hanging.

    An interrupt can land where neither `with` nor `finally` runs (shown on Python 3.10 and 3.13 with a plain
    threading.Lock), leaving the lock held. So the holder's thread is recorded, and a waiter takes the lock back only
    when that is certainly safe: the recorded holder is the waiter's own thread (an earlier, interrupted acquisition;
    `_lock` never runs inside itself) or a thread that has ended, or the lock has been held with no recorded holder
    (an interrupt between taking it and recording) for longer than ORPHAN_WAIT. Otherwise the holder may be a live
    thread part-way through acquiring, and taking the lock back could give two owners; the waiter waits at most
    WAIT seconds and then refuses with StoreError rather than wait for ever."""

    ORPHAN_WAIT = 2.0
    WAIT = 10.0

    def __init__(self):
        self.lock = threading.Lock()
        self.owner = None
        self.since = None

    def __enter__(self):
        me = threading.get_ident()
        deadline = time.monotonic() + self.WAIT
        while not self.lock.acquire(timeout=0.05):
            owner = self.owner
            if owner == me or (owner is not None and owner not in {t.ident for t in threading.enumerate()}):
                self._take_back()
            elif owner is None:
                if self.since is None:
                    self.since = time.monotonic()
                elif time.monotonic() - self.since > self.ORPHAN_WAIT:
                    self._take_back()
            elif time.monotonic() > deadline:
                raise StoreError(f"another thread (id {owner}) is acquiring a store lock in this process, or was "
                                 f"interrupted while doing so; not acquired after {self.WAIT:.0f} s")
        self.owner, self.since = me, None
        return self

    def _take_back(self):
        self.owner, self.since = None, None
        try:
            self.lock.release()
        except RuntimeError:
            pass                                       # released meanwhile

    def __exit__(self, *exc):
        self.owner = None
        self.lock.release()


_ACQUIRE = _Acquire()


def _after_fork_in_child():
    global _ACQUIRE
    _ACQUIRE = _Acquire()                            # another thread may have held it at the fork


if hasattr(os, "register_at_fork"):
    os.register_at_fork(after_in_child=_after_fork_in_child)
_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*")       # generation and branch names (Codex recheck 059, 1)


class StoreError(Exception):
    """A store that cannot be used as asked: names the file or rule at fault."""


class _Crash(Exception):
    """A stop injected at a named publication step (crash tests only)."""


def _dumps(x):
    return json.dumps(x, separators=(",", ":"))


def _fsync_dir(p):
    """Flush a folder's entries. On POSIX any failure is an error (G5). Windows cannot open a folder for flushing;
    there the renames that matter are made with write-through instead (`_replace`)."""
    if os.name == "nt":
        return
    fd = os.open(str(p), os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _replace(src, dst):
    """An atomic rename. On Windows, MoveFileExW with MOVEFILE_WRITE_THROUGH (os.replace passes no such flag);
    whether that makes a folder rename durable on power loss is not verified (Codex review 059, finding 4)."""
    if os.name == "nt":                                # pragma: no cover - not run on Linux; untested on Windows
        import ctypes
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        if not k32.MoveFileExW(str(src), str(dst), 0x1 | 0x8):   # REPLACE_EXISTING | WRITE_THROUGH
            raise OSError(ctypes.get_last_error(), f"rename {src} -> {dst} failed")
        return
    os.replace(src, dst)


def _fsync_file(p):
    with open(p, "rb+") as f:
        os.fsync(f.fileno())


def _sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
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
        self.broken = False
        self._write(MAGIC + head.ljust(HEADER - len(MAGIC), b" "))
        self.rows = 0

    def _write(self, b):
        if self.broken:
            raise StoreError(f"{self.path}: an earlier write failed; this segment cannot be continued")
        try:
            self._f.write(b)
        except BaseException:
            self.broken = True                     # part of the record may be on disk (Codex recheck 059, 4)
            raise
        self._h.update(b)

    def append(self, rows):
        a = np.ascontiguousarray(rows, dtype=self.dtype).reshape(-1, self.width)
        self._write(a.tobytes())
        self.rows += a.shape[0]

    def seal(self):
        if self.broken:
            raise StoreError(f"{self.path}: an earlier write failed; the segment cannot be sealed")
        self._f.flush()
        os.fsync(self._f.fileno())
        self._f.close()
        return {"file": self.path.name, "rows": self.rows, "bytes": self.path.stat().st_size,
                "sha256": self._h.hexdigest()}


class _EventWriter:
    def __init__(self, path, first, kinds, keep):
        self.path = Path(path)
        self.first = int(first)
        self.kinds = kinds                             # the store's kind table, shared, appended to
        self.keep = set(keep)                          # kinds that may be kept in memory and sealed late
        self._f = open(self.path, "xb")
        self._h = hashlib.sha256()
        self.broken = False
        self.gap_lookup = None                         # set by the store: number -> (code, offset) in sealed segments
        self.late_done = set()                         # numbers already sealed late (sealed segments and this one)
        self._pos = 0
        self.offs = array.array("q")                   # compact: 8 + 2 bytes an event (Codex review 059, finding 7)
        self.codes = array.array("H")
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
        if self.broken:
            raise StoreError(f"{self.path}: an earlier write failed; this segment cannot be continued")
        try:
            self._f.write(b)
        except BaseException:
            self.broken = True                     # part of the line may be on disk (Codex recheck 059, 4)
            raise
        self._h.update(b)
        self._pos += len(b)
        return off, code

    @property
    def rows(self):
        return len(self.offs)

    def append(self, number, e):
        """The next event in number order (G3)."""
        expect = self.first + len(self.offs)
        if number != expect:
            raise StoreError(f"event {number} sealed out of order (expected {expect})")
        off, code = self._line(number, e)
        self.offs.append(off)
        self.codes.append(code)

    def hole(self, number, kind):
        """A number whose event is kept in memory (a spreading outbreak): indexed, not yet written."""
        if kind not in self.keep:
            raise StoreError(f"event {number}: kind {kind!r} is not a kept kind")
        expect = self.first + len(self.offs)
        if number != expect:
            raise StoreError(f"event {number} out of order (expected {expect})")
        self.offs.append(-1)
        self.codes.append(self._code(kind))

    def append_late(self, number, e):
        """A kept event, sealed now with its final contents (publication checks that it was a gap)."""
        if e.get("kind") not in self.keep:
            raise StoreError(f"event {number}: kind {e.get('kind')!r} is not a kept kind")
        number = int(number)
        if number in self.late_done:
            raise StoreError(f"event {number} has already been sealed late")
        j = number - self.first
        if 0 <= j < len(self.offs):
            code, off = self.codes[j], self.offs[j]
        elif 0 <= number < self.first and self.gap_lookup is not None:
            code, off = self.gap_lookup(number)
        else:
            raise StoreError(f"event {number} is not indexed")
        if off != -1:
            raise StoreError(f"event {number} has an ordinary index entry; only a gap can be sealed late")
        if self.kinds[code] != e["kind"]:
            raise StoreError(f"event {number}: the gap is of kind {self.kinds[code]!r}, the event {e['kind']!r}")
        off, _ = self._line(number, e)
        self.late.append((number, off))
        self.late_done.add(number)

    def seal(self):
        if self.broken:
            raise StoreError(f"{self.path}: an earlier write failed; the segment cannot be sealed")
        self._f.flush()
        os.fsync(self._f.fileno())
        self._f.close()
        idx = self.path.with_suffix(".idx")
        kin = self.path.with_suffix(".kind")
        np.frombuffer(self.offs, dtype=np.int64).astype("<i8").tofile(idx)
        np.frombuffer(self.codes, dtype=np.uint16).astype("<u2").tofile(kin)
        _fsync_file(idx)
        _fsync_file(kin)
        return {"file": self.path.name, "first": self.first, "rows": len(self.offs),
                "bytes": self.path.stat().st_size, "sha256": self._h.hexdigest(),
                "index": {"file": idx.name, "bytes": idx.stat().st_size, "sha256": _sha_file(idx)},
                "kinds_file": {"file": kin.name, "bytes": kin.stat().st_size, "sha256": _sha_file(kin)},
                "late": [[n, o] for n, o in self.late]}


class _Index:
    """The index and kind files of an event stream's listed segments, memory-mapped; `entry(n)` gives an event's
    (kind code, offset), offset -1 for a gap. Segment starts are one NumPy array (Codex recheck 059, 7)."""

    def __init__(self, sdir, segs):
        self.segs = segs
        self.offs = [np.memmap(sdir / s["index"]["file"], dtype="<i8", mode="r") if s["rows"] else
                     np.zeros(0, "<i8") for s in segs]
        self.codes = [np.memmap(sdir / s["kinds_file"]["file"], dtype="<u2", mode="r") if s["rows"] else
                      np.zeros(0, "<u2") for s in segs]
        self.starts = np.array([s["first"] for s in segs], dtype=np.int64)
        self.n = sum(s["rows"] for s in segs)

    def entry(self, n):
        if not 0 <= n < self.n:
            raise StoreError(f"event {n} is beyond the index")
        k = int(np.searchsorted(self.starts, n, side="right") - 1)
        j = n - int(self.starts[k])
        return int(self.codes[k][j]), int(self.offs[k][j])


def _check_named(index, kinds, keep, kept, late, stream):
    """Every kept or late number is a gap of a kept kind (finding 2)."""
    for n in sorted(set(kept) | set(late)):
        code, off = index.entry(n)
        what = "kept" if n in kept else "late"
        if off != -1:
            raise StoreError(f"{stream}: event {n} is listed as {what} but has an ordinary index entry")
        if kinds[code] not in keep:
            raise StoreError(f"{stream}: event {n} is listed as {what} but its kind {kinds[code]!r} is not a "
                             "kept kind")


# ---------------------------------------------------------------- the store

class Store:
    """One history's store, used by one process at a time (G6).

        s = Store.create(root, streams={"events": {"kind": "events", "keep": ["outbreak"]},
                                        "dz": {"kind": "array", "dtype": "<f4", "width": 5}})
        w = s.writer("dz"); w.append(rows) ...
        gen = s.publish({"world.zip": path, ...})
        s.close()
        s = Store.open(root)                       # checks every byte, frame and gap (G4); s.manifest
    """

    def __init__(self, root):
        self.root = Path(root)
        self.streams_dir = self.root / "streams"
        self.gens_dir = self.root / "generations"
        self._locked = False
        self._writers = {}
        self.manifest = None
        self.kinds = []
        self.kept = {}
        self._failed = False
        self._pid = None
        self._gaps = {}                                # stream -> event numbers that are gaps not yet sealed late

    # ---- lock (G6)
    def _lock(self):
        """Take the store's lock (G6). The lock file is published whole by a hard link, so it always names its owner
        as process@host. An interrupt can arrive between any two steps, so no handler can stop a lock outliving a
        failed acquisition; instead this process keeps a weak reference to the instance that claims each store, and
        a lock naming this process with no live instance behind it is left over from such an interrupt and is
        reclaimed (recheck 4 of 059). Acquisition is serialised within the process, so no other thread can see a
        lock half taken (recheck 5, 5a). A lock naming any other process is refused: if that process has ended, the
        lock is removed by hand, as the contract says. An instance only acts for the process that took its lock, so
        a forked child can neither write through it nor release it (recheck 5, 5b)."""
        p = self.root / "LOCK"
        key = str(self.root.resolve())
        me = _owner()
        with _ACQUIRE:
            held = _HELD.get(key)
            held = held() if held is not None else None
            if held is not None and held is not self and held._locked:
                # no other thread can be part-way through acquiring: _ACQUIRE is held
                raise StoreError(f"{p} is held by another live instance in this process")
            _HELD[key] = weakref.ref(self)
            tmp = self.root / f".LOCK-{me}-{os.urandom(4).hex()}"
            try:
                tmp.write_text(me)
                for _ in range(3):
                    try:
                        os.link(tmp, p)
                        break
                    except FileNotFoundError:
                        raise StoreError(f"{p}: this attempt's owner file was removed (clean-up by the store's "
                                         "holder); the store is in use") from None
                    except FileExistsError:
                        try:
                            owner = p.read_text().strip()
                        except FileNotFoundError:
                            continue                   # released meanwhile: try again
                        if owner != me:
                            raise StoreError(f"{p} exists (held by {owner or '?'}); "
                                             "if that process has ended, remove the lock by hand")
                        p.unlink()                     # this process's leftover: no live instance holds it
                else:                                  # never linked: not acquired (recheck 5, 5c)
                    raise StoreError(f"{p}: the lock kept changing hands; not acquired")
                self._locked = True
                self._pid = os.getpid()
            except BaseException:
                if _HELD.get(key) is not None and _HELD[key]() is self:
                    del _HELD[key]
                raise
            finally:
                try:
                    tmp.unlink()
                except FileNotFoundError:
                    pass

    def _need_lock(self, what):
        if self._locked and self._pid != os.getpid():
            raise StoreError(f"{what}: this instance's lock belongs to process {self._pid}, not this one")
        if not self._locked:
            raise StoreError(f"{what} needs the store's lock (this instance does not hold it)")

    def close(self):
        if self._locked and self._pid != os.getpid():
            self._locked = False                       # a forked child's copy: the lock is the parent's to release
            self._writers = {}
            return
        if self._writers:
            raise StoreError(f"closing with open segments: {sorted(self._writers)}; publish or abandon first")
        if self._locked:
            (self.root / "LOCK").unlink()
            self._locked = False
            key = str(self.root.resolve())
            if _HELD.get(key) is not None and _HELD[key]() is self:
                del _HELD[key]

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
        _fsync_dir(s.root.parent)
        s._lock()
        try:
            s.streams_dir.mkdir()
            s.gens_dir.mkdir()
            for name, spec in streams.items():
                if spec["kind"] not in ("events", "array"):
                    raise StoreError(f"stream {name}: unknown kind {spec['kind']!r}")
                (s.streams_dir / name).mkdir()
                _fsync_dir(s.streams_dir / name)
            _fsync_dir(s.streams_dir)
            _fsync_dir(s.root)
            s.history = os.urandom(8).hex()           # not a simulation draw: the store's own identity
            s.branch, s.number, s.parent = "b0", 0, None
            s.spec = copy.deepcopy(streams)
            s.segments = {k: [] for k in streams}
            s.late, s.fold = {}, {}
        except BaseException:                          # interrupts too, anywhere after the lock (recheck 3 of 059)
            s.close()
            raise
        return s

    @classmethod
    def open(cls, root, generation=None, branch=None):
        """Open a store at CURRENT (or a named generation) and check it fully (G4). Continuing from a generation
        that is not the newest of its branch, or naming `branch`, starts a new branch (G6). Any failure releases the
        lock (Codex review 059, finding 5)."""
        s = cls(root)
        if not s.root.is_dir():
            raise StoreError(f"no store at {root}")
        s._lock()
        try:
            m, s._gaps = s._restore(generation)
            gens = s._generations()
            s.history, s.spec = m["history"], copy.deepcopy(m["streams_spec"])
            s.segments = copy.deepcopy(m["segments"])
            s.late = copy.deepcopy(m["late"])
            s.fold = dict(m.get("fold", {}))
            s.kept = copy.deepcopy(m.get("kept", {}))
            s.kinds = list(m["kinds"])
            s.parent = [m["branch"], m["number"]]
            same = [g["number"] for g in gens if g["branch"] == m["branch"]] or [m["number"]]
            used = {g["branch"] for g in gens}
            if branch is not None:
                if branch in used:
                    raise StoreError(f"branch {branch} already exists")
                if not _NAME.fullmatch(branch):
                    raise StoreError(f"branch name {branch!r}: letters, digits, '-' and '_' only")
                s.branch = branch
            elif max(same) != m["number"]:
                s.branch = next(f"b{i}" for i in range(1, 10 ** 6) if f"b{i}" not in used)
            else:
                s.branch = m["branch"]
            s.number = max([g["number"] for g in gens if g["branch"] == s.branch], default=m["number"])
            s.manifest = m
        except BaseException:                          # interrupts too (recheck 2 of 059, finding 5)
            s.abandon()
            s.close()
            raise
        return s

    # ---- writing
    def _seq(self, stream):
        used = {p.name.split(".")[0] for p in (self.streams_dir / stream).iterdir()}
        i = 0
        while f"{self.branch}-{i:06d}" in used:
            i += 1
        return f"{self.branch}-{i:06d}"

    def writer(self, stream):
        self._need_lock("writing")
        if stream in self._writers:
            return self._writers[stream]
        spec = self.spec[stream]
        path = self.streams_dir / stream / f"{self._seq(stream)}.seg"
        if spec["kind"] == "array":
            w = _ArrayWriter(path, spec["dtype"], spec["width"])
        else:
            w = _EventWriter(path, self.count(stream), self.kinds, spec.get("keep", ()))
            w.gap_lookup = _Index(self.streams_dir / stream, self.segments[stream]).entry
            w.late_done = {n for n, _, _ in self.late.get(stream, [])}
        self._writers[stream] = w
        return w

    def count(self, stream):
        """Records in a stream: sealed, plus those in its open segment."""
        n = sum(seg["rows"] for seg in self.segments[stream])
        w = self._writers.get(stream)
        return n + (w.rows if w else 0)

    def next_identity(self):
        """The identity the next published generation will have, for the caller to write into its archive before
        publishing (G4: the archive records it; a restore checks it with `check_identity`)."""
        return copy.deepcopy({"history": self.history, "branch": self.branch, "number": self.number + 1,
                              "parent": self.parent})

    @staticmethod
    def check_identity(manifest, recorded):
        """The identity an archive recorded must be its generation's (G4)."""
        want = {k: manifest[k] for k in ("history", "branch", "number", "parent")}
        if recorded != want:
            raise StoreError(f"the archive records identity {recorded}, its generation is {want}")

    def set_kept(self, stream, numbers):
        """Event numbers whose dicts are held in the generation's mutable part (spreading outbreaks, G2)."""
        self._need_lock("changing the kept list")
        nums = [int(n) for n in numbers]
        if len(set(nums)) != len(nums):
            raise StoreError(f"{stream}: the kept list repeats a number")
        self.kept[stream] = sorted(nums)

    def set_fold(self, stream, offset):
        """A reader's start offset over unchanged files (the polity log's fold, G2, G3)."""
        self._need_lock("changing a fold")
        if not 0 <= offset <= self.count(stream):
            raise StoreError(f"fold offset {offset} outside {stream}'s {self.count(stream)} rows")
        self.fold[stream] = int(offset)

    def _open_gaps(self):
        """Gaps not yet sealed late, including those in the open segments; stored for a successful publication."""
        out = {k: set(v) for k, v in self._gaps.items()}
        for stream, w in self._writers.items():
            if isinstance(w, _EventWriter):
                g = out.setdefault(stream, set())
                g.update(w.first + j for j, o in enumerate(w.offs) if o == -1)
                g.difference_update(n for n, _ in w.late)
        self._pending_gaps = out
        return out

    def publish(self, files, identity_extra=None, name=None, fail_at=None):
        """Seal the open segments and publish one generation holding `files` ({name: path}), durably and atomically
        (G5). Returns the generation's name. `fail_at` stops at a named step (crash tests only).

        If this raises, the caller must not treat the generation as durable nor discard its previous copy. A failure
        before CURRENT's rename leaves CURRENT at the previous generation; a failure in the final flush of the root
        folder leaves the new, complete generation visible but its durability unknown. Either way the instance
        refuses further publication until it is closed and reopened."""
        self._need_lock("publishing")

        def step(s):
            if fail_at == s:
                raise _Crash(s)
        if self._failed:
            raise StoreError("an earlier publication failed; close and reopen the store")
        # Checks that need nothing sealed run first, so a refusal leaves the open segments usable (recheck 2 of 059).
        if name is not None and not _NAME.fullmatch(name):
            raise StoreError(f"generation name {name!r}: letters, digits, '-' and '_' only, starting with a letter "
                             "or digit")
        name = name if name is not None else f"{self.branch}-{self.number + 1:06d}"
        if (self.gens_dir / name).exists():            # default names too, before sealing (recheck 3 of 059)
            raise StoreError(f"generation {name} exists; publish under another name")
        gaps = self._open_gaps()
        for stream, spec in self.spec.items():
            if spec["kind"] == "events" and gaps.get(stream, set()) != set(self.kept.get(stream, [])):
                g, k = gaps.get(stream, set()), set(self.kept.get(stream, []))
                raise StoreError(f"{stream}: every open gap must be kept, and only gaps may be kept; gaps not kept "
                                 f"{sorted(g - k)[:10]}, kept numbers that are not open gaps {sorted(k - g)[:10]}")
        segments = copy.deepcopy(self.segments)        # the previous manifest is never changed (finding 6)
        late = copy.deepcopy(self.late)
        dirs = set()
        try:
            for stream, w in sorted(self._writers.items()):
                info = w.seal()
                dirs.add(w.path.parent)
                new_late = info.pop("late", [])
                segments[stream].append(info)
                if new_late:
                    late.setdefault(stream, []).extend([n, info["file"], o] for n, o in new_late)
            for d in sorted(dirs):
                _fsync_dir(d)
        except BaseException:
            # The open segments cannot be trusted or continued: drop them (clean-up removes them) and refuse any
            # further publication from this instance; the store on disk is still at its last generation.
            self.abandon()
            self._failed = True
            raise
        self._writers = {}
        self.segments, self.late = segments, late
        try:
            return self._publish_generation(files, identity_extra, name, step, segments, late)
        except BaseException:
            self._failed = True
            raise

    def _publish_generation(self, files, identity_extra, name, step, segments, late):
        step("sealed")
        number = self.number + 1
        gname = name
        final = self.gens_dir / gname
        if final.exists():
            raise StoreError(f"generation {gname} exists")
        identity = self.next_identity()
        manifest = {"format": FORMAT, **identity, "streams_spec": copy.deepcopy(self.spec),
                    "segments": copy.deepcopy(segments), "late": copy.deepcopy(late), "fold": dict(self.fold),
                    "kept": copy.deepcopy(self.kept), "kinds": list(self.kinds),
                    "extra": copy.deepcopy(identity_extra or {})}
        self._check_structure(manifest)               # what is published must itself pass the structural rules
        for stream, spec in self.spec.items():
            if spec["kind"] == "events":
                _check_named(_Index(self.streams_dir / stream, segments[stream]), self.kinds,
                             set(spec.get("keep", ())), self.kept.get(stream, []),
                             [n for n, _, _ in late.get(stream, [])], stream)
        tmp = self.gens_dir / f".tmp-{gname}-{os.urandom(4).hex()}"      # never reused after a crash
        tmp.mkdir()
        hashes = {}
        for fname, src in sorted(files.items()):
            if fname in ("manifest.json", "GENERATION.json"):
                raise StoreError(f"{fname} is the store's own name")
            dst = tmp / fname
            with open(src, "rb") as a, open(dst, "wb") as b:
                for chunk in iter(lambda: a.read(1 << 22), b""):
                    b.write(chunk)
                b.flush()
                os.fsync(b.fileno())
            hashes[fname] = _sha_file(dst)
        step("files")
        (tmp / "manifest.json").write_text(_dumps(manifest))
        hashes["manifest.json"] = _sha_file(tmp / "manifest.json")
        (tmp / "GENERATION.json").write_text(_dumps({**identity, "files": hashes}))
        _fsync_file(tmp / "manifest.json")
        _fsync_file(tmp / "GENERATION.json")
        _fsync_dir(tmp)
        step("generation")
        _replace(tmp, final)
        _fsync_dir(self.gens_dir)
        step("renamed")
        cur = {"generation": gname, "sha256": _sha_file(final / "GENERATION.json")}
        ctmp = self.root / "CURRENT.tmp"
        ctmp.write_text(_dumps(cur))
        _fsync_file(ctmp)
        _replace(ctmp, self.root / "CURRENT")
        _fsync_dir(self.root)
        step("current")
        self.number = number
        self.parent = [self.branch, number]
        self._gaps = self._pending_gaps
        manifest["generation"] = gname
        self.manifest = manifest
        return gname

    # ---- reading and checking (G4)
    def _generations(self, strict=False):
        """Complete generations, with their verified manifests. strict: any unreadable or unverifiable generation
        folder is an error (clean-up's rule, finding 1); otherwise such folders are skipped."""
        out = []
        for d in sorted(self.gens_dir.iterdir()):
            if d.name.startswith(".tmp-"):
                continue
            try:
                g = json.loads((d / "GENERATION.json").read_text())
                if _sha_file(d / "manifest.json") != g["files"]["manifest.json"]:
                    raise ValueError("manifest does not match GENERATION.json")
                m = json.loads((d / "manifest.json").read_text())
                for k in ("history", "branch", "number", "parent"):
                    if m.get(k) != g.get(k):
                        raise ValueError(f"manifest and GENERATION.json disagree on {k}")
            except (OSError, ValueError, KeyError, TypeError) as e:
                if strict:
                    raise StoreError(f"generation {d.name} cannot be read and verified ({e}); clean-up refused")
                continue
            out.append({**g, "name": d.name, "manifest": m})
        return out

    def restore(self, generation=None):
        """The checked manifest of CURRENT (or `generation`). Inspecting a generation changes nothing in this
        instance (recheck 3 of 059, finding 2)."""
        return self._restore(generation)[0]

    def _restore(self, generation=None):
        """The manifest of CURRENT (or `generation`), after checking that the generation's parts agree, every byte
        of every named file, the event frames against the index, and every gap. Raises StoreError naming what
        failed."""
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
        if "manifest.json" not in g.get("files", {}):
            raise StoreError(f"{gfile} does not bind manifest.json")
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
        self._check_structure(m)
        gaps = self._check_files(m)
        m["generation"] = generation
        return m, gaps

    @staticmethod
    def _check_structure(m):
        """Rules on the manifest alone: gaps, kept and late entries, fold offsets (finding 2)."""
        for stream, spec in m["streams_spec"].items():
            segs = m["segments"].get(stream, [])
            total = sum(s["rows"] for s in segs)
            fold = m.get("fold", {}).get(stream)
            if fold is not None and not 0 <= fold <= total:
                raise StoreError(f"{stream}: fold offset {fold} outside its {total} rows")
            if spec["kind"] != "events":
                continue
            files = {s["file"] for s in segs}
            kept = m.get("kept", {}).get(stream, [])
            if len(set(kept)) != len(kept):
                raise StoreError(f"{stream}: the kept list repeats a number")
            late = m.get("late", {}).get(stream, [])
            nums = [n for n, _, _ in late]
            if len(set(nums)) != len(nums):
                raise StoreError(f"{stream}: an event is sealed late twice")
            for n, f, o in late:
                if f not in files:
                    raise StoreError(f"{stream}: late event {n} names {f}, which is not one of its segments")
                if n in kept:
                    raise StoreError(f"{stream}: event {n} is both sealed late and kept")
                if not 0 <= n < total:
                    raise StoreError(f"{stream}: late event {n} is beyond the index")
            for n in kept:
                if not 0 <= n < total:
                    raise StoreError(f"{stream}: kept event {n} is beyond the index")

    def _check_files(self, m):
        """Checks every listed file; returns each event stream's open gaps (its kept numbers, once verified)."""
        gaps = {}
        for stream, segs in m["segments"].items():
            spec = m["streams_spec"][stream]
            sdir = self.streams_dir / stream
            if spec["kind"] == "array":
                rowb = np.dtype(spec["dtype"]).itemsize * spec["width"]
                for seg in segs:
                    p = sdir / seg["file"]
                    self._bytes(p, seg)
                    with open(p, "rb") as fh:
                        head = fh.read(HEADER)
                    if not head.startswith(MAGIC):
                        raise StoreError(f"{p}: not a segment")
                    h = json.loads(head[len(MAGIC):].decode())
                    if (np.dtype(h["dtype"]) != np.dtype(spec["dtype"]) or h["width"] != spec["width"]
                            or (seg["bytes"] - HEADER) != seg["rows"] * rowb):
                        raise StoreError(f"{p}: header or size disagrees with the manifest")
            else:
                gaps[stream] = self._check_events(m, stream, sdir, segs)
        return gaps

    @staticmethod
    def _bytes(p, seg):
        if not p.is_file():
            raise StoreError(f"{p} is missing")
        if p.stat().st_size != seg["bytes"]:
            raise StoreError(f"{p} has {p.stat().st_size} bytes, the manifest {seg['bytes']}")
        if _sha_file(p) != seg["sha256"]:
            raise StoreError(f"{p} does not match its hash")

    def _check_events(self, m, stream, sdir, segs):
        """Each event segment read once: its hash, and every line's frame against the index, in one pass (finding
        7). Every gap must resolve to exactly one kept or late entry of a kept kind (finding 2)."""
        keep = set(m["streams_spec"][stream].get("keep", ()))
        kinds = m["kinds"]
        kept = set(m.get("kept", {}).get(stream, []))
        late = {n: (f, o) for n, f, o in m.get("late", {}).get(stream, [])}
        late_by_file = {}
        for n, (f, o) in late.items():
            if o in late_by_file.setdefault(f, {}):
                raise StoreError(f"{stream}: late events {late_by_file[f][o]} and {n} name the same line ({f}, {o})")
            late_by_file[f][o] = n
        expect = 0
        for seg in segs:
            p = sdir / seg["file"]
            for key in ("index", "kinds_file"):
                self._bytes(sdir / seg[key]["file"], seg[key])
            if seg["first"] != expect:
                raise StoreError(f"{p}: index does not cover events {expect}.. in order")
            expect += seg["rows"]
        index = _Index(sdir, segs)
        for seg, offs, codes in zip(segs, index.offs, index.codes):
            if len(offs) != seg["rows"] or len(codes) != seg["rows"]:
                raise StoreError(f"{sdir / seg['file']}: index has {len(offs)} offsets and {len(codes)} kinds for "
                                 f"{seg['rows']} rows")
            for j in range(0, len(codes), 1 << 16):
                if int(codes[j:j + (1 << 16)].max()) >= len(kinds):
                    raise StoreError(f"{sdir / seg['file']}: kind code beyond the kind table")
        maps = list(zip(segs, index.offs, index.codes))
        entry = index.entry
        _check_named(index, kinds, keep, kept, late, stream)
        for seg, offs, codes in maps:
            p = sdir / seg["file"]
            if not p.is_file():
                raise StoreError(f"{p} is missing")
            if p.stat().st_size != seg["bytes"]:
                raise StoreError(f"{p} has {p.stat().st_size} bytes, the manifest {seg['bytes']}")
            for j in range(0, len(offs), 1 << 16):           # every gap resolves exactly once; bounded chunks
                for i in np.flatnonzero(offs[j:j + (1 << 16)] == -1).tolist():
                    n = seg["first"] + j + i
                    if (n in kept) == (n in late):
                        raise StoreError(f"{p}: event {n} is a gap that is "
                                         f"{'both kept and late' if n in kept else 'neither kept nor sealed late'}")
            lpos = dict(late_by_file.get(seg["file"], {}))
            want = self._expected(offs, codes, seg["first"])
            h = hashlib.sha256()
            pos = 0
            with open(p, "rb") as fh:
                for line in fh:
                    h.update(line)
                    t1 = line.find(b"\t")
                    t2 = line.find(b"\t", t1 + 1)
                    if t1 < 1 or t2 < 0 or not line.endswith(b"\n"):
                        raise StoreError(f"{p}: malformed line at byte {pos}")
                    num, code = int(line[:t1]), int(line[t1 + 1:t2])
                    if pos in lpos:
                        n = lpos.pop(pos)
                        if num != n or code != entry(n)[0]:
                            raise StoreError(f"{p}: the late line at byte {pos} is not event {n}'s record")
                    elif next(want, None) != (pos, num, code):
                        raise StoreError(f"{p}: the line at byte {pos} (event {num}, kind {code}) is not the "
                                         "record its index names")
                    pos += len(line)
            left = sum(1 for _ in want)
            if left or lpos:
                raise StoreError(f"{p}: {left + len(lpos)} index or late entries name no line")
            if h.hexdigest() != seg["sha256"]:
                raise StoreError(f"{p} does not match its hash")
        return set(kept)                               # every gap is kept or sealed late, so the open gaps are these

    @staticmethod
    def _expected(offs, codes, first, chunk=1 << 16):
        """(offset, number, kind code) of each indexed line in order, gaps skipped, read in bounded chunks."""
        for j in range(0, len(offs), chunk):
            for k, (o, c) in enumerate(zip(offs[j:j + chunk].tolist(), codes[j:j + chunk].tolist())):
                if o != -1:
                    yield o, first + j + k, c

    # ---- clean-up (G6)
    def cleanup(self):
        """Remove every segment and temporary generation that no complete generation names. Needs the lock and no
        open segments, and refuses to remove anything if any generation folder cannot be read and verified
        (finding 1)."""
        self._need_lock("clean-up")
        if self._writers:
            raise StoreError("clean-up refused while segments are open")
        keep = set()
        for g in self._generations(strict=True):
            for stream, segs in g["manifest"]["segments"].items():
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
            _fsync_dir(sd)
        for d in self.gens_dir.iterdir():
            if d.name.startswith(".tmp-"):
                for p in d.iterdir():
                    p.unlink()
                d.rmdir()
                removed.append(f"generations/{d.name}")
        _fsync_dir(self.gens_dir)
        for p in self.root.glob(".LOCK-*"):              # private lock files left by interrupted acquisitions
            try:
                p.unlink()
                removed.append(p.name)
            except FileNotFoundError:
                pass
        return sorted(removed)


# ---------------------------------------------------------------- readers

class EventReader:
    """The sealed events of one generation, by number (G3, G8). Reading parses one line; the event is rebuilt with
    keys id, t, kind, then the rest (byte-identical as compact JSON to the event written). A stored JSON holding id or
    kind is a format error (G4). Kept events return None: their dicts live in the checkpoint. Indexes are mapped, not
    loaded (finding 7)."""

    def __init__(self, store_root, manifest, stream="events"):
        self.sdir = Path(store_root) / "streams" / stream
        self.kinds = list(manifest["kinds"])
        self.segs = copy.deepcopy(manifest["segments"][stream])
        self.late = {n: (f, o) for n, f, o in manifest.get("late", {}).get(stream, [])}
        self._offs = [np.memmap(self.sdir / s["index"]["file"], dtype="<i8", mode="r") if s["rows"] else
                      np.zeros(0, "<i8") for s in self.segs]
        self._codes = [np.memmap(self.sdir / s["kinds_file"]["file"], dtype="<u2", mode="r") if s["rows"] else
                       np.zeros(0, "<u2") for s in self.segs]
        self._starts = [s["first"] for s in self.segs]
        self._fh = {}
        self.n = sum(s["rows"] for s in self.segs)

    def __len__(self):
        return self.n

    def _seg(self, num):
        if not 0 <= num < self.n:
            raise IndexError(num)
        k = int(np.searchsorted(self._starts, num, side="right") - 1)
        return k, num - self._starts[k]

    def kind(self, num):
        k, j = self._seg(num)
        return self.kinds[int(self._codes[k][j])]

    def _line(self, f, o):
        fh = self._fh.get(f)
        if fh is None:
            fh = self._fh[f] = open(self.sdir / f, "rb")
        fh.seek(o)
        return fh.readline()

    def get(self, num, frozen=True):
        if num in self.late:
            f, o = self.late[num]
        else:
            k, j = self._seg(num)
            o = int(self._offs[k][j])
            if o < 0:
                return None
            f = self.segs[k]["file"]
        line = self._line(f, o)
        t1 = line.index(b"\t")
        t2 = line.index(b"\t", t1 + 1)
        n, code = int(line[:t1]), int(line[t1 + 1:t2])
        if n != num:
            raise StoreError(f"{f}: the line for event {num} carries {n}")
        body = json.loads(line[t2 + 1:])
        if "id" in body or "kind" in body:
            raise StoreError(f"{f}: event {num} repeats its id or kind in its JSON")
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
        if not 0 <= i < len(self):
            raise IndexError(i)
        k = int(np.searchsorted(self.starts, i, side="right") - 1)
        return self.parts[k][i - self.starts[k]]

    def rows(self):
        for p in self.parts:
            for j in range(0, len(p), 65536):
                yield p[j:j + 65536]


def content_digest(store_root, manifest, kept=None, summaries=None):
    """The whole-history digest over logical content in a fixed order (G7). Every stream in name order, each framed
    by its name, kind, record count, fold offset and (for arrays) dtype and width, so bytes cannot move between
    streams unseen (finding 3). Events in number order as rebuilt (kept events taken from `kept`
    {stream: {number: event}}), each length-prefixed; arrays as their rows. `summaries` (for example the polity log's
    fold summaries) are hashed as canonical JSON. Independent of how the history was segmented or saved."""
    h = hashlib.sha256()
    kept = kept or {}
    for stream in sorted(manifest["streams_spec"]):
        spec = manifest["streams_spec"][stream]
        n = sum(s["rows"] for s in manifest["segments"][stream])
        frame = {"stream": stream, "kind": spec["kind"], "records": n,
                 "fold": manifest.get("fold", {}).get(stream, 0)}
        if spec["kind"] == "array":
            frame.update(dtype=np.dtype(spec["dtype"]).str, width=spec["width"])
        fb = _dumps(frame).encode()
        h.update(len(fb).to_bytes(8, "little") + fb)
        if spec["kind"] == "events":
            r = EventReader(store_root, manifest, stream)
            mine = kept.get(stream, {})
            for num in range(len(r)):
                e = r.get(num, frozen=False)
                if e is None:
                    e = mine.get(num)
                    if e is None:
                        raise StoreError(f"{stream}: event {num} is kept but was not supplied")
                b = _dumps(e).encode()
                h.update(len(b).to_bytes(8, "little") + b)
            r.close()
        else:
            r = ArrayReader(store_root, manifest, stream)
            for chunk in r.rows():
                h.update(np.ascontiguousarray(chunk).tobytes())
    sb = json.dumps(summaries, separators=(",", ":"), sort_keys=True).encode()     # canonical (recheck 059, 3)
    h.update(len(sb).to_bytes(8, "little") + sb)
    return h.hexdigest()
