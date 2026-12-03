"""Events of given kinds, for building gate records (Codex review 049, finding 3).

Pilot 9's planet 4 had 27 million events by year 11,113, nearly all on disk. Building its record read every event
about a dozen times, four minutes a pass. The event store knows each stored event's kind, so the record reads only
the events it uses, each from its place, in order. A plain list of events (older tests) is read whole.
"""
import numpy as np


def ids(w, kinds) -> np.ndarray:
    ev = w.events
    if hasattr(ev, "ids_of"):
        return ev.ids_of(kinds)
    kinds = set(kinds)
    return np.array([i for i, e in enumerate(ev) if e["kind"] in kinds], dtype=np.int64)


def of(w, kinds):
    ev = w.events
    if hasattr(ev, "of"):
        yield from ev.of(kinds)
        return
    kinds = set(kinds)
    for e in ev:
        if e["kind"] in kinds:
            yield e


def counts(w) -> dict:
    ev = w.events
    if hasattr(ev, "counts"):
        return ev.counts()
    out = {}
    for e in ev:
        out[e["kind"]] = out.get(e["kind"], 0) + 1
    return out


def count(w, kind) -> int:
    return int(counts(w).get(kind, 0))
