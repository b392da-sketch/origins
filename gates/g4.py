"""Gate G4a — 'knowledge and exchange'. See docs/M4_SPECIFICATION_v1.md section 9 and docs/G4A_GATE_PLAN.md (approved
by Ben, 21 November 2026, with the review-034 decisions).

Each history runs as in G3 (until 6,000 years after its first farming village, or 30,000 years). Arms (ARMS) run the
same histories with one mechanism changed: no population effect on invention (check 6), no curation, no prestige
goods, and a fixed four partners per band (the comparisons agreed for the gate in November).

  python -m gates.g4 run --jobs 1:1,2:1 [--arm nopop]
  python -m gates.g4 report

Results go to gates/results_g4/. Each record is a G3 record (so G3's checks, and through them M0-M2, can be re-run
on it) plus the measurements of docs/G4A_GATE_PLAN.md. Nothing here draws from the simulation's random streams or
changes its state. The census uses its own generator; two observers (on the land's yearly accounts and on help
between partners) read values the simulation has computed and record them in the probe, changing nothing.
"""
from __future__ import annotations

import argparse
import os
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from gates import g2, g3  # noqa: E402
from gates.g0 import _planet  # noqa: E402

OUT = ROOT / "gates" / "results_g4"
CENSUS_YEARS = 100
CENSUS_BANDS = 2000
SAMPLE_CHAINS = 200
ADOPTION_ROWS = 20000
# the arms: name -> parameters changed (Ben, 21 November 2026, after Codex review 034)
ARMS = {
    "nopop": {"TECH_POP_EXPONENT": 0.0},          # check 6
    "nocuration": {"CURATION": False},            # the curation knock-out (Ben, 15-16 November 2026)
    "noprestige": {"PRESTIGE_HOLD": 0.0},         # the prestige-goods knock-out (trade stage 5)
    "fourpartners": {"PARTNERS_CAP": 4},          # a fixed four partners per band, against the square-root allowance
}
# event kinds whose cause chains the gate samples (check 11); each must appear in some history
CHAIN_KINDS = {"invention": "invention", "technique_lost": "loss", "technique_adopted": "adoption",
               "good_arrived": "goods arrival", "gift_exchange": "gift exchange", "trade_route_opened": "trade route",
               "helped_by_partners": "help in need", "technique_cut_off": "import cut off",
               "new_disease": "new disease", "outbreak": "outbreak", "land_hunger": "land and hunger",
               "land_move": "land and moves", "place_named": "place name"}

_PR = {"pr": None}                                  # the probe the observers write to (one history at a time)


# --------------------------------------------------------------------------------------------- observers

def install_observers():
    """Wrap two functions so the gate sees values the simulation computes and then discards. Neither wrapper
    changes an argument, a result or the world (Codex review 034, findings 3 and 7)."""
    from origins.sim import land, trade
    if getattr(land, "_g4_wrapped", False):
        return
    clear0 = land._clear_year

    def clear_year(w):
        pr = _PR["pr"]
        if pr is not None and getattr(w, "land_wild", None) is not None and w.land_wild.sum() > 0:
            # hunting pressure (the year's take against the year's maxima) and the crop factor (fertility x salt)
            # on cells farmed this year, as land.yearly used them, just before the year's accounts are cleared
            hunt = pr.setdefault("hunt", {})
            hc = np.nonzero((w.land_wild > 0) & (w.land_take > 0))[0]
            h = w.land_take[hc] / w.land_wild[hc]
            for c, v in zip(hc.tolist(), h.tolist()):
                r = hunt.setdefault(str(c), [0.0, 0])
                r[0] += v
                r[1] += 1
            fc = np.nonzero(w.land_seasons > 0)[0]
            if len(fc):
                cf = land.crop_factor(w, fc)
                irr = w.land_irr[fc] > 0
                crops = pr.setdefault("crops", {})
                for c, v, ir in zip(fc.tolist(), cf.tolist(), irr.tolist()):
                    r = crops.setdefault(str(c), [None, 0.0, 0, 0])      # first factor, last, years, irrigated years
                    if r[0] is None:
                        r[0] = round(v, 4)
                    r[1] = round(v, 4)
                    r[2] += 1
                    r[3] += int(ir)
        return clear0(w)

    share0 = trade.share_in_need

    def share_in_need(w, bands, ids, avail, need_now, keep_need):
        pr = _PR["pr"]
        out = share0(w, bands, ids, avail, need_now, keep_need)
        if pr is not None and getattr(w, "partner_of", None) is not None and len(ids):
            short = np.maximum(need_now - avail, 0.0)                      # need before any transfer
            has = np.array([int(b) < len(w.partner_of) and (w.partner_of[int(b)] >= 0).any() for b in ids])
            elig = (short > 0) & has
            got = np.maximum(out - avail, 0.0)
            y = str(int(w.year))
            r = pr.setdefault("help", {}).setdefault(y, [0, 0, 0.0, 0.0, 0])
            # [band-seasons with partners, of them short before help, food short before help, food given, helped]
            r[0] += int(has.sum())
            r[1] += int(elig.sum())
            r[2] += float(short[elig].sum())
            r[3] += float(got[elig].sum())
            r[4] += int((got[elig] > 0).sum())
        return out

    land._clear_year = clear_year
    trade.share_in_need = share_in_need             # foraging calls it as trade.share_in_need, so this is seen
    land._g4_wrapped = True


# --------------------------------------------------------------------------------------------- during the run

