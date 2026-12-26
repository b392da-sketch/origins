"""World state: plain data plus small helpers. Systems live in origins.sim.

People are stored as arrays (one row per person, ids never reused). Births,
deaths and partnerships are recorded on the person rows themselves; the
event log holds rarer events (bad years, splits, merges, discoveries,
interventions). Both are joined by origins.explain into one causal history.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import json as _json

import numpy as np

from . import names as N
from . import params as P
from . import frozen
from .frozen import SealedError, freeze
from .worldgen import Planet, generate

SCHEMA = 7                       # 4: per-band rows only for bands holding one, and the compact log (22 Nov 2026);
                                 # 5: the compact log in int32 and float64 columns (26 Nov 2026);
                                 # 6: every per-band array as band rows, for living bands only (27 Nov 2026);
                                 # 7: the polity log as arrays, not in meta.json (29 Nov 2026)
READABLE_SCHEMAS = (1, 2, 3, 4, 5, 6, 7)  # (reviews 040, 042: a reader of an older schema must refuse newer saves)
VERSION = "0.2.0-M1"

CAUSES = ["", "infancy and early childhood", "hunger", "accident or illness",
          "old age", "orphaned infant", "childbirth",
          "flood", "wildfire", "volcanic eruption", "earthquake", "disease outbreak",   # appended in M1
          "killed in war"]                                                                 # appended in M3
C = {name: i for i, name in enumerate(CAUSES)}

STREAMS = ["climate", "deaths", "partners", "births", "movement", "fission", "names", "founding",
           "language", "customs", "hazards", "crossing",
           "farming", "surplus", "polity", "conflict",
           "technology", "trade", "disease", "places"]   # new streams are appended, never inserted

# ids, ticks and cells all fit in 32 bits; people are never removed, so their rows are kept compact
FIELDS = {
    "alive": bool, "sex": np.int8, "cause": np.int8, "name_a": np.int16, "name_b": np.int16,
    "condition": np.float32, "death_cond": np.float32, "death_ratio": np.float32,
    "birth": np.int32, "death": np.int32, "mother": np.int32, "father": np.int32,
    "partner": np.int32, "band": np.int32, "preg_due": np.int32, "preg_father": np.int32,
    "youngest": np.int32, "partner_since": np.int32, "death_bad": np.int32,
    "death_cell": np.int32, "lang": np.int32, "role": np.int8, "wealth": np.float32, "birth_cell": np.int32, "folded": np.int32, "unfolded": np.int32, "death_interv": np.int32, "death_hazard": np.int32, "death_land": np.int32,
}
_ZERO_DEFAULT = {"alive", "sex", "cause", "condition", "death_cond", "death_ratio", "role", "wealth"}


class People:
    def __init__(self, capacity: int = 1024):
        self.n = 0
        for f, dt in FIELDS.items():
            setattr(self, f, self._blank(f, dt, capacity))

    @staticmethod
    def _blank(f, dt, cap):
        from . import spill
        return spill.alloc(cap, dt, 0 if f in _ZERO_DEFAULT else -1)

    def _grow(self, need: int):
        from . import spill                       # large fields live in mapped files (origins/spill.py)
        cap = len(self.alive)
        while cap < need:
            cap *= 2
        # every column grown first, then all set together: a failure part-way (a full disk) leaves the table as it
        # was, never some columns longer than others (Codex review 047, finding 3)
        grown = {}
        try:
            for f in FIELDS:
                grown[f] = spill.regrow(getattr(self, f), cap, 0 if f in _ZERO_DEFAULT else -1)
        except BaseException:
            for f, a in grown.items():                   # give back what was grown, so a retry needs no more disk
                spill.undo_regrow(getattr(self, f), a)
            raise
        for f, a in grown.items():
            setattr(self, f, a)

    def add_many(self, k: int) -> np.ndarray:
        if self.n + k > len(self.alive):
            self._grow(self.n + k)
        ids = np.arange(self.n, self.n + k)
        self.n += k
        return ids

    languages = None            # set by World: names are spoken in each person's language

    def name(self, i: int) -> str:
        lg = int(self.lang[i])
        if self.languages is not None and lg >= 0 and lg in self.languages:
            from .sim.language import compose_name
            return compose_name(self.languages[lg], int(self.name_a[i]), int(self.name_b[i]), self.sex[i] == 0)
        return N.render(int(self.name_a[i]), int(self.name_b[i]), self.sex[i] == 0)

    def arrays(self) -> dict:
        return {f: getattr(self, f)[:self.n] for f in FIELDS}   # views: a save reads them, a copy would double them

    @classmethod
    def from_arrays(cls, d: dict) -> "People":
        n = len(d["alive"])
        p = cls(1024)
        if n > len(p.alive):
            p._grow(n)
        for f in FIELDS:
            if f in d:                           # fields added later keep their defaults
                getattr(p, f)[:n] = d[f]
        p.n = n
        return p


@dataclass(slots=True)          # many thousands of bands are kept for history: keep each record small
class Band:
    id: int
    cell: int
    founded: int
    parent: int = -1
    leader: int = -1            # eldest member at founding, gives the band its name
    store: float = 0.0
    last_ratio: float = 1.0
    margin: float = 1.6         # recent food gathered / food needed (before eating)
    alive: bool = True
    ended: int = -1
    last_move: str = ""
    mode: str = "individual"    # or "group" (counts by age and sex; see sim/groups.py)
    group: int = -1
    fold_tick: int = -1
    group_name: str = ""
    group_deaths: int = 0
    trail: list = field(default_factory=list)   # recent (tick, cell), newest last
    language: int = 0           # the language this band speaks (sim/language.py)
    village: bool = False       # lives mainly from farming and stays put (sim/farming.py)
    village_since: int = -1
    farming_since: int = -1     # when this people (or the people it split from) first lived mainly by farming
    farm_years: int = 0
    founded_ev: int = -1        # events recorded before this band was founded: where among the events it began, for
    #                             the gate's provenance (a group's split leaves no event; Codex 2nd recheck of 046)


_NUM = [("cell", np.int32), ("founded", np.int32), ("parent", np.int32), ("leader", np.int64),
        ("store", np.float64), ("last_ratio", np.float64), ("margin", np.float64), ("ended", np.int32),
        ("group", np.int32), ("fold_tick", np.int32), ("group_deaths", np.int64), ("language", np.int32),
        ("village", np.bool_), ("village_since", np.int32), ("farming_since", np.int32), ("farm_years", np.int32),
        ("founded_ev", np.int64)]
_STR = ["last_move", "mode", "group_name"]
TRAIL_KEEP = 3


class Bands:
    """Every band that ever existed, by id. Living and recently ended bands are Band objects; bands that ended
    long ago are packed into columns (one row per band id) so that millions of past bands take little memory.
    Packed bands are read back as fresh Band objects; they never change again."""

    def __init__(self):
        self.live: dict[int, Band] = {}
        self.cap = 0
        self.packed = np.zeros(0, dtype=np.bool_)
        self._npacked = 0                # packed.sum(), kept so len() does not count 2 million flags (G4a pilot)
        self.col = {k: np.zeros(0, dtype=t) for k, t in _NUM}
        self.code = {k: np.zeros(0, dtype=np.int32) for k in _STR}
        self.trail = np.zeros((0, TRAIL_KEEP, 2), dtype=np.int64)
        self.trail_n = np.zeros(0, dtype=np.int8)
        self.strings: list[str] = [""]
        self._sid = {"": 0}

    # mapping interface
    def __getitem__(self, i):
        i = int(i)
        b = self.live.get(i)
        if b is not None:
            return b
        if 0 <= i < self.cap and self.packed[i]:
            return self._unpack(i)
        raise KeyError(i)

    def get(self, i, default=None):
        if i is None:
            return default
        try:
            return self[i]
        except (KeyError, TypeError, ValueError):
            return default

    def __setitem__(self, i, b):
        self.live[int(i)] = b

    def __contains__(self, i):
        i = int(i)
        return i in self.live or (0 <= i < self.cap and bool(self.packed[i]))

    def __len__(self):
        if self._npacked is None:
            self._npacked = int(self.packed.sum())
        return len(self.live) + self._npacked

    def values(self):
        """All bands in id order (packed ones rebuilt: slow for very large worlds)."""
        ids = sorted(set(self.live) | set(np.nonzero(self.packed)[0].tolist()))
        return [self[i] for i in ids]

    def _grow(self, n):
        if n <= self.cap:
            return
        cap = max(n, 2 * self.cap, 1024)
        def g(a, shape=None):
            out = np.zeros((cap,) + a.shape[1:], dtype=a.dtype)
            out[:len(a)] = a
            return out
        self.packed = g(self.packed)
        self.col = {k: g(v) for k, v in self.col.items()}
        self.code = {k: g(v) for k, v in self.code.items()}
        self.trail = g(self.trail)
        self.trail_n = g(self.trail_n)
        self.cap = cap

    def _s(self, x: str) -> int:
        k = self._sid.get(x)
        if k is None:
            k = self._sid[x] = len(self.strings)
            self.strings.append(x)
        return k

    def pack(self, before: int):
        """Pack bands that ended before tick `before`."""
        done = [i for i, b in self.live.items() if not b.alive and 0 <= b.ended < before]
        if not done:
            return 0
        self._grow(max(done) + 1)
        for i in done:
            b = self.live.pop(i)
            for k, _ in _NUM:
                self.col[k][i] = getattr(b, k)
            for k in _STR:
                self.code[k][i] = self._s(getattr(b, k))
            tr = b.trail[-TRAIL_KEEP:]
            self.trail_n[i] = len(tr)
            for j, (t, c) in enumerate(tr):
                self.trail[i, j] = (t, c)
            self.packed[i] = True
            self._npacked = None
        return len(done)

    def _unpack(self, i) -> Band:
        b = Band(i, int(self.col["cell"][i]), int(self.col["founded"][i]))
        for k, t in _NUM:
            v = self.col[k][i]
            setattr(b, k, bool(v) if t is np.bool_ else float(v) if t is np.float64 else int(v))
        for k in _STR:
            setattr(b, k, self.strings[int(self.code[k][i])])
        b.alive = False
        b.trail = [(int(t), int(c)) for t, c in self.trail[i, :int(self.trail_n[i])]]
        return b

    # saving
    def arrays(self) -> dict:
        n = int(np.nonzero(self.packed)[0].max()) + 1 if self.packed.any() else 0
        out = {"packed": self.packed[:n], "trail": self.trail[:n], "trail_n": self.trail_n[:n]}
        out.update({"c_" + k: v[:n] for k, v in self.col.items()})
        out.update({"s_" + k: v[:n] for k, v in self.code.items()})
        return out

    def load_arrays(self, d: dict, strings: list):
        n = len(d.get("packed", []))
        self._grow(n)
        if n:
            self.packed[:n] = d["packed"]
            self._npacked = None
            self.trail[:n] = d["trail"]
            self.trail_n[:n] = d["trail_n"]
            for k in self.col:
                if "c_" + k in d:
                    self.col[k][:n] = d["c_" + k]
                else:                                  # a column added since the save was made
                    self.col[k][:n] = -1 if k == "founded_ev" else 0
            for k in self.code:
                self.code[k][:n] = d["s_" + k]
        self.strings = list(strings) or [""]
        self._sid = {x: k for k, x in enumerate(self.strings)}


def log_row(w, name: str, row: list, cap: int) -> None:
    """Append a row to a sampled log (w.<name>) so that it covers the whole history in at most cap rows: every
    stride-th row is kept, and when the log is full, every second row is dropped and the stride doubles. No random
    numbers are drawn. (Until 12 November 2026 these logs kept only their latest rows, so gate checks saw only the
    last centuries of a history.)"""
    log = getattr(w, name)
    s = w.log_strides.setdefault(name, [0, 1])
    if s[0] % s[1] == 0:
        log.append(row)
        if len(log) > cap:
            log[:] = log[::2]
            s[1] *= 2
    s[0] += 1


class EventStore:
    """The event record: a list of event dicts whose old events live on disk (docs/HISTORY_STORE_CONTRACT.md, G2).

    An event can change only in the step that made it. `seal`, called at the end of every engine step (and nowhere
    inside one), makes the step's events read-only: whoever reads a sealed event gets a view whose every write raises
    `frozen.SealedError`. The exception is an outbreak that is still spreading (one the world's active hazards name): it
    stays an ordinary dict until it ends, and is sealed, with its final contents, at the end of that step.

    The newest sealed events stay in memory; older ones are written as JSON lines to a temporary file, also only by
    `seal`, and read back when asked for. Until 26 December 2026 `append` moved events to the file by count, in the
    middle of a step, and an update to an event it had just moved was silently lost.
    """
    HOT = 20_000          # newest events kept in memory
    BATCH = 50_000        # move to disk, at a seal, when more than this many are in memory

    def __init__(self, events=(), open_ids=()):
        """`events`: a saved record, all of it sealed but for `open_ids`, the outbreaks still spreading."""
        import array
        self._offs = array.array("q")    # file position of each cold event, or -1 for one kept as a dict
        self._kind = array.array("H")    # each cold event's kind, as a number (names in _names): the gates find
        self._names: list = []           # events of a kind without reading every event (4 December 2026)
        self._code: dict = {}
        self._keep: dict = {}            # number -> dict, for cold events that are still open
        self._open: set = set()          # numbers of the events before the last seal that may still change
        self._file = None
        self._end = 0
        self._hot: list = []             # the newest events: sealed ones (or open outbreaks), then this step's
        self._sealed = 0                 # how many events, from the start, the last seal covered
        open_ids = {int(i) for i in open_ids}
        for e in events:
            self._hot.append(e)
            if len(self._hot) > self.BATCH:
                self.seal(open_ids, partial=True)
        if self._hot:
            self.seal(open_ids)

    def __len__(self):
        return len(self._offs) + len(self._hot)

    # ------------------------------------------------------------- writing
    def append(self, e: dict):
        self._hot.append(e)

    def pop(self):
        """Take back the newest event, which must be of this step (a raid with no one killed leaves none)."""
        if len(self) <= self._sealed:
            raise SealedError("the newest event is sealed and cannot be taken back")
        return self._hot.pop()

    def seal(self, open_ids=(), partial=False):
        """End of a step: everything recorded so far becomes read-only, but for the events numbered in `open_ids`.
        (`partial`: more of a saved record is still being read, so open events may be yet to come.)"""
        open_ids = {int(i) for i in open_ids}
        n = len(self)
        bad = [i for i in open_ids if not (0 <= i < n or partial)
               or (0 <= i < self._sealed and i not in self._open)]
        if bad:
            raise SealedError(f"events {sorted(bad)[:5]} cannot be open: they are sealed or do not exist")
        for i in sorted(self._open - open_ids):              # outbreaks that ended: their final contents
            j = i - len(self._offs)
            if j >= 0:
                self._hot[j] = freeze(self._hot[j])
            else:
                e = self._keep[i]
                self._offs[i] = self._write([e])[0]
                del self._keep[i]
            self._open.discard(i)
        self._open |= {i for i in open_ids if self._sealed <= i < n}
        move = len(self._hot) - self.HOT if len(self._hot) > self.BATCH else 0
        nc = len(self._offs)
        if not partial:                      # (events moving out need no view in memory, nor those of a record still
            for j in range(max(self._sealed - nc, move), len(self._hot)):       # being read, which mostly will too)
                if nc + j not in self._open:
                    self._hot[j] = freeze(self._hot[j])
        if move:
            self._move(move)
        self._sealed = len(self._offs) if partial else n

    def _write(self, events) -> list:
        """Append events to the file as JSON lines; their positions."""
        import tempfile
        if self._file is None:
            self._file = tempfile.TemporaryFile()
        at, chunk, end = [], [], self._end
        for e in events:
            b = _json.dumps(e, separators=(",", ":")).encode() + b"\n"
            at.append(end)
            end += len(b)
            chunk.append(b)
        self._file.seek(self._end)
        self._file.write(b"".join(chunk))
        self._end = end
        return at

    def _move(self, n):
        """Move the oldest n events in memory to the file (open ones stay as dicts, under their numbers)."""
        out, nc = [], len(self._offs)
        for j, x in enumerate(self._hot[:n]):
            k = self._code.get(x["kind"])
            if k is None:
                k = self._code[x["kind"]] = len(self._names)
                self._names.append(x["kind"])
            self._kind.append(k)
            if nc + j in self._open:
                self._keep[nc + j] = x
            else:
                out.append(x)
        at = iter(self._write(out))
        for j in range(n):
            self._offs.append(-1 if nc + j in self._open else next(at))
        del self._hot[:n]

    # ------------------------------------------------------------- reading
    def _cold(self, i, view=True):
        off = self._offs[i]
        if off < 0:
            return self._keep[i]
        f = self._file
        f.seek(off)
        return frozen.loads(f.readline()) if view else _json.loads(f.readline())

    def __getitem__(self, i):
        if isinstance(i, slice):
            return [self[j] for j in range(*i.indices(len(self)))]
        nc = len(self._offs)
        if i < 0:
            i += len(self)
        if i < 0 or i >= len(self):
            raise IndexError("event index out of range")
        if i >= nc:
            return self._hot[i - nc]
        return self._cold(i)

    def __iter__(self):
        return self._each(True)

    def plain(self):
        """Every event in order for a reader that only writes it out (persist): the stored ones as plain dicts, without
        the cost of a read-only view. Changing one changes nothing in the record."""
        return self._each(False)

    def _each(self, view):
        for i in range(len(self._offs)):    # (each read seeks: the caller may read other events in between)
            yield self._cold(i, view)
        yield from list(self._hot)

    def ids_of(self, kinds) -> np.ndarray:
        """Positions of the events of these kinds, in order, without reading the events (gates/; review 049)."""
        kinds = set(kinds)
        codes = [self._code[k] for k in kinds if k in self._code]
        cold = np.flatnonzero(np.isin(np.frombuffer(self._kind, dtype=np.uint16), codes)) if codes and len(self._kind) \
            else np.zeros(0, dtype=np.int64)
        nc = len(self._offs)
        hot = [nc + i for i, e in enumerate(self._hot) if e["kind"] in kinds]
        return np.concatenate([cold.astype(np.int64), np.array(hot, dtype=np.int64)])

    def of(self, kinds):
        """The events of these kinds, in order (each read from its place)."""
        for i in self.ids_of(kinds).tolist():
            yield self[i]

    def counts(self) -> dict:
        """Events of each kind, without reading the events."""
        out = {}
        if len(self._kind):
            for k, n in enumerate(np.bincount(np.frombuffer(self._kind, dtype=np.uint16)).tolist()):
                if n:
                    out[self._names[k]] = n
        for e in self._hot:
            out[e["kind"]] = out.get(e["kind"], 0) + 1
        return out

    def __bool__(self):
        return len(self) > 0

    def __del__(self):
        try:
            if self._file is not None:
                self._file.close()
        except Exception:
            pass


def open_outbreaks(hazards) -> set:
    """Numbers of the events that active hazards still update (sim/hazards.outbreaks). M4a's named diseases write one
    finished outbreak event a year, so theirs are never open."""
    return {int(h["event"]) for h in hazards if h.get("kind") == "outbreak"}


class World:
    """All mutable simulation state. Construct with World.new(world_seed, run_seed)."""

    def __init__(self, planet: Planet, run_seed: int):
        self.planet = planet
        self.world_seed = planet.seed
        self.run_seed = run_seed
        self.t = 0
        ss = np.random.SeedSequence([run_seed, planet.seed, 7919])   # independent histories per planet
        self.rng = {name: np.random.default_rng(s) for name, s in zip(STREAMS, ss.spawn(len(STREAMS)))}
        n = planet.n
        self.stock = np.zeros(n)
        self.known = np.zeros(n, dtype=bool)
        self.discovered_by = -np.ones(n, dtype=np.int64)
        self.discovered_at = -np.ones(n, dtype=np.int64)
        self.region_z = np.zeros(planet.n_regions)
        self.region_factor = np.ones(planet.n_regions)
        self.region_bad_event = -np.ones(planet.n_regions, dtype=np.int64)
        self.food_modifier = np.ones(n)            # observer interventions only
        self.intervention_event = -np.ones(n, dtype=np.int64)
        self.pending_restore: list = []
        self.cell_hunger = np.zeros(n)             # diagnostics: hunger deaths and births recorded per land cell
        self.cell_births = np.zeros(n)
        self.people = People()
        self.bands = Bands()
        self.next_band = 0
        self.events = EventStore()
        self.log_strides: dict = {}      # sampled logs: name -> [rows offered, stride] (see log_row)
        self.counts = {"founders": 0, "births": 0, "deaths": 0, "births_ind": 0,
                       "folded": 0, "unfolded": 0}
        from .sim.groups import Groups
        self.groups = Groups()
        self.follow = -1
        self.reveal_pending: set = set()
        self._binfo = None
        self._living = None
        self._pool = None            # candidate living bands (speed only)
        self.ledger = {"regrowth": 0.0, "harvest": 0.0, "eaten": 0.0, "spoiled": 0.0, "farmed": 0.0}
        self.invariant_failures: list[str] = []
        self.yearly: list[dict] = []
        self.accum = new_accumulators()
        self.season_stats: dict = {}
        self.intervened = False
        self._live = None
        from .sim import conflict, customs, farming, language, polity, surplus, technology
        language.init(self)
        customs.init(self)
        farming.init(self)
        surplus.init(self)
        polity.init(self)
        conflict.init(self)
        technology.init(self)
        from .sim import trade
        trade.init(self)
        from .sim import land
        land.init(self)
        self.people.languages = self.languages
        self.hazards: list = []                    # active hazards (sim/hazards.py)
        self.hazard_food = np.ones(n)              # hazard effect on wild food, recovering over years
        self.hazard_event = -np.ones(n, dtype=np.int64)
        self.immune = np.zeros(n)                  # share of a cell's people immune to the last outbreak
        self.timing: dict = {}

    # ------------------------------------------------------------------ time
    @property
    def year(self) -> int:
        return self.t // P.TICKS_PER_YEAR

    @property
    def quarter(self) -> int:
        return self.t % P.TICKS_PER_YEAR

    @property
    def years_bp(self) -> int:
        return P.START_YEARS_BP - self.year

    def ages(self, idx) -> np.ndarray:
        return (self.t - self.people.birth[idx]) / P.TICKS_PER_YEAR

    def alive_idx(self) -> np.ndarray:
        if self._live is None:
            self._live = np.nonzero(self.people.alive[:self.people.n])[0]
        return self._live

    def people_changed(self):
        self._live = None

    # ---------------------------------------------------------------- events
    def event(self, kind: str, cell: int = -1, band: int = -1, person: int = -1,
              causes: list | None = None, **data) -> int:
        eid = len(self.events)
        self.events.append({"id": eid, "t": self.t, "kind": kind, "cell": int(cell),
                            "band": int(band), "person": int(person),
                            "causes": causes or [], "data": data})
        return eid

    def seal_events(self):
        """The end of a step (engine.step): its events become read-only, but for outbreaks still spreading."""
        self.events.seal(open_outbreaks(self.hazards))

    # ----------------------------------------------------------------- bands
    def new_band(self, cell: int, parent: int = -1, leader: int = -1) -> Band:
        b = Band(self.next_band, int(cell), self.t, parent, leader)
        b.founded_ev = len(self.events)                   # its place among the events (gate provenance)
        b.trail.append((self.t, int(cell)))
        if parent >= 0:
            b.language = self.bands[parent].language
            b.farming_since = self.bands[parent].farming_since
        from .rows import band_rows
        band_rows(self).assign(b.id)                     # its row in every per-band array (origins/rows.py)
        from .sim import conflict, customs, farming, polity, surplus, technology
        customs.ensure(self, b.id, parent)
        farming.ensure(self, b.id, parent)
        surplus.ensure(self, b.id, parent)
        polity.ensure(self, b.id, parent)
        conflict.ensure(self, b.id, parent)
        technology.ensure(self, b.id, parent)
        from .sim import trade, disease
        trade.ensure(self, b.id, parent)
        disease.ensure(self, b.id, parent)
        self.bands[b.id] = b
        if self._pool is not None:
            self._pool[b.id] = b
        self.reveal_pending.add(b.id)
        self._living = None
        self.next_band += 1
        return b

    def band_name(self, b: Band) -> str:
        if b.group_name:
            return b.group_name
        return f"Band of {self.people.name(b.leader)}" if b.leader >= 0 else f"Band {b.id}"

    def living_bands(self):
        if self._living is None:
            # bands never come back to life, so only bands alive at the last rebuild (plus new ones) need checking
            if self._pool is None:
                self._pool = dict(self.bands.live)
            self._living = [b for b in self._pool.values() if b.alive]
            self._pool = {b.id: b for b in self._living}
        return self._living

    def bands_changed(self):
        self._living = None

    def live_index(self):
        """(ids, pos): the living bands' ids in living_bands() order, and each band id's position among them
        (-1 if not living). Per-band work on these compact arrays costs in proportion to living bands, not to
        every band that ever existed."""
        lb = self.living_bands()
        li = getattr(self, "_live_index", None)
        if li is None or li[0] is not lb or len(li[2]) < self.next_band:
            ids = np.fromiter((b.id for b in lb), dtype=np.int64, count=len(lb))
            pos = np.full(self.next_band, -1, dtype=np.int64)
            pos[ids] = np.arange(len(ids))
            li = self._live_index = (lb, ids, pos)
        return li[1], li[2]

    def live_sizes(self) -> np.ndarray:
        """People per living band (individuals plus group counts), aligned with live_index() ids."""
        from .sim import groups
        ids, pos = self.live_index()
        idx = self.alive_idx()
        out = np.bincount(pos[self.people.band[idx]], minlength=len(ids)).astype(float)
        return out + groups.live_sizes(self, pos, len(ids))

    def band_sizes(self) -> np.ndarray:
        """People per band id, individuals plus group counts."""
        from .sim import groups
        idx = self.alive_idx()
        out = np.bincount(self.people.band[idx], minlength=self.next_band).astype(float)
        return out + groups.sizes(self)

    def _check_ids(self, ids) -> np.ndarray:
        """Band ids as a non-negative integer array below next_band; anything else raises (Codex review 038,
        finding 2: an absent id must not read as an empty band or select another)."""
        a = np.asarray(ids)
        if a.size and not np.issubdtype(a.dtype, np.integer):
            raise TypeError(f"band ids must be integers, not {a.dtype}")
        a = a.astype(np.int64, copy=False)
        if a.size and (a.min() < 0 or a.max() >= self.next_band):
            raise IndexError("band id out of range")
        return a

    def band_size(self, band_id: int) -> float:
        """People in one band, individuals plus group counts: band_sizes()[band_id] without building the array for
        every band id ever issued (G4a pilot, 21 November 2026: called on every move between bands, it took half the
        time at planet-4 scale). The same number to the last bit: the group rows are added in row order, from 0.
        The id must be an integer in 0..next_band-1 (review 038)."""
        band_id = int(self._check_ids([band_id])[0])
        idx = self.alive_idx()
        n = float(np.count_nonzero(self.people.band[idx] == band_id))
        G = self.groups
        rows = G.rows()
        g = 0.0
        if len(rows):
            mine = rows[G.band[rows] == band_id]
            for v in (G.F[mine].sum(1) + G.M[mine].sum(1)).tolist():
                g += v
        return n + g

    def sizes_of(self, ids) -> np.ndarray:
        """band_sizes()[ids] for some band ids, without building the array for every band id ever issued (G4a
        pilot, 21 November 2026). The same numbers to the last bit: individuals are counted, and each band's group
        rows are added in row order from 0, as band_sizes does. Ids must be integers in 0..next_band-1 (review
        038)."""
        ids = self._check_ids(ids)
        if ids.size == 0:
            return np.zeros(ids.shape)
        u, inv = np.unique(ids, return_inverse=True)
        idx = self.alive_idx()

        def at(v):
            k = np.minimum(np.searchsorted(u, v), len(u) - 1)
            ok = u[k] == v
            return k[ok], ok
        k, _ = at(self.people.band[idx])
        out = np.bincount(k, minlength=len(u)).astype(float)
        G = self.groups
        rows = G.rows()
        g = np.zeros(len(u))
        if len(rows):
            k, ok = at(G.band[rows])
            r = rows[ok]                                   # only the rows of the bands asked about are summed
            np.add.at(g, k, G.F[r].sum(1) + G.M[r].sum(1))
        return (out + g)[inv].reshape(ids.shape)

    def population(self) -> int:
        from .sim import groups
        return int(len(self.alive_idx()) + round(groups.sizes(self).sum()))

    def members(self, band_id: int) -> np.ndarray:
        idx = self.alive_idx()
        return idx[self.people.band[idx] == band_id]

    def add_people(self, sex: np.ndarray, mother: np.ndarray, father: np.ndarray,
                   band: np.ndarray, condition: np.ndarray, cell: np.ndarray) -> np.ndarray:
        p = self.people
        k = len(sex)
        ids = p.add_many(k)
        rng = self.rng["names"]
        p.alive[ids] = True
        p.sex[ids] = sex
        p.birth[ids] = self.t
        p.mother[ids] = mother
        p.father[ids] = father
        p.band[ids] = band
        p.condition[ids] = condition
        p.birth_cell[ids] = cell
        p.lang[ids] = [self.bands[int(x)].language for x in band]
        for i in ids:
            a, b = N.draw(rng)
            p.name_a[i], p.name_b[i] = a, b
        self.people_changed()
        return ids

    @classmethod
    def new(cls, world_seed: int, run_seed: int, planet: Planet | None = None) -> "World":
        planet = planet or generate(world_seed)
        w = cls(planet, run_seed)
        from .sim import climate, founding
        climate.init(w)
        founding.found(w)
        return w


def new_accumulators():
    # age groups: 0, 1-4, 5-9, ..., 75-79, 80+ (18 groups); fertility 15-19 .. 45-49 (7 groups)
    return {"person_years": np.zeros(18), "deaths": np.zeros(18),
            "woman_years": np.zeros(7), "births_by_age": np.zeros(7),
            "deaths_by_cause": np.zeros(len(CAUSES)), "band_sizes": []}


def age_group(age: np.ndarray) -> np.ndarray:
    age = np.asarray(age, dtype=float)
    g = np.where(age < 1, 0, np.where(age < 5, 1, np.minimum(2 + ((age - 5) // 5), 17)))
    return g.astype(np.int64)
