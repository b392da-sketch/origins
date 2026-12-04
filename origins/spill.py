"""Large growing arrays kept in files mapped into memory (Ben, 29 November 2026, after G4a pilot 5).

A planet-4 history keeps every person, every compact-log row and every disease record. By year 9,000 these held
several gigabytes, nearly all of it old rows that are rarely read again. An array made here lives in a file in a
temporary folder and is mapped into memory: NumPy reads and writes it exactly as an ordinary array, with the same
bits, but the operating system keeps only the pages in use in memory and writes the rest back to the file.

Each file is removed from its folder as soon as it is mapped (Codex review 045, finding 4): the mapping and an open
handle keep it alive, and the system frees its disk when the last array over it is gone, or when the process ends
in any way. Its disk is reserved when it is made or grown (finding 5), so a full disk is an error at that point,
not a crash on a later write into the mapping.

Small arrays (under SPILL_MIN bytes) stay ordinary arrays. ORIGINS_SPILL=0 turns this off; ORIGINS_SPILL_DIR names
the folder (the system's temporary folder otherwise).
"""
from __future__ import annotations

import atexit
import mmap
import os
import shutil
import tempfile
import weakref

import numpy as np

SPILL_MIN = int(os.environ.get("ORIGINS_SPILL_MIN", 32 * 2 ** 20))   # (tests set it small)
_DIR = None
_COUNT = [0]
_LIVE = [0, 0]                       # mapped files open now, and their bytes (for gate lines)


def on() -> bool:
    return os.environ.get("ORIGINS_SPILL", "1") != "0"


def _dir() -> str:
    global _DIR
    if _DIR is None or not os.path.isdir(_DIR):
        _DIR = tempfile.mkdtemp(prefix="origins-spill-", dir=os.environ.get("ORIGINS_SPILL_DIR") or None)
        atexit.register(shutil.rmtree, _DIR, True)
    return _DIR


def folder() -> str:
    """Where mapped files go (made if need be)."""
    return _dir()


class _Map(mmap.mmap):
    """A mapping that holds its own handle on its (already removed) file, so the file can be grown."""


def _close(fd, nbytes):
    try:
        os.close(fd)
    except OSError:
        pass
    _LIVE[0] -= 1
    _LIVE[1] -= nbytes


def _reserve(fd, start, length):
    """Disk for these bytes now, so a later write cannot fail inside the mapping (the file is extended to cover
    them). Bytes already reserved cost nothing to reserve again."""
    if length <= 0:
        return
    if hasattr(os, "posix_fallocate"):
        os.posix_fallocate(fd, start, length)
    elif os.fstat(fd).st_size < start + length:          # (systems without it: the file stays sparse)
        os.ftruncate(fd, start + length)


def _map(fd, shape, dtype):
    nbytes = int(np.prod(shape, dtype=np.int64)) * dtype.itemsize
    m = _Map(fd, nbytes)
    own = os.dup(fd)
    m.fd = own
    _LIVE[0] += 1
    _LIVE[1] += nbytes
    weakref.finalize(m, _close, own, nbytes)
    return np.ndarray(shape, dtype=dtype, buffer=m)


def _mapping(a):
    b = a
    while b is not None:
        if isinstance(b, _Map):
            return b
        b = getattr(b, "base", None)
        if isinstance(b, memoryview):
            b = b.obj
    return None


def is_spilled(a) -> bool:
    return isinstance(a, np.ndarray) and _mapping(a) is not None


def same_file(a, b) -> bool:
    ma, mb = _mapping(a), _mapping(b)
    return ma is not None and mb is not None and os.path.samestat(os.fstat(ma.fd), os.fstat(mb.fd))


def reserved_bytes(a) -> int:
    """Disk held by the file under a mapped array."""
    return os.fstat(_mapping(a).fd).st_blocks * 512


def live() -> tuple[int, int]:
    """(mapped files open, their bytes)."""
    return _LIVE[0], _LIVE[1]


def undo_regrow(old, new) -> None:
    """Give back the disk a regrow took, when its result is being discarded (a later column failed): the file goes
    back to the old array's length, so a retry grows it in place again (Codex's recheck of review 047, finding 2).
    Only for a `new` that nothing has written through and that is dropped straight after."""
    m, mn = _mapping(old), _mapping(new)
    if m is None or mn is None or not same_file(old, new):
        return
    if os.fstat(m.fd).st_size > old.nbytes == len(m):
        os.ftruncate(m.fd, old.nbytes)


def alloc(shape, dtype, fill=0):
    """An array of this shape filled with `fill`: in a mapped file if it is large, else in memory."""
    shape = tuple(int(s) for s in (shape if isinstance(shape, (tuple, list)) else (shape,)))
    dtype = np.dtype(dtype)
    nbytes = int(np.prod(shape, dtype=np.int64)) * dtype.itemsize
    if not on() or nbytes < SPILL_MIN or shape[0] == 0:
        return np.full(shape, fill, dtype=dtype)
    _COUNT[0] += 1
    path = os.path.join(_dir(), f"a{_COUNT[0]}.bin")
    fd = os.open(path, os.O_RDWR | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        os.unlink(path)                                  # the open handle keeps it; nothing is left behind
        _reserve(fd, 0, nbytes)                          # the new space reads as zeros
        a = _map(fd, shape, dtype)
    finally:
        os.close(fd)
    if fill != 0:
        a[...] = fill
    return a


def regrow(old, cap: int, fill=0):
    """`old` with its first axis grown to `cap` rows, the new rows at `fill`, every old row kept exactly. A mapped
    array grows its own file (nothing is copied); an ordinary one that becomes large moves into a mapped file."""
    cap = int(cap)
    n = len(old)
    if cap <= n:
        return old
    tail = old.shape[1:]
    dtype = old.dtype
    m = _mapping(old)
    if m is not None and not (old.flags.c_contiguous and old.nbytes == len(m) == os.fstat(m.fd).st_size
                              and old.ctypes.data == np.frombuffer(m, np.uint8, count=0).ctypes.data):
        m = None                       # not the whole file (a part, a strided view, or an older mapping of a
        # file grown since: Codex rechecks of review 045): copied
    if m is not None:
        row = int(np.prod(tail, dtype=np.int64)) * dtype.itemsize
        size = os.fstat(m.fd).st_size
        _reserve(m.fd, 0, cap * row)   # the whole length, every time: a retry after a failure reserves it all too
        try:
            a = _map(m.fd, (cap,) + tail, dtype)
        except BaseException:          # the file back to its length, so a retry grows it in place (recheck 2 of 047)
            os.ftruncate(m.fd, size)
            raise             # the same file: the old rows are already there
        if fill != 0:
            a[n:] = fill
        return a
    a = alloc((cap,) + tail, dtype, fill)
    a[:n] = old
    return a