def census(w, pr):
    """Yearly: villages' unbroken cropping by cell (check 9). Every CENSUS_YEARS: a panel of up to CENSUS_BANDS living
    bands, kept from one census to the next while they live and topped up at random (checks 2, 3, 5). Rows:
    [year, band, cell, connected people (as invention uses them), skilled within reach, mean need over the
    techniques it could invent, how many it could invent, techniques known, farm share, alive at the next census]."""
    from origins.sim import technology as T
    if getattr(w, "tech", None) is None:
        return
    live = w.living_bands()
    if not live:
        return
    farm = pr.setdefault("farm_years", {})          # cell -> [years farmed by a village, current unbroken run]
    seen = set()
    for b in live:
        if w.farm_share[b.id] >= 0.5 and b.cell not in seen:
            seen.add(b.cell)
            r = farm.setdefault(str(b.cell), [0, 0])
            r[0] += 1
            r[1] += 1
    for c, r in farm.items():
        if int(c) not in seen:
            r[1] = 0
    if w.year % CENSUS_YEARS:
        return
    ids = np.array([b.id for b in live])
    cells = np.array([b.cell for b in live])
    sizes = np.asarray(w.live_sizes(), dtype=float)
    cell_pop = np.bincount(cells, weights=sizes, minlength=w.planet.n)
    connected = T.connected_people(w, ids, cells, cell_pop)          # exactly what invention uses (finding 5)
    sk = T.skilled(w, live, ids)
    sk_cell = np.bincount(cells, weights=sk, minlength=w.planet.n)
    sk_reach = T._reach(w, cells, sk_cell[:, None])[:, 0]
    ti = getattr(w, "trade_in", None)                 # the trade-need accessor may make this array: put it back
    ti_copy = None if ti is None else ti.data.copy()   # as it was, so the census changes nothing (review 036)
    needs = T._needs(w, live, ids, cells, sizes, cell_pop)
    if ti is None:
        made = getattr(w, "trade_in", None)
        if made is not None:
            made.slots.arrays.remove(made)
        w.trade_in = None
    else:
        w.trade_in = ti
        ti.data[:len(ti_copy)] = ti_copy
    need = np.stack([needs[t.need] for t in T.TECHNIQUES], axis=1)
    eligible = T._possible(w, ids, cells) & (w.tech[ids] <= 0)        # what it could invent now (finding 5)
    n_elig = eligible.sum(axis=1)
    mean_need = np.where(n_elig > 0, (need * eligible).sum(axis=1) / np.maximum(n_elig, 1), np.nan)
    known = (w.tech[ids] > 0).sum(axis=1)
    alive = set(ids.tolist())
    rows = pr.setdefault("census", [])
    last = pr.get("census_panel", [])
    for r in rows:                                   # did last census's bands live to this one?
        if r[0] == w.year - CENSUS_YEARS and r[-1] is None:
            r[-1] = r[1] in alive
    keep = [b for b in last if b in alive]
    rng = np.random.default_rng([int(w.world_seed), int(w.run_seed), int(w.year)])
    others = sorted(alive - set(keep))
    room = CENSUS_BANDS - len(keep)
    if room > 0 and others:
        keep += [int(x) for x in rng.choice(others, min(room, len(others)), replace=False)]
    pr["census_panel"] = sorted(keep)
    pos = {int(b): i for i, b in enumerate(ids.tolist())}
    for b in pr["census_panel"]:
        i = pos[b]
        rows.append([int(w.year), int(b), int(cells[i]), round(float(connected[i]), 1), round(float(sk_reach[i]), 1),
                     None if np.isnan(mean_need[i]) else round(float(mean_need[i]), 3), int(n_elig[i]),
                     int(known[i]), round(float(w.farm_share[b]), 3), None])


# --------------------------------------------------------------------------------------------- at the end

def _steps(w, sources) -> np.ndarray:
    """Cell steps over land and coast from the nearest source cell (-1 where unreachable)."""
    pl = w.planet
    nb = pl.grid.neighbours
    d = np.full(pl.n, -1, dtype=np.int64)
    front = [int(c) for c in sources]
    for c in front:
        d[c] = 0
    k = 0
    while front:
        k += 1
        nxt = []
        for c in front:
            for x in nb[c]:
                if x >= 0 and d[x] < 0 and (pl.land[x] or pl.coast[x]):
                    d[x] = k
                    nxt.append(int(x))
        front = nxt
    return d


def _splits(w):
    """Every band founded by a split, as (place among the events, tick founded, band, parent), the place being the
    number of events recorded before it (-1 in saves from before 3 December 2026), in order. Group-mode splits leave
    no event (Codex review 046, finding 3), so the bands themselves are read, living and packed."""
    B = getattr(w, "bands", None)
    if B is None:                                    # (an events-only stand-in, as in the tests)
        return []
    n = int(w.next_band)
    founded = np.full(n, -1, dtype=np.int64)
    parent = np.full(n, -1, dtype=np.int64)
    at = np.full(n, -1, dtype=np.int64)
    k = min(n, B.cap)
    if k:
        pk = B.packed[:k]
        founded[:k][pk] = B.col["founded"][:k][pk]
        parent[:k][pk] = B.col["parent"][:k][pk]
        if "founded_ev" in B.col:
            at[:k][pk] = B.col["founded_ev"][:k][pk]
    for i, b in B.live.items():
        if i < n:
            founded[i], parent[i], at[i] = b.founded, b.parent, getattr(b, "founded_ev", -1)
    ids = np.nonzero(parent >= 0)[0]
    o = np.lexsort((ids, founded[ids], at[ids]))
    return [(int(at[i]), int(founded[i]), int(i), int(parent[i])) for i in ids[o]]


