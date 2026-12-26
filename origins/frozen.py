"""Read-only dicts and lists for sealed events (docs/HISTORY_STORE_CONTRACT.md, G2; build piece 2).

A sealed event read back must not be mistaken for the record: changing the copy would change nothing, silently. These
are ordinary dicts and lists to every reader (indexing, iteration, ==, isinstance, json), but writing to one raises
SealedError, nested values included. A deep copy (of a whole world, say) shares them, as it shares tuples: they cannot
change. `thaw` gives an ordinary, writable copy, all the way down."""
import json


class SealedError(TypeError):
    """A write into a sealed event."""


def _refuse(self, *a, **k):
    raise SealedError("this event is sealed: it can change only in the step that made it (or, for an outbreak, while "
                      "it spreads)")


class FrozenDict(dict):
    __slots__ = ()
    __setitem__ = __delitem__ = __ior__ = update = pop = popitem = setdefault = clear = _refuse

    def copy(self):
        return dict(self)

    def __deepcopy__(self, memo):
        return self

    def __reduce__(self):
        return FrozenDict, (dict(self),)


class FrozenList(list):
    __slots__ = ()
    __setitem__ = __delitem__ = __iadd__ = __imul__ = _refuse
    append = extend = insert = pop = remove = clear = sort = reverse = _refuse

    def copy(self):
        return list(self)

    def __deepcopy__(self, memo):
        return self

    def __reduce__(self):
        return FrozenList, (list(self),)


_NESTED = (dict, list, tuple)
_set_key, _set_item = dict.__setitem__, list.__setitem__


def freeze(x):
    """A read-only copy of a JSON-like value, all the way down. Tuples become lists, as they do in the stored JSON, so
    an event reads the same from memory and from disk."""
    if isinstance(x, dict):
        out = FrozenDict(x)                            # (copied whole, then only the nested values replaced: most are
        for k, v in x.items():                         # plain numbers and text, and old events are read by the million)
            if isinstance(v, _NESTED):
                _set_key(out, k, freeze(v))
        return out
    if isinstance(x, (list, tuple)):
        out = FrozenList(x)
        for i, v in enumerate(x):
            if isinstance(v, _NESTED):
                _set_item(out, i, freeze(v))
        return out
    return x


def thaw(x):
    """An ordinary, writable copy of a value, all the way down."""
    if isinstance(x, dict):
        return {k: thaw(v) for k, v in x.items()}
    if isinstance(x, list):
        return [thaw(v) for v in x]
    return x


def _view_list(x):
    return FrozenList([_view_list(v) if type(v) is list else v for v in x])


def _view_dict(d):                                      # called for the innermost dicts first
    for k, v in d.items():
        if type(v) is list:
            d[k] = _view_list(v)
    return FrozenDict(d)


_decode = json.JSONDecoder(object_hook=_view_dict).decode


def loads(line: bytes):
    """A stored JSON line as a read-only value: what freeze(json.loads(line)) gives, built as it is parsed."""
    return _decode(line.decode())