def census_counts(census, inv, lost):
    """For each band-century the census covers ([year, band] of its rows), the inventions and practised losses in
    that century, where either is not zero: [year, band, inventions, losses]. What G4a's checks 3 and 5 read from the
    rows (gates/g4_report.py), so the record need not carry every row (Codex review 049, finding 3)."""
    C = 100                                          # (g4_report.CENSUS_YEARS)
    keys = {(int(row[1]), int(row[0])) for row in census}
    ni, nl = {}, {}
    for y, b, t in inv:
        k = (b, (y // C) * C)
        if k in keys:
            ni[k] = ni.get(k, 0) + 1
    for y, b, t, practised, _c in lost:
        k = (b, (y // C) * C)
        if practised and k in keys:
            nl[k] = nl.get(k, 0) + 1
    return [[y, b, ni.get((b, y), 0), nl.get((b, y), 0)] for b, y in sorted(set(ni) | set(nl), key=lambda k: (k[1], k[0]))]


TRANS_KINDS = ("fission", "invention", "technique_adopted", "technique_lost", "technique_recovered")
_HOW = (None, "own", "others")


class _Holdings:
    """Each band's record of each technique, as arrays rather than a dict of lists per band (Codex review 049,
    finding 3: at year 11,113 the dicts took about 4 GB). A band is "held" once it has had any record, as a key of
    the dict was: a daughter takes her mother's records only if the mother is held and she is not. Read back as
    the dict was: hold[band] -> {technique: [how, steps]}, steps None where a source's own steps were unknown."""

    def __init__(self, nb, keys):
        self.keys = list(keys)
        self.col = {k: i for i, k in enumerate(self.keys)}
        shape = (max(int(nb), 1), len(self.keys))
        self.how = np.zeros(shape, dtype=np.int8)          # 0 none, 1 own, 2 others
        self.steps = np.full(shape, -1, dtype=np.int16)    # -1: not known (None); widened if steps grow past
        self.lhow = np.zeros(shape, dtype=np.int8)         # int16 (5 million bands at year 11,113: review 049)
        self.lsteps = np.full(shape, -1, dtype=np.int16)    # the record set aside by a loss
        self.seen = np.zeros(shape, dtype=bool)            # adopted at least once
        self.held = np.zeros(shape[0], dtype=bool)

    def _fit(self, b, t=None):
        """(row, column), growing the arrays for a band or technique not yet seen."""
        c = None
        if t is not None:
            c = self.col.get(t)
            if c is None:
                c = self.col[t] = len(self.keys)
                self.keys.append(t)
        rows, cols = self.how.shape
        if b >= rows or (c is not None and c >= cols):
            r2, c2 = max(rows, 2 * rows if b >= rows else rows, b + 1), max(cols, len(self.keys))
            for name, fill in (("how", 0), ("steps", -1), ("lhow", 0), ("lsteps", -1), ("seen", False)):
                a = getattr(self, name)
                g = np.full((r2, c2), fill, dtype=a.dtype)
                g[:rows, :cols] = a
                setattr(self, name, g)
            h = np.zeros(r2, dtype=bool)
            h[:rows] = self.held
            self.held = h
        return b, c

    def __contains__(self, b):
        return 0 <= b < len(self.held) and bool(self.held[b])

    def record(self, b, t):
        if b not in self:
            return None
        c = self.col.get(t)
        if c is None or not self.how[b, c]:
            return None
        s = int(self.steps[b, c])
        return [_HOW[self.how[b, c]], None if s < 0 else s]

    def put(self, b, t, how, steps):
        b, c = self._fit(b, t)
        self.held[b] = True
        self.how[b, c] = _HOW.index(how)
        if steps is not None and steps > np.iinfo(self.steps.dtype).max:
            self.steps, self.lsteps = self.steps.astype(np.int64), self.lsteps.astype(np.int64)
        self.steps[b, c] = -1 if steps is None else steps

    def copy(self, child, mother):
        """The daughter takes her mother's records, if the mother is held and she is not."""
        if child in self or mother not in self:
            return
        child, _ = self._fit(child)
        self.held[child] = True
        self.how[child], self.steps[child] = self.how[mother], self.steps[mother]

    def lose(self, b, t):
        if b not in self or t not in self.col or not self.how[b, self.col[t]]:
            return
        c = self.col[t]
        self.lhow[b, c], self.lsteps[b, c] = self.how[b, c], self.steps[b, c]
        self.how[b, c], self.steps[b, c] = 0, -1

    def recover(self, b, t):
        c = self.col.get(t)
        if c is None or b >= len(self.held) or not self.lhow[b, c]:
            return
        self.held[b] = True
        self.how[b, c], self.steps[b, c] = self.lhow[b, c], self.lsteps[b, c]
        self.lhow[b, c], self.lsteps[b, c] = 0, -1

    def first_time(self, b, t):
        b, c = self._fit(b, t)
        if self.seen[b, c]:
            return False
        self.seen[b, c] = True
        return True

    def get(self, b, default=None):
        if b not in self:
            return default
        return {k: self.record(b, k) for k in self.keys if self.how[b, self.col[k]]}

    def __getitem__(self, b):
        if b not in self:
            raise KeyError(b)
        return self.get(b)


class _Rows:
    """First adoptions as columns, read back as rows [year, band, technique, cell, steps, route] (review 049)."""

    def __init__(self):
        import array
        self.c = [array.array("q") for _ in range(5)]          # year, band, technique, cell, steps (-1: None)
        self.r = array.array("q")                              # route
        self.names, self.code = [], {}

    def _n(self, v):
        k = self.code.get(v)
        if k is None:
            k = self.code[v] = len(self.names)
            self.names.append(v)
        return k

    def append(self, year, band, t, cell, steps, route):
        for col, v in zip(self.c, (year, band, self._n(t), cell, -1 if steps is None else steps)):
            col.append(int(v))
        self.r.append(self._n(route))

    def __len__(self):
        return len(self.c[0])

    def __getitem__(self, i):
        y, b, t, cell, s = (col[i] for col in self.c)
        return [y, b, self.names[t], cell, None if s < 0 else s, self.names[self.r[i]]]

    def __iter__(self):
        for i in range(len(self)):
            yield self[i]


def transmission(w):
    """One pass over the events, in order, following each band's holding of each technique (Codex review 034,
    finding 6): how it came by it last (invented by its own line, or from others: an adoption names its source),
    and how many transmission steps it lies from an invention (an invention 0; an adoption one more than its
    source's holding at the time). A daughter band takes her mother's records at the split: at the place among the
    events where she was founded, so what her mother learned or lost before it comes with her, and nothing after
    (Codex's rechecks of review 046: a group's split leaves no event, and learning from migrants and losses happen in
    the same tick). For bands from saves without that place, at the start of the tick she was founded in. A loss
    sets the record aside, and a recovery from the people's own written record restores it (review 046, finding 3);
    a technique lost and learned again counts as learned. Returns (holdings now, first adoptions, first inventions).

    The records are arrays (_Holdings) and only the events that change a holding are read, each at its place (Codex
    review 049, finding 3: at year 11,113 every event read was four minutes a pass, and the records about 4 GB as
    dicts). Splits due between two such events come before the second: nothing changes a holding in between, so
    each daughter takes what her mother held at her split, as before."""
    from origins.sim import technology as T
    from gates import evq
    hold = _Holdings(getattr(w, "next_band", 0), T.KEYS)
    first = _Rows()                                  # [year, band, technique, cell, steps, route]
    firsts: dict = {}                                # technique -> (year, cell) of its first invention
    sp = _splits(w)
    by_ev = [x for x in sp if x[0] >= 0]
    by_tick = sorted((x for x in sp if x[0] < 0), key=lambda x: (x[1], x[2]))
    j = k = 0

    def due(i, t):
        """Splits due before event i (at tick t): those placed before it, and older ones of a tick up to t, in the
        order they happened: by tick, an older one (start of its tick) before a placed one of the same tick (Codex's
        third recheck of review 046, finding 1: an old mother's split came after her new daughter's)."""
        nonlocal j, k
        ready = []
        while j < len(by_ev) and by_ev[j][0] <= i:
            ready.append((by_ev[j][1], 1, by_ev[j][0], by_ev[j][2], by_ev[j][3]))
            j += 1
        while k < len(by_tick) and by_tick[k][1] <= t:
            ready.append((by_tick[k][1], 0, -1, by_tick[k][2], by_tick[k][3]))
            k += 1
        for x in sorted(ready):
            hold.copy(x[3], x[4])
    for i in evq.ids(w, TRANS_KINDS).tolist():
        e = w.events[i]
        due(i, e["t"])
        kind = e["kind"]
        if kind == "fission":
            nb_ = e["data"].get("new_band")
            if nb_ is not None:
                hold.copy(int(nb_), e["band"])
            continue
        t = e["data"].get("technique")
        if t is None:
            continue
        b = e["band"]
        if kind == "invention":
            hold.put(b, t, "own", 0)
            firsts.setdefault(t, (e["t"] // 4, e["cell"]))
        elif kind == "technique_adopted":
            src = e["data"].get("source")
            prev = hold.record(int(src), t) if src is not None else None
            steps = prev[1] + 1 if prev is not None and prev[1] is not None else None
            hold.put(b, t, "others", steps)
            if hold.first_time(b, t):
                first.append(e["t"] // 4, b, t, e["cell"], steps, e["data"].get("route"))
        elif kind == "technique_lost":
            hold.lose(b, t)
        elif kind == "technique_recovered":
            hold.recover(b, t)
    due(float("inf"), float("inf"))
    return hold, first, firsts


def extras(w, pr, rec, rng, step=None):
    """The G4a measurements added to a G3 record (docs/G4A_GATE_PLAN.md). `step(what)`, if given, is called after
    each large part (review 049, finding 3)."""
    step = step or (lambda what: None)
    from origins import explain
    from origins.sim import technology as T
    from origins import params as P
    live = w.living_bands()
    ids = [b.id for b in live]
    rec["end_year"] = int(w.year)
    # checks 2, 3, 5: the census panel, and inventions and losses per band and century
    rec["census_fields"] = ["year", "band", "cell", "connected people", "skilled within reach", "mean need of what it "
                            "could invent", "techniques it could invent", "techniques known", "farm share",
                            "alive at the next census"]
    rec["census"] = pr.get("census", [])
    from gates import evq                        # events of a kind, not every event (Codex review 049, finding 3)
    inv, lost = [], []
    for e in evq.of(w, ("invention", "technique_lost")):
        if e["kind"] == "invention":
            inv.append([e["t"] // 4, e["band"], e["data"].get("technique")])
        elif e["kind"] == "technique_lost":
            lost.append([e["t"] // 4, e["band"], e["data"].get("technique"), bool(e["data"].get("practised")),
                         e["data"].get("connected")])
    # the rows stay in the file of detail beside the record; the record keeps what checks 3 and 5 read: inventions
    # and practised losses in each band-century the census covers (Codex review 049, finding 3: 1.5 million losses
    # at year 11,113, kept twice over with the G3 part)
    det = rec.setdefault("_detail", {})
    det["inventions_by_band"] = inv
    det["losses_by_band"] = lost
    rec["census_counts_fields"] = ["year", "band", "inventions in the century", "practised losses in the century"]
    rec["census_counts"] = census_counts(rec["census"], inv, lost)
    # check 4: provenance and transmission steps from the events (finding 6)
    step("inventions and losses")
    hold, first, firsts = transmission(w)
    step(f"transmission ({len(hold.held):,} bands, {len(first):,} first adoptions)")
    share = []
    for b in live:
        known = [T.KEYS[k] for k in np.nonzero(w.tech[b.id] > 0)[0]]
        rec_b = hold.get(b.id, {})
        own = sum(1 for t in known if rec_b.get(t, ["?"])[0] == "own")
        oth = sum(1 for t in known if rec_b.get(t, ["?"])[0] == "others")
        if own + oth:
            share.append([b.id, own + oth, oth])
    rec["learned_share_fields"] = ["band", "techniques known with a recorded acquisition", "came from others"]
    rec["learned_share"] = share
    if len(first) > ADOPTION_ROWS:
        first = [first[i] for i in sorted(rng.choice(len(first), ADOPTION_ROWS, replace=False))]
    rec["first_invention"] = {t: [y, c] for t, (y, c) in firsts.items()}
    rec["first_adoptions_fields"] = ["year", "band", "technique", "cell", "transmission steps from an invention",
                                     "route", "years after first invention"]
    rec["first_adoptions"] = [r + [r[0] - firsts[r[2]][0]] if r[2] in firsts else r + [None] for r in first]
    # check 7: goods per person by cell steps from the source; help between partners against need before it
    if getattr(w, "goods", None) is not None:
        from origins.sim import trade
        sizes = w.band_sizes()
        cells = np.array([b.cell for b in live], dtype=np.int64)      # (empty after extinction: review 046, 2)
        ids = np.asarray(ids, dtype=np.int64)
        allc = np.arange(w.planet.n)
        fall = {}
        for g in ("fine_stone", "salt", "shell"):
            where, _tech = trade.SOURCES[g]
            src = allc[trade._deposit(w, allc, where) & (w.planet.land | w.planet.coast)]
            if not len(src):
                continue
            rec.setdefault("goods_sources", []).append(g)      # the goods check 7 requires (review 046, finding 4)
            d = _steps(w, src)
            per = w.goods[ids, trade.GI[g]] / np.maximum(sizes[ids], 1.0)
            by = {}
            for dd, v in zip(d[cells].tolist(), per.tolist()):
                if dd >= 0:
                    by.setdefault(dd, []).append(v)
            fall[g] = {str(k): [len(v), float(np.mean(v))] for k, v in sorted(by.items())}
        rec["goods_falloff"] = fall
        rec.setdefault("goods_sources", [])
    rec["help_fields"] = ["band-seasons with partners", "of them short before help", "food short before help",
                          "food given to them", "band-seasons helped"]
    rec["help_by_year"] = pr.get("help", {})
    step("goods and help")
    # check 9: every cell ever cropped or hunted, with its land now, its crop factor first and last, years cropped,
    # years irrigated, unbroken cropping by villages, mean hunting pressure and rain
    if getattr(w, "fertility", None) is not None:
        crops, hunt, farm = pr.get("crops", {}), pr.get("hunt", {}), pr.get("farm_years", {})
        cellset = sorted({int(c) for c in crops} | {int(c) for c in hunt} | {b.cell for b in live})
        lived = {b.cell for b in live}
        rain = w.planet.rain
        rec["land_cells_fields"] = ["cell", "lived in now", "fertility", "salt", "slow game", "fast game", "forest",
                                    "crop factor first", "crop factor last", "years cropped", "years irrigated",
                                    "years farmed by villages", "unbroken village years at the end",
                                    "mean hunting pressure", "years hunted", "rain mm"]
        rows = []
        for c in cellset:
            cr = crops.get(str(c), [None, None, 0, 0])
            hu = hunt.get(str(c), [0.0, 0])
            fa = farm.get(str(c), [0, 0])
            rows.append([c, c in lived, round(float(w.fertility[c]), 3), round(float(w.salt[c]), 3),
                         round(float(w.game[c]), 3), round(float(w.game_fast[c]), 3), round(float(w.forest[c]), 3),
                         cr[0], cr[1], cr[2], cr[3], fa[0], fa[1],
                         round(hu[0] / hu[1], 4) if hu[1] else None, hu[1], int(rain[c])])
        rec["land_cells"] = rows
        rec["land_exposure"] = {k: v for k, v in w.counts.items() if k.startswith("land_exp")}
        from origins.sim import minorlog
        rec["land_events"] = {k: evq.count(w, k)
                              for k in ("land_hunger", "land_move", "land_abandoned", "land_game", "land_forest",
                                        "land_soil", "land_salt")}
        rec["land_events"]["land_move"] += minorlog.size(w, "land_move")   # older events and rows (review 039)
    # M1's carried-forward items, re-measured (Ben, 21 November 2026): language pairs across the sea and on the
    # same land (G1 check 5), and the share of deaths from disease after the first village
    from gates import g1
    try:
        rec["g1_language_pairs"] = g1.sample_state(w)["language_pairs"]
    except Exception as ex:                          # noqa: BLE001 (recorded, never silent)
        rec["g1_language_pairs_error"] = repr(ex)
    step("land and language pairs")
    # check 11: sampled cause chains by kind, and which kinds never happened
    from origins.sim import minorlog
    by_kind: dict = {}                                # label -> event ids; the compact log's rows follow them
    for k in set(CHAIN_KINDS.values()):
        ids_k = evq.ids(w, [kind for kind, kk in CHAIN_KINDS.items() if kk == k])
        if len(ids_k):
            by_kind[k] = ids_k.tolist()
    rows_of = {k: [(kind, minorlog.size(w, kind)) for kind in minorlog.KINDS if CHAIN_KINDS.get(kind) == k]
               for k in set(CHAIN_KINDS.values())}    # (Ben, 22 November 2026: millions of rows, not listed one by one)

    def ref_at(k, j):
        evs = by_kind.get(k, [])
        if j < len(evs):
            return {"event": evs[j]}
        j -= len(evs)
        for kind, n in rows_of[k]:
            if j < n:
                return {"log": [kind, j]}
            j -= n
        raise IndexError(j)
    chains = {}
    good = w.__dict__.setdefault("_gate_good", set())
    gaps = w.__dict__.setdefault("_gate_gaps", set())
    for k in sorted(set(CHAIN_KINDS.values())):
        total = len(by_kind.get(k, [])) + sum(n for _, n in rows_of[k])
        pos = range(total) if total <= SAMPLE_CHAINS else sorted(rng.choice(total, SAMPLE_CHAINS, replace=False))
        smp = [ref_at(k, int(j)) for j in pos]
        ok = [explain.resolvable(w, r, good=good, gaps=gaps) for r in smp]
        # resolved chains that pass through a step whose cause is known not to be recorded (a group's split: Codex's
        # second recheck of review 048, finding 1), counted apart so the report can show them
        gap = sum(1 for r, o in zip(smp, ok) if o and explain.has_gap(r, gaps))
        chains[k] = [total, len(smp), int(sum(ok)), int(gap)]
    rec["chains_fields"] = ["events or compact-log rows of this kind", "sampled", "resolved",
                            "resolved through a step whose cause is not recorded (a group's split)"]
    rec["chains"] = chains
    rec["arm"] = pr.get("arm", "")
    rec["arm_params"] = ARMS.get(rec["arm"], {})
    rec["tech_pop_exponent"] = float(P.TECH_POP_EXPONENT)


def finish(w, ws, rs, seconds, pr, tag):
    """The G3 record (built by g3.finish, not written), plus the G4a measurements."""
    t0 = time.time()
    name = f"w{ws} s{rs}{tag}"

    def step(what, t):                     # each part's time and memory, in the log (Codex review 049, finding 3)
        print(f"{name}: record: {what} in {time.time() - t:.0f} s; {_mem_line()}", flush=True)
        return time.time()
    st = [time.time()]

    def part(what):
        st[0] = step(what, st[0])
    from origins.sim import observe
    observe.check_group_owners(w)          # also when no tick ran in this job (Codex's recheck of review 050, 1)
    rec = g3.finish(w, ws, rs, seconds, pr, True, write=False, step=part)
    part("G3 part done")
    extras(w, pr, rec, np.random.default_rng([ws, rs, 41]), step=part)
    part("G4 part done")
    t = st[0]
    rec["record_seconds"] = round(time.time() - t0, 1)        # building the record, before writing (check 13)
    rec["stage_envs"] = pr.get("stage_envs", [])               # the machine of each stage (review 040)
    # written whole under a temporary name, then renamed, its arrays first beside it: a failed write (a full disk)
    # leaves no file that looks finished, and the history keeps its checkpoint (Codex review 049, finding 2)
    st = [t]

    def serialised(what):
        st[0] = step(what, st[0])
    g3.write_record(rec, OUT / f"run_w{ws}_s{rs}{tag}.json", serialised)
    step("written", st[0])
    sizes = sorted(((len(json.dumps(v)), k) for k, v in rec.items()), reverse=True)[:12]
    print(f"{name}: record: largest parts " + ", ".join(f"{k} {n / 2 ** 20:.1f} MiB" for n, k in sizes), flush=True)


def _rss():
    """Peak memory (GB), including pages of mapped files (origins/spill.py), which the system can drop."""
    import resource
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6


def _anon():
    """Memory in use now that the system cannot drop (GB)."""
    try:
        for line in open("/proc/self/status"):
            if line.startswith("RssAnon"):
                return int(line.split()[1]) / 1e6
    except OSError:
        pass
    return 0.0


def _meminfo() -> dict:
    out = {}
    try:
        for line in open("/proc/meminfo"):
            k, v = line.split(":", 1)
            out[k] = int(v.split()[0]) / 1e6          # kB -> GB
    except (OSError, ValueError):
        pass
    return out


def _cgroup_mem() -> dict:
    """This process's memory group (cgroup v2), if it has one with a limit: current use, peak, limit (GB)."""
    try:
        rel = [l.split("::", 1)[1].strip() for l in open("/proc/self/cgroup") if l.startswith("0::")][0]
        base = "/sys/fs/cgroup" + rel
        d = {}
        for k in ("memory.current", "memory.peak", "memory.max"):
            try:
                v = open(f"{base}/{k}").read().strip()
                d[k.split(".")[1]] = None if v == "max" else int(v) / 1e9
            except OSError:
                pass
        return d
    except (OSError, IndexError):
        return {}


def _mem_line() -> str:
    """Memory as the machine sees it (Codex review 045, finding 5): this process's memory that cannot be dropped,
    the machine's available memory, written-but-unsaved file pages (Dirty, Writeback) and mapped files open, and
    the memory group's use and limit where there is one. Any of these can stop a history."""
    from origins import spill
    m = _meminfo()
    parts = [f"{_anon():.2f} GB anon", f"{m.get('MemAvailable', 0):.2f} GB available",
             f"{m.get('Dirty', 0) + m.get('Writeback', 0):.2f} GB dirty", f"{spill.live()[1] / 1e9:.2f} GB mapped"]
    c = _cgroup_mem()
    if c.get("max"):
        parts.append(f"group {c.get('current', 0):.2f}/{c['max']:.2f} GB (peak {c.get('peak') or 0:.2f})")
    return ", ".join(parts)


def _disk_free(ckpt=None):
    """Free disk (GB) on each filesystem a history writes to: its mapped files, temporary files and checkpoint."""
    import shutil
    import tempfile
    from origins import spill
    paths = [("mapped", spill.folder()), ("tmp", tempfile.gettempdir())]
    if ckpt is not None:
        paths.append(("checkpoint", str(ckpt)))
    seen, out = {}, []
    for name, p in paths:
        try:
            dev = os.stat(p).st_dev
            if dev in seen:
                seen[dev].append(name)
                continue
            seen[dev] = [name]
            out.append((seen[dev], shutil.disk_usage(p).free / 1e9))
        except OSError:
            pass
    return ", ".join(f"{'/'.join(n)} {f:.0f} GB free" for n, f in out)


def _same_arithmetic(stages, env, name):
    """A history continues only where the floating-point arithmetic is that of its earlier stages (Codex recheck of
    review 044): a stage on a machine or setting that computes differently would diverge silently, so it stops."""
    for st in stages:
        # the settings that choose the arithmetic must be the same too: the fingerprint samples the arithmetic and can
        # miss a kernel that differs (Codex review 048, finding 2)
        if "numeric" in st and "numeric" in env and st["numeric"] != env["numeric"]:
            raise RuntimeError(f"{name}: this stage's arithmetic settings {env['numeric']} differ from the stage from "
                               f"year {st.get('from_year')} ({st['numeric']}): the history would not replay; not "
                               f"continued")
        if "arith" in st and st["arith"] != env["arith"] and st.get("arith_recipe", 1) == env.get("arith_recipe", 1):
            raise RuntimeError(f"{name}: this stage's arithmetic (fingerprint {env['arith']}, settings "
                               f"{env.get('numeric')}) differs from the stage from year {st.get('from_year')} "
                               f"({st['arith']}, {st.get('numeric')}): the history would not replay; not continued")


# Mappings among the parameters whose order the simulation can feel: GOOD_MATERIAL is walked in order and a later
# good overwrites an earlier one's material column. Every other mapping is read by key, or walked with each key
# acting alone (TECH_STIMULUS), so its order is not part of the model (Codex's sixth recheck of review 048: a
# reordered PLACE_BARE stopped a resume). tests/test_g4.py checks that every mapping walked in the code is listed.
_ORDER_MATTERS = {"GOOD_MATERIAL"}
_ORDER_FREE_WALKS = {"TECH_STIMULUS"}


def _canon(v, ordered=False):
    if isinstance(v, dict):
        items = [(repr(k), _canon(x)) for k, x in v.items()]
        return ["dict", items if ordered else sorted(items)]
    if isinstance(v, (list, tuple)):
        return [type(v).__name__, [_canon(x) for x in v]]
    return repr(v)


def _params_digest():
    """A digest of every model parameter as the run sees it, after the request's overrides (ORIGINS_PARAMS): a
    stage records it, and a checkpoint continues only under the same parameters (Codex's fifth recheck of 048)."""
    import hashlib
    from origins import params as P
    vals = {k: _canon(getattr(P, k), k in _ORDER_MATTERS) for k in sorted(dir(P)) if k.isupper()}
    return hashlib.sha256(json.dumps(vals, sort_keys=True).encode()).hexdigest()[:16]


def _sha256(path):
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def worker(jobs, budget, ckpt: Path, arm: str):
    from origins import engine, params, persist
    from origins.state import World
    g2.apply_overrides()
    params.INSTITUTIONS = True
    for k, v in ARMS.get(arm, {}).items():
        setattr(params, k, v)
    install_observers()
    tag = f"_{arm}" if arm else ""
    t_end = time.time() + budget
    for ws, rs in jobs:
        if (OUT / f"run_w{ws}_s{rs}{tag}.json").exists():
            continue
        cp, meta = ckpt / f"w{ws}_s{rs}{tag}.zip", ckpt / f"w{ws}_s{rs}{tag}.json"
        start = time.time()
        if cp.exists():
            t0 = time.time()
            w = persist.from_file(cp, g2.resume_planet(cp, ws))
            print(f"w{ws} s{rs}{tag}: restored year {w.year} ({cp.stat().st_size / 2 ** 20:.0f} MiB) in "
                  f"{time.time() - t0:.0f} s, {_rss():.2f} GB peak", flush=True)        # sizing (review 037)
            if getattr(w, "load_warning", ""):              # versions or arithmetic differ from the save's own record
                raise RuntimeError(f"w{ws} s{rs}{tag}: {w.load_warning}; not continued (Codex second recheck of "
                                   f"review 044)")
            m = json.loads(meta.read_text())
            if "t" in m and int(m["t"]) != int(w.t):        # a world and probes from different checkpoints (review 036)
                raise RuntimeError(f"checkpoint {cp.name}: world at tick {w.t}, probes at tick {m['t']}")
            # the history the job asked for, not another one under its name (Codex review 047, finding 1)
            who = (int(w.world_seed), int(w.run_seed))
            # the arm in every place it is written: the archive itself (since 3 December 2026), the sidecar and its
            # probe; any that disagrees with the job stops it (Codex's recheck of review 047, finding 1)
            arms = {"archive": getattr(w, "label", None), "sidecar": m.get("arm"), "probe": m["probe"].get("arm")}
            side = (m.get("ws", ws), m.get("rs", rs))
            bad = {k: v for k, v in arms.items() if v is not None and (v or "") != (arm or "")}
            if who != (ws, rs) or (int(side[0]), int(side[1])) != (ws, rs) or bad:
                raise RuntimeError(f"checkpoint {cp.name}: holds planet {who[0]} seed {who[1]} (sidecar: planet "
                                   f"{side[0]} seed {side[1]}; arms {arms}), but the job is planet {ws} seed {rs} "
                                   f"arm '{arm}': not continued")
            if getattr(w, "label", None) is None:
                # an archive from before 3 December 2026: it carries no arm, may hold a polity log cut without its
                # folded lifetimes, and an older arithmetic fingerprint. The gate starts fresh, so such archives are
                # not continued (Codex's rechecks: 046 fourth, 047 second, 048 first)
                raise RuntimeError(f"checkpoint {cp.name}: written before 3 December 2026 (no arm recorded); the "
                                   f"gate continues only checkpoints written by its own code: start the history fresh")
            spent, pr = m["seconds"], m["probe"]
            if not pr.get("stage_envs") or any("arith_recipe" not in st for st in pr["stage_envs"]):
                # written before the fingerprint's recipe was recorded (4 December 2026): a labeled checkpoint from
                # then reads as recipe 1 and would skip the fingerprint comparison although its fingerprint is
                # recipe 2's (Codex's second recheck of review 048, finding 2). The gate starts fresh, so such
                # checkpoints are not continued
                raise RuntimeError(f"checkpoint {cp.name}: its stages do not record the arithmetic fingerprint's "
                                   f"recipe (written before 4 December 2026); the gate continues only checkpoints "
                                   f"written by its own code: start the history fresh")
            saved = w.__dict__.get("_saved_env") or {}
            if "arith_recipe" not in saved or saved.get("arith") != pr["stage_envs"][-1].get("arith"):
                # the archive itself must carry the recipe, and its fingerprint must be the one its sidecar's last
                # stage recorded: a current sidecar beside an archive from before 4 December, or from another run,
                # let the archive skip the comparison (Codex's third recheck of review 048)
                raise RuntimeError(f"checkpoint {cp.name}: the archive (fingerprint {saved.get('arith')}, recipe "
                                   f"{saved.get('arith_recipe')}) does not match its sidecar's last stage "
                                   f"(fingerprint {pr['stage_envs'][-1].get('arith')}); not continued")
            if m.get("archive_sha256") != _sha256(cp):
                # the sidecar names the archive it was written with: matching tick, identity, arm and arithmetic do
                # not show that two files were saved together, and two runs with different parameters can share
                # them (Codex's fourth recheck of review 048)
                raise RuntimeError(f"checkpoint {cp.name}: the sidecar was not written with this archive (sha256 "
                                   f"{m.get('archive_sha256')}, archive {_sha256(cp)}); not continued")
            if pr["stage_envs"][-1].get("params") != _params_digest():
                # the observations and the world were made under the parameters the stage recorded; a resume under
                # other overrides would join two models in one history (Codex's fifth recheck of review 048)
                raise RuntimeError(f"checkpoint {cp.name}: its stages ran under model parameters "
                                   f"{pr['stage_envs'][-1].get('params')}, this job under {_params_digest()} (the "
                                   f"request's params differ, or the code's defaults); not continued")
            pr["arm"] = arm                                  # the job's arm labels the result
        else:
            w = World.new(ws, rs, _planet(ws))
            w.label = arm or ""                              # saved in the archive (recheck of 047, finding 1)
            spent, pr = 0.0, g2.new_probe()
            pr["arm"] = arm
        from gates.g0 import _env
        env = {**_env(), "from_year": int(w.year), "params": _params_digest()}
        _same_arithmetic(pr.get("stage_envs", []), env, f"w{ws} s{rs}{tag}")
        pr.setdefault("stage_envs", []).append(env)       # each stage's machine (review 040)
        _PR["pr"] = pr
        import resource
        while not g3.done(w):
            engine.step(w, 4)
            g2.probe(w, pr)
            census(w, pr)
            if w.year % 500 == 0:
                print(f"w{ws} s{rs}{tag}: year {w.year}, {w.population():,} people, {len(w.events):,} events, "
                      f"{len(w.living_bands()):,} bands living, {w.band_rows.n:,} band rows, "
                      f"{len(getattr(w, 'dz_log', [])):,} disease rows, "
                      f"{len(__import__('origins.sim.farming', fromlist=['x'])._QCACHE):,} cached skill rows, "
                      f"{time.time() - start:.0f} s, "
                      f"peak memory {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6:.2f} GB, "
                      f"{_mem_line()}; disk {_disk_free(ckpt)}", flush=True)
            if w.first_village is not None and "fv_deaths" not in pr:
                pr["fv_deaths"] = {"by_cause": w.accum["deaths_by_cause"].tolist(), "by_age": w.accum["deaths"].tolist()}
            if time.time() > t_end and not g3.done(w):   # a history ending in its last funded year is finished
                # here, not checkpointed (Codex review 046, finding 1: the last stage marked it incomplete)
                g2.save_planet(cp, w.planet)
                tmp, mtmp = cp.with_suffix(".tmp"), meta.with_suffix(".jtmp")
                import gc
                gc.collect()
                t0 = time.time()
                # both new files are written in full before either replaces its old one, and the renames cannot
                # run out of disk: a failure while writing leaves the last pair as it was, and no partial file
                # (Codex review 047, finding 2: the archive was replaced before its sidecar was written)
                try:
                    persist.to_file(w, tmp, fast=True)
                    mtmp.write_text(json.dumps({"t": int(w.t), "seconds": spent + time.time() - start, "year": w.year,
                                                "ws": ws, "rs": rs, "arm": arm or "", "probe": pr,
                                                "archive_sha256": _sha256(tmp)}))   # the pair (048, fourth recheck)
                except BaseException:
                    for x in (tmp, mtmp):
                        x.unlink(missing_ok=True)
                    raise
                tmp.replace(cp)
                mtmp.replace(meta)
                print(f"w{ws} s{rs}{tag}: saved {cp.stat().st_size / 2 ** 20:.0f} MiB in {time.time() - t0:.0f} s, "
                      f"{_rss():.2f} GB peak", flush=True)
                print(f"w{ws} s{rs}{tag}: checkpoint at year {w.year}", flush=True)
                return
        t0 = time.time()
        finish(w, ws, rs, spent + time.time() - start, pr, tag)
        f = OUT / f"run_w{ws}_s{rs}{tag}.json"
        print(f"w{ws} s{rs}{tag}: record {f.stat().st_size / 2 ** 20:.0f} MiB built in {time.time() - t0:.0f} s, "
              f"{_rss():.2f} GB peak", flush=True)
        _PR["pr"] = None
        print(f"w{ws} s{rs}{tag}: completed at year {w.year} in {spent + time.time() - start:.0f} s", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["run", "report"])
    ap.add_argument("--jobs", default="")
    ap.add_argument("--years", type=int, default=g3.MAX_YEARS)
    ap.add_argument("--budget", type=float, default=20000)
    ap.add_argument("--ckpt", default=str(ROOT / "gates" / "ckpt_g4"))
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--arm", default="", choices=[""] + sorted(ARMS))
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if a.what == "report":
        from gates.g4_report import report, INCOMPLETE
        if os.environ.get("ORIGINS_MEMGUARD"):       # memory and place every minute, on stderr (gates/report_job.sh)
            from gates import memguard
            memguard.start("report", every=60, stream=sys.stderr)
        t0 = time.time()
        print(report(OUT))
        if os.environ.get("ORIGINS_MEMGUARD"):
            print(f"report in {time.time() - t0:.0f} s; peak {memguard.peak():.2f} GB anon", file=sys.stderr)
        if INCOMPLETE["flag"]:
            sys.exit(3)                 # published, but the workflow marks the run failed (Codex review 037)
        return
    ck = Path(a.ckpt)
    ck.mkdir(parents=True, exist_ok=True)
    jobs = [tuple(int(x) for x in j.split(":")) for j in a.jobs.split(",")]
    worker(jobs, a.budget, ck, a.arm)


if __name__ == "__main__":
    main()
