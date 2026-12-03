"""Leaders, polities, institutions and break-up (M3, behaviour 5).

A polity is a set of settlements under one leader: a seat and the villages that
pay it tribute. Villages join through alliance (drawn by a leader's standing,
more readily between close peoples) and through fission (a daughter village
stays in its mother's polity); conquest comes with conflict (M3 step 5). Every
member is attached through another settlement: the seat itself, or a member
that acts as its sub-leader. The depth of that tree is the number of levels of
rule above the village, and from it the tier is measured (never assigned):
simple chiefdom (one level), complex chiefdom (two), state (three or more,
with officials over districts).

Holding settlements costs effort, the polity's load: more members, farther
from the seat, more different in language and customs. Institutions raise the
capacity to bear it; each needs specialists at the seat, who live from its
surplus (tribute included). Members secede with a chance that rises with
overload and stress (a failed harvest at the seat, a contested succession,
hunger at home). Collapse and recovery are measured, not rolled.

reads: bands (store, size, farm share, margin, cell), customs, languages, people (role, alive), specialists
writes: polities, polity_of, polity_via (per band), band stores (tribute moved, not created), events, logs
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .. import params as P

INSTITUTIONS = ["council of village heads", "tribute collectors", "law and judges",
                "warriors kept by the leader", "officials over districts"]
COUNCIL, COLLECTORS, LAW, WARRIORS, OFFICIALS = range(5)
TIERS = ["autonomous", "simple chiefdom", "complex chiefdom", "state"]


@dataclass(slots=True)
class Polity:
    id: int
    seat: int
    founded: int
    name: str
    alive: bool = True
    ended: int = -1
    leader: int = -1             # the seat's leader (a person), or -1 where the seat is a folded group
    parent: int = -1             # the polity it broke away from
    inst: list = field(default_factory=lambda: [0] * len(INSTITUTIONS))
    tier: int = 0
    load: float = 0.0
    cap: float = 0.0
    contested_until: int = -1    # tick until which a contested succession weakens it
    defeated_until: int = -1     # tick until which a lost war weakens it
    led_since: int = -1          # when the present leader took over
    peak_people: int = 0
    founding_event: int = -1
    notable_until: int = -1      # tick until which its seat is kept individual after being a chiefdom or state's seat


def init(w):
    w.polities = {}
    w.next_polity = 0
    w.polity_of = np.full(64, -1, dtype=np.int32)
    w.polity_via = np.full(64, -1, dtype=np.int32)
    w.polity_log = PolityLog()   # every 10 years: [year, polity, settlements, people, depth, load, capacity, institutions, tier, seat cell,
                                 #  languages spoken, settlements once conquered]
    w.sec_stats = {}             # overload bin -> [member-years, secessions]
    w.polity_firsts = {}         # tier name -> event id of the first polity to reach it


def ensure(w, band_id: int, parent: int):
    if band_id >= len(w.polity_of):
        cap = len(w.polity_of)
        while cap <= band_id:
            cap *= 2
        for k in ("polity_of", "polity_via"):
            a = np.full(cap, -1, dtype=np.int32)
            old = getattr(w, k)
            a[:len(old)] = old
            setattr(w, k, a)
    pid = int(w.polity_of[parent]) if parent >= 0 else -1
    p = w.polities.get(pid) if pid >= 0 else None
    u = 0.0
    if p is not None and p.alive:
        depth = depth_of(w, parent, p.seat) + 1          # (the seat is depth 0, so a daughter of the seat is 1: Codex, review 003)
        # the daughter is not registered yet: weigh her as her mother's place and people (not as a conquest)
        u, _, _ = unit_load(w, p, w.bands[p.seat], w.bands[parent], P.VILLAGE_FISSION_SIZE / 2, depth, conquest=False)
    if p is not None and p.alive and p.load + u <= p.cap:
        w.polity_of[band_id] = pid                        # a daughter settlement stays in its mother's polity ...
        w.polity_via[band_id] = parent                    # attached through her
        p.load += u                                       # (counted at once, so several daughters in a year cannot overshoot)
    # ... unless the polity already holds more than it can bear: then the new settlement goes its own way
    else:
        w.polity_of[band_id] = -1
        w.polity_via[band_id] = -1


# ------------------------------------------------------------------ helpers
def _cells_apart(w, a: int, b: int) -> float:
    g = w.planet.grid
    cosang = float(np.clip(g.xyz[a] @ g.xyz[b], -1, 1))
    spacing = np.sqrt(g.cell_area_km2) / g.radius_km           # one cell in radians, roughly
    return float(np.arccos(cosang) / spacing)


def cultural_distance(w, a, b) -> float:
    """0 identical, 1 completely different: half customs, half language (shared word roots)."""
    from . import customs, language
    d = customs.distance(w, a.id, b.id)
    if a.language != b.language:
        cache = getattr(w, "_roots_cache", None)
        if cache is None or cache[0] != w.year:
            cache = w._roots_cache = (w.year, {})
        key = (min(a.language, b.language), max(a.language, b.language))
        sr = cache[1].get(key)
        if sr is None:
            sr = cache[1][key] = language.shared_roots(w.languages[a.language], w.languages[b.language])
        d = 0.5 * d + 0.5 * (1 - sr)
    else:
        d = 0.5 * d
    return d


def _surplus(b, size):
    from .surplus import ANNUAL
    return max(0.0, b.store - P.SURPLUS_RESERVE * size * ANNUAL)


def _living_ids(w):
    """The living bands and their ids, in living_bands() order (cached with the list itself)."""
    lb = w.living_bands()
    c = getattr(w, "_living_ids", None)
    if c is None or c[0] is not lb or len(c[1]) != len(lb):
        c = w._living_ids = (lb, np.fromiter((b.id for b in lb), dtype=np.int64, count=len(lb)))
    return c


def members_of(w, pid) -> list:
    lb, ids = _living_ids(w)
    return [lb[i] for i in np.nonzero(w.polity_of[ids] == pid)[0].tolist()]


def depth_of(w, i, seat) -> int:
    """Levels of rule between one settlement and its polity's seat, following polity_via up the chain.
    (_depths needs the whole membership: given one settlement it treats that settlement's leader as the seat.
    Found by Codex, review 002.)"""
    pid = int(w.polity_of[i]) if i < len(w.polity_of) else -1
    d, j = 0, int(i)
    while j != seat and d <= len(w.polity_of):
        k = int(w.polity_via[j]) if j < len(w.polity_via) else -1
        d += 1
        if k < 0 or k == j or int(w.polity_of[k]) != pid:
            break                 # the chain ends: answering to the seat directly
        j = k
    return d


def _depths(w, mem_ids, seat):
    """Levels of rule between each member and the seat (seat 0, direct members 1, ...)."""
    via = {i: int(w.polity_via[i]) for i in mem_ids}
    depth = {seat: 0}
    for i in mem_ids:
        chain, j = [], i
        while j not in depth and len(chain) <= len(mem_ids):
            chain.append(j)
            j = via.get(j, seat)
            if j < 0 or (j not in via and j != seat):
                j = seat
        d = depth.get(j, 0)
        for k in reversed(chain):
            d += 1
            depth[k] = d
    return depth


def levels_of_rule(w, mem_ids, seat) -> int:
    """Levels of rule above the village: the seat is one level if at least two settlements answer to it; each
    settlement through which at least two others answer (a district head) adds a level below it. A chain of
    daughter villages, each attached through its mother, is not a hierarchy and adds nothing."""
    kids: dict[int, list] = {}
    for i in mem_ids:
        if i == seat:
            continue
        v = int(w.polity_via[i])
        kids.setdefault(v if v >= 0 else seat, []).append(i)

    def lv(node, guard=0) -> int:
        ch = kids.get(node, [])
        below = max((lv(c, guard + 1) for c in ch), default=0) if guard < 64 else 0
        return below + (1 if len(ch) >= 2 else 0)
    return lv(seat)


def _neighbour_has(w, p, k, cache):
    """A polity seated within reach (three rings) that has institution k, to learn it from; or None."""
    from .language import ring2
    nb = w.planet.grid.neighbours
    seat_cell = w.bands[p.seat].cell
    near = set(int(c) for c in ring2(w)[seat_cell])
    near |= {int(x) for c in list(near) for x in nb[c] if x >= 0}
    for c in near:
        for q in cache["seats"].get(c, ()):
            if q.id != p.id and q.alive and q.inst[k]:
                return q.id
    return None


def max_depth(p) -> int:
    """How many levels of rule a polity's institutions can support."""
    return 1 + p.inst[COLLECTORS] + 2 * p.inst[OFFICIALS]


def staff_needed(p, n_members) -> float:
    return sum(P.INSTITUTION_STAFF[k] * np.sqrt(max(n_members, 1)) for k in range(len(INSTITUTIONS)) if p.inst[k])


def unit_load(w, p, seat, b, size, depth, conquest=True) -> tuple:
    """The load one member settlement puts on its polity's seat, with its distance and cultural distance.

    What each institution does (M3 specification, section 4): a council lightens every member's load, tribute
    collectors halve the cost of distance, warriors kept by the leader halve the extra weight of recent conquests;
    capacity comes from all of them (see capacity()). A settlement ruled through a district head weighs less
    (DELEGATED_LOAD), but only at levels of rule the polity's institutions support (max_depth): without them,
    a chain of settlements is ruled as if each answered to the seat directly.
    """
    d = _cells_apart(w, seat.cell, b.cell)
    cd = cultural_distance(w, seat, b)
    dist = d / P.LOAD_DISTANCE * (0.5 if p.inst[COLLECTORS] else 1.0)
    u = np.sqrt(max(size, 1) / 150.0) * (1 + dist) * (1 + P.LOAD_CULTURE * cd)
    u *= P.COUNCIL_LOAD if p.inst[COUNCIL] else 1.0
    if 2 <= depth <= max_depth(p):
        u *= P.DELEGATED_LOAD
    ca = int(w.conquered_at[b.id]) if conquest and hasattr(w, "conquered_at") and b.id < len(w.conquered_at) else -1
    if ca >= 0 and w.t - ca < P.CONQUEST_MEMORY * P.TICKS_PER_YEAR:
        u *= 1 + P.CONQUEST_LOAD * (0.5 if p.inst[WARRIORS] else 1.0) * (1 - (w.t - ca) / (P.CONQUEST_MEMORY * P.TICKS_PER_YEAR))
    return float(u), d, cd


def capacity(p, w=None) -> float:
    c = P.POLITY_CAPACITY * (1 + sum(P.INSTITUTION_GAIN[k] for k in range(len(INSTITUTIONS)) if p.inst[k] and k != OFFICIALS))
    c *= P.OFFICIALS_MULTIPLIER if p.inst[OFFICIALS] else 1.0
    if w is not None:
        from . import technology
        c *= technology.capacity_multiplier(w, p.seat)      # tallies and writing at the seat (M4a)
    return c


def tier_of(p, depth, n_settlements) -> int:
    if n_settlements < 3:
        return 0
    if depth >= 3 and p.inst[OFFICIALS]:
        return 3
    return 2 if depth >= 2 else 1


def _name(w, seat) -> str:
    """Named after its first leader, or after the local people where the seat is a folded group."""
    if seat.mode == "individual" and seat.leader >= 0:
        return f"the polity of {w.people.name(seat.leader)}"
    base = w.band_name(seat).removesuffix(" (daughter group)")
    if base.lower().startswith("band of "):
        base = base[8:]
    return f"the polity of the {base[:1].upper() + base[1:]} people"


def _new_polity(w, seat, causes, parent=-1, why="") -> Polity:
    pid = w.next_polity
    w.next_polity += 1
    p = Polity(pid, seat.id, w.t, _name(w, seat), parent=parent)
    p.led_since = w.t
    p.cap = capacity(p, w)
    p.leader = seat.leader if seat.mode == "individual" and seat.leader >= 0 and w.people.alive[seat.leader] \
        and int(w.people.band[seat.leader]) == seat.id else _successor(w, seat, -1, 2)[0]
    w.polities[pid] = p
    w.polity_of[seat.id] = pid
    w.polity_via[seat.id] = -1
    p.founding_event = w.event("polity_founded", cell=seat.cell, band=seat.id, causes=causes, polity=pid,
                               why=why, parent=parent)
    return p


def _end_polity(w, p, why, causes):
    p.alive = False
    p.ended = w.t
    from . import traders as _traders
    _traders.polity_ended(w, p)                       # the ruler's store passes to the seat (trade stage 4b)
    for b in members_of(w, p.id):
        w.polity_of[b.id] = -1
        w.polity_via[b.id] = -1
    w.event("polity_ended", cell=w.bands[p.seat].cell, band=p.seat, causes=causes, polity=p.id, why=why)


def _successor(w, seat, old, rule):
    """(new leader, number of rival claimants) by the succession custom: the eldest son, the eldest son of a
    sister, or the council's choice (the head of the richest household); any adult man of the seat if none."""
    if seat.mode != "individual":
        return -1, 0
    p = w.people
    mem = w.members(seat.id)
    if not len(mem):
        return -1, 0
    ages = w.ages(mem)
    adult = mem[(ages >= 20) & (ages < 60)]          # an heir in the prime of life where there is one
    if not len(adult):
        adult = mem[ages >= 18]
    if not len(adult):
        return -1, 0
    cands = np.zeros(0, dtype=np.int64)
    if old >= 0 and rule == 0:
        cands = adult[(p.father[adult] == old) & (p.sex[adult] == 1)]
    elif old >= 0 and rule == 1:
        m = int(p.mother[old])
        if m >= 0:
            sisters = np.nonzero((p.mother[:p.n] == m) & (p.sex[:p.n] == 0))[0] if p.n < 3_000_000 else []
            cands = adult[np.isin(p.mother[adult], sisters) & (p.sex[adult] == 1)]
    elif old >= 0 and rule == 3:
        cands = adult[(p.mother[adult] == old) & (p.sex[adult] == 0)] if p.sex[old] == 0 else \
            adult[(p.father[adult] == old) & (p.sex[adult] == 0)]
    from . import customs
    voice = int(w.customs[seat.id, customs.HOUSEHOLD_VOICE])

    def speaker(i):
        """Who speaks for person i's household, by the seat's custom: the man, the woman, or the elder."""
        j = int(p.partner[i])
        if j < 0 or not p.alive[j]:
            return int(i)
        man, woman = (i, j) if p.sex[i] == 1 else (j, i)
        if voice == 0:
            return int(man)
        if voice == 1:
            return int(woman)
        return int(i if p.birth[i] <= p.birth[j] else j)

    if len(cands) == 0:
        heads = adult[p.wealth[adult] > 0]
        if len(heads):
            best = heads[np.argsort(-p.wealth[heads])]
            rich = float(p.wealth[best[0]])
            rivals = int((p.wealth[best[1:]] >= 0.7 * rich).sum())
            return speaker(int(best[0])), rivals      # the council chooses the richest household's speaker
        pool = adult if voice == 2 else (adult[p.sex[adult] == (1 if voice == 0 else 0)] if
                                         (p.sex[adult] == (1 if voice == 0 else 0)).any() else adult)
        return int(pool[np.argmin(p.birth[pool])]), 0      # the eldest of those who speak for households
    order = cands[np.argsort(p.birth[cands])]
    return int(order[0]), len(order) - 1


def _leader(w, seat) -> int:
    if seat.mode != "individual":
        return -1
    mem = w.members(seat.id)
    lead = mem[w.people.role[mem] == 1] if len(mem) else mem
    return int(lead[0]) if len(lead) else -1


# ------------------------------------------------------------------ yearly
def yearly(w):
    if not P.POLITIES:
        return
    from . import customs
    rng = w.rng["polity"]
    live = w.living_bands()
    if not live:
        return
    ids, pos = w.live_index()
    sizes = w.live_sizes()
    size_of = dict(zip(ids.tolist(), sizes.tolist()))
    village = (w.farm_share[ids] >= 0.5).tolist()
    is_village = dict(zip(ids.tolist(), village))

    # --- seats that ended: the largest member takes over, or the polity dissolves
    by_polity: dict[int, list] = {}
    for b in live:
        pid = int(w.polity_of[b.id])
        if pid >= 0:
            by_polity.setdefault(pid, []).append(b)
    for pid, p in list(w.polities.items()):
        if not p.alive:
            continue
        mem = by_polity.get(pid, [])
        seat = w.bands[p.seat]
        if not seat.alive:
            others = [b for b in mem if b.id != p.seat]
            if not others:
                _end_polity(w, p, "its seat is gone and no settlement remains", [{"note": f"{w.band_name(seat)} ended"}])
                continue
            new = max(others, key=lambda b: (size_of.get(b.id, 0), -b.id))
            old_seat = p.seat
            p.seat = new.id
            w.polity_via[new.id] = -1
            for b in others:
                if int(w.polity_via[b.id]) == old_seat:
                    w.polity_via[b.id] = new.id
            w.event("seat_moved", cell=new.cell, band=new.id, polity=pid,
                    causes=[{"note": f"{w.band_name(seat)}, the seat, ended; {w.band_name(new)} is the largest settlement"}])
        # members attached through a settlement that left or ended are attached to the seat
        member_ids = {b.id for b in mem}
        for b in mem:
            v = int(w.polity_via[b.id])
            if b.id != p.seat and (v < 0 or v not in member_ids):
                w.polity_via[b.id] = p.seat

    # --- succession: a leader holds the place until death; then it passes by the seat's custom
    p_ = w.people
    for p in w.polities.values():
        if not p.alive:
            continue
        seat = w.bands[p.seat]
        if p.leader >= 0 and p_.alive[p.leader] and int(p_.band[p.leader]) == seat.id:
            continue
        old = p.leader
        died = old >= 0 and not p_.alive[old] and p_.death[old] >= 0
        rule = int(w.customs[seat.id, customs.SUCCESSION])
        new, rivals = _successor(w, seat, old, rule)
        p.leader = new
        p.led_since = w.t
        if died and new >= 0:
            contested = rivals > 0 and rng.random() < P.CONTESTED_SUCCESSION[rule]
            if contested:
                p.contested_until = w.t + P.CONTEST_YEARS * P.TICKS_PER_YEAR
            w.event("succession", cell=seat.cell, band=seat.id, person=new, polity=p.id,
                    causes=[{"death": int(old)}, {"note": f"succession {customs.CUSTOMS['succession'][rule]}"
                                                          + (f"; {rivals} rival claimants" if rivals else "")}],
                    contested=bool(contested))

    # --- tribute: members send a share of their surplus to the seat (sub-leaders keep part of what passes)
    by_polity = {}
    for b in live:
        pid = int(w.polity_of[b.id])
        if pid >= 0 and w.polities[pid].alive:
            by_polity.setdefault(pid, []).append(b)
    for pid, mem in by_polity.items():
        p = w.polities[pid]
        seat = w.bands[p.seat]
        for b in mem:
            if b.id == p.seat:
                continue
            give = P.TRIBUTE_SHARE * _surplus(b, size_of.get(b.id, 0))
            if give <= 0:
                continue
            b.store -= give
            via = int(w.polity_via[b.id])
            if via != p.seat and via >= 0 and w.bands[via].alive and int(w.polity_of[via]) == pid:
                keep = P.SUB_LEADER_KEEP * give
                w.bands[via].store += keep
                give -= keep
            seat.store += give

    # --- flight (circumscription; Carneiro 1970): a member village under a polity's burden may leave and resettle
    # open land within reach. Where land is full or barren all round, it cannot, and must stay or secede in place.
    if P.FLIGHT_RATE > 0:
        _flight(w, rng, by_polity, size_of)

    # --- load, capacity, institutions, tier; secessions
    r2_cache = {"seats": {}}
    for q in w.polities.values():
        if q.alive:
            r2_cache["seats"].setdefault(w.bands[q.seat].cell, []).append(q)
    for pid, mem in by_polity.items():
        p = w.polities[pid]
        seat = w.bands[p.seat]
        mem_ids = [b.id for b in mem]
        depth = _depths(w, mem_ids, p.seat)
        load = 0.0
        unit = {}
        for b in mem:
            if b.id == p.seat:
                continue
            u, d, cd = unit_load(w, p, seat, b, size_of.get(b.id, 0), depth.get(b.id, 1))
            unit[b.id] = (u, d, cd)
            load += u
        p.load = load
        p.cap = capacity(p, w)
        n = len(mem)
        staff = float(w.spec[p.seat])
        # institutions: add one when the load presses on capacity and the seat's specialists can staff it;
        # drop the last when they no longer can
        if staff < staff_needed(p, n) and any(p.inst):
            k = max(i for i in range(len(INSTITUTIONS)) if p.inst[i])
            p.inst[k] = 0
            w.event("institution_lost", cell=seat.cell, band=seat.id, polity=pid, institution=INSTITUTIONS[k],
                    causes=[{"note": f"{p.name} could keep {staff:.0f} specialists; its institutions needed "
                                     f"{staff_needed(p, n) + 0:.0f}"}])
            p.cap = capacity(p, w)
        elif P.INSTITUTIONS and load > P.INSTITUTION_PRESSURE * p.cap:
            # an institution is a new way of doing things: under pressure, a polity finds one only now and then,
            # much sooner where a neighbouring polity already has it to copy
            order = [COUNCIL, COLLECTORS, LAW, WARRIORS, OFFICIALS]
            for k in order:
                if p.inst[k] or (k == OFFICIALS and not (p.inst[COLLECTORS] and p.inst[LAW])):
                    continue
                example = _neighbour_has(w, p, k, r2_cache)
                if rng.random() >= P.INSTITUTION_INVENT * (P.INSTITUTION_COPY if example is not None else 1.0):
                    break
                p.inst[k] = 1
                if staff >= staff_needed(p, n):
                    w.event("institution_founded", cell=seat.cell, band=seat.id, polity=pid,
                            institution=INSTITUTIONS[k],
                            causes=[{"event": p.founding_event}] + ([{"note": f"copied from {w.polities[example].name}"}, {"event": w.polities[example].founding_event}]
                                                                     if example is not None else []) + [
                                    {"note": f"{p.name} held {n} settlements: load {load:.1f} against capacity "
                                             f"{p.cap:.1f}; {staff:.0f} specialists at the seat could staff it"}])
                    p.cap = capacity(p, w)
                else:
                    p.inst[k] = 0
                break
        dmax = levels_of_rule(w, mem_ids, p.seat)
        p.tier = tier_of(p, dmax, n)
        if p.tier >= 1:
            p.notable_until = w.t + P.NOTABLE_MEMORY * P.TICKS_PER_YEAR
        people = int(sum(size_of.get(i, 0) for i in mem_ids))
        p.peak_people = max(p.peak_people, people)
        if p.tier >= 1:
            name = TIERS[p.tier]
            if name not in w.polity_firsts:
                w.polity_firsts[name] = w.event("first_" + name.replace(" ", "_"), cell=seat.cell, band=seat.id,
                                                polity=pid, causes=[{"event": p.founding_event},
                                                                    {"note": f"{p.name}: {n} settlements, "
                                                                             f"{dmax} levels of rule"}])
        if w.year % 10 == 0:
            langs = len({b.language for b in mem})
            conq = sum(1 for b in mem if hasattr(w, "conquered_at") and w.conquered_at[b.id] >= 0)
            w.polity_log.append([w.year, pid, n, people, dmax, round(load, 2), round(p.cap, 2),
                                 int(sum(1 << k for k in range(len(INSTITUTIONS)) if p.inst[k])), p.tier, int(seat.cell),
                                 langs, conq])
        # secessions
        over = max(0.0, load / max(p.cap, 1e-9) - 1)
        stress = 0.0
        notes = []
        if seat.margin < 1.0:
            stress += 1.0
            notes.append(f"a poor harvest at the seat (food {seat.margin:.0%} of needs)")
        if p.contested_until > w.t:
            stress += 1.0
            notes.append("a contested succession")
        if p.defeated_until > w.t:
            stress += 1.0
            notes.append("a lost war")
        law = 1 - P.LAW_CALM * p.inst[LAW]
        bin_ = min(int(over * 4), 12)
        st = w.sec_stats.setdefault(bin_, [0, 0])
        gone = set()
        for b in mem:
            if b.id == p.seat or b.id in gone:
                continue
            u, d, cd = unit[b.id]
            st[0] += 1
            own = 0.5 if b.last_ratio < 0.9 else 0.0
            h = (P.SECESSION_BASE + P.SECESSION_OVERLOAD * over + P.SECESSION_STRESS * (stress + own)) * law
            h *= (1 + d / P.LOAD_DISTANCE) * (1 + cd)
            if rng.random() < min(h, 0.9):
                st[1] += 1
                sub = [x for x in mem_ids if x not in gone and _under(w, x, b.id, p.seat)]
                gone.update(sub)
                causes = [{"event": p.founding_event},
                          {"note": f"{w.band_name(b)} left {p.name}: load {load:.1f} against capacity "
                                   f"{p.cap:.1f}" + (f"; {', '.join(notes)}" if notes else "")
                                   + ("; hunger at home" if own else "")}]
                for x in sub:
                    w.polity_of[x] = -1
                    w.polity_via[x] = -1
                eid = w.event("secession", cell=b.cell, band=b.id, polity=pid, causes=causes, took=len(sub),
                              overload=round(over, 3), stress=round(stress + own, 2))
                if len(sub) >= 2:
                    np_ = _new_polity(w, b, [{"event": eid}], parent=pid, why="secession")
                    for x in sub:
                        if x != b.id:
                            w.polity_of[x] = np_.id
        if len(gone) and len(mem) - len(gone) < 2:
            rest = [b for b in mem if b.id not in gone]
            _end_polity(w, p, "too few settlements remain", [{"note": f"{len(gone)} settlements left {p.name}"}])
            for b in rest:
                w.polity_of[b.id] = -1

    # --- alliance: autonomous villages join a leader of greater standing nearby
    from .language import ring2
    r2 = ring2(w)
    by_cell: dict[int, list] = {}
    for b in live:
        if is_village.get(b.id):
            by_cell.setdefault(b.cell, []).append(b)
    standing = {}
    for b in live:
        if is_village.get(b.id):
            standing[b.id] = _surplus(b, size_of.get(b.id, 0)) / 365.0 + float(w.spec[b.id])
    for b in live:
        if not is_village.get(b.id) or w.polity_of[b.id] >= 0:
            continue
        if rng.random() >= P.ALLIANCE_RATE:
            continue
        own = standing.get(b.id, 0.0)
        best, best_a = None, 0.0
        for c in r2[b.cell]:
            for t in by_cell.get(int(c), ()):
                if t.id == b.id or not t.alive:
                    continue
                pid = int(w.polity_of[t.id])
                if pid >= 0:
                    p = w.polities[pid]
                    if not p.alive:
                        continue
                    head = w.bands[p.seat]
                    s = standing.get(head.id, 0.0) + 0.25 * p.load
                    depth_here = 1 if t.id == p.seat else depth_of(w, t.id, p.seat) + 1
                    if depth_here > max_depth(p):
                        continue
                    if p.load + unit_load(w, p, head, b, size_of.get(b.id, 0), depth_here)[0] > p.cap:
                        continue                  # (until 12 Nov 2026: joined while load was under 1.2 x capacity)
                else:
                    head = t
                    s = standing.get(t.id, 0.0)
                a = np.clip((s - own) / max(own + 1.0, 1.0), 0, 3) / 3 * (1 - cultural_distance(w, head, b))
                if a > best_a:
                    best, best_a = t, a
        if best is None or rng.random() >= best_a:
            continue
        pid = int(w.polity_of[best.id])
        why = (f"{w.band_name(b)} (surplus {own:.1f} person-years) accepted the leadership of "
               f"{w.band_name(best if pid < 0 else w.bands[w.polities[pid].seat])}")
        if pid < 0:
            p = _new_polity(w, best, [{"note": why}], why="alliance")
            pid = p.id
        w.polity_of[b.id] = pid
        w.polity_via[b.id] = best.id
        q = w.polities[pid]
        q.load += unit_load(w, q, w.bands[q.seat], b, size_of.get(b.id, 0),
                            1 if best.id == q.seat else depth_of(w, best.id, q.seat) + 1)[0]
        if q.cap <= 0:
            q.cap = capacity(q, w)
        w.event("polity_joined", cell=b.cell, band=b.id, polity=pid, causes=[{"note": why}],
                through=best.id)

    # --- notables stay individual: the seats of chiefdoms and states are followed person by person (their
    # leaders, heirs and households), even where the world has folded its people into groups
    if P.NOTABLE_SEATS:
        from . import groups
        seats = sorted((p for p in w.polities.values() if p.alive and p.tier >= 1), key=lambda p: -p.load)
        for p in seats[:P.NOTABLE_SEATS]:
            seat = w.bands[p.seat]
            if seat.alive and seat.mode == "group" and seat.group >= 0:
                ids = groups.unfold(w, seat)
                w.event("unfold", cell=seat.cell, band=seat.id, polity=p.id, people=int(len(ids)),
                        causes=[{"event": p.founding_event},
                                {"note": f"{w.band_name(seat)} is the seat of {p.name} ({TIERS[p.tier]}): its people are "
                                         f"followed one by one from now; their earlier lives were not recorded"}])
                p.leader, _ = _successor(w, seat, -1, 2)
                p.led_since = w.t
    del w.polity_log[:-PolityLog.LIMIT]    # whole histories (until 12 Nov 2026 only the last 40,000 rows)


def _flight(w, rng, by_polity, size_of):
    """Members under a polity's rule leave and resettle open land nearby (Carneiro 1970: where people can move
    away from a ruler, they do; states form where they are hemmed in).

    Each year a member village (not the seat) takes flight with chance FLIGHT_RATE x (1 + its hunger + the
    polity's overload), if a cell within two rings, outside every polity, offers its crops or herds at least
    FLIGHT_LAND of what it has now, with farming people below FLIGHT_OPEN of that cell's capacity."""
    from . import farming
    from .language import ring2
    wild, suit = farming.land_tables(w)
    r2 = ring2(w)
    farmers: dict = {}
    held: dict = {}
    for b in w.living_bands():
        if w.farm_share[b.id] >= P.PROPERTY_SHARE:
            farmers[b.cell] = farmers.get(b.cell, 0.0) + float(size_of.get(b.id, 0))
        if int(w.polity_of[b.id]) >= 0:
            held[b.cell] = held.get(b.cell, 0) + 1      # members per cell, kept current as villages leave
    for pid, mem in by_polity.items():
        p = w.polities[pid]
        over = max(0.0, p.load / max(p.cap, 1e-9) - 1.0)
        stay = []
        for b in mem:
            if b.id == p.seat or w.farm_share[b.id] < 0.5:
                stay.append(b)
                continue
            hunger = 1.0 if b.last_ratio < 0.9 else 0.0
            if rng.random() >= min(0.5, P.FLIGHT_RATE * (1 + hunger + over)):
                stay.append(b)
                continue
            sk = w.skill[b.id]
            def value(c):
                usable = (sk >= 3) | wild[c]
                return float(np.max(np.where(usable, farming.quality(sk) * suit[c], 0.0)))
            here = value(b.cell)
            best, best_room = None, 0.0
            for c in r2[b.cell]:
                c = int(c)
                if c == b.cell or c < 0 or not w.planet.land[c] or c in held:
                    continue
                v = value(c)
                cap = v * P.FARM_CAPACITY
                if v < P.FLIGHT_LAND * here or cap <= 0:
                    continue
                if farmers.get(c, 0.0) >= P.FLIGHT_OPEN * cap:
                    continue
                room = cap - farmers.get(c, 0.0)
                if room > best_room:
                    best, best_room = c, room
            if best is None:
                w.flight_blocked = getattr(w, "flight_blocked", 0) + 1     # (diagnosis: hemmed in)
                stay.append(b)
                continue
            src = b.cell
            n = float(size_of.get(b.id, 0))
            farmers[src] = farmers.get(src, 0.0) - n
            farmers[best] = farmers.get(best, 0.0) + n
            held[src] -= 1                                # (until 13 Nov 2026 a vacated cell stayed "held" for the
            if held[src] <= 0:                            # rest of the year: found by Codex, review 005)
                del held[src]
            b.cell = best
            b.trail = (b.trail + [(w.t, best)])[-40:]
            b.last_move = f"left the rule of {p.name} for open land"
            w.reveal_pending.add(b.id)
            for x in np.nonzero(w.polity_via == b.id)[0].tolist():
                w.polity_via[x] = p.seat               # settlements that answered through it now answer the seat
            w.polity_of[b.id] = -1
            w.polity_via[b.id] = -1
            why = (f"{w.band_name(b)} left {p.name} and resettled open land "
                   f"{_cells_apart(w, src, best)} areas away, paying tribute of {P.TRIBUTE_SHARE:.0%} of its surplus"
                   + (" while short of food" if hunger else "")
                   + (f", with {p.name} at {p.load / max(p.cap, 1e-9):.1f} times its capacity" if over > 0 else ""))
            w.event("flight", cell=best, band=b.id, polity=pid, causes=[{"event": p.founding_event}, {"note": why}],
                    origin=src, size=int(n))
        mem[:] = stay


def _under(w, x, top, seat) -> bool:
    """True if settlement x is top or attached (directly or through others) under top."""
    j, steps = x, 0
    while j >= 0 and j != seat and steps < 64:
        if j == top:
            return True
        j = int(w.polity_via[j])
        steps += 1
    return False


# ------------------------------------------------------------------ the polity log
class PolityLog:
    """The polity log as a growing table (29 November 2026, after G4a pilot 5: 2.3 million rows held as Python
    lists took about a gigabyte by year 9,315 on planet 4). It behaves as the list of rows it replaces: append,
    len, iteration, indexing and `del log[:-k]` give and take lists, whole numbers as int and the load and capacity
    (rounded to 2 places) as float, the same values a list held. Large tables live in a mapped file
    (origins/spill.py).

    Rows written before conquest (M3 step 4, until 9 November 2026) have 10 values, without the languages and
    conquests at the end: they keep their width (Codex review 045, finding 1). Dropping the oldest rows moves the
    table's start rather than copying the rest (finding 3); the space is reused when half the table is unused."""
    WIDTH = 12
    WIDTHS = (10, 12)
    # the rows `yearly` keeps. 3,000,000 until 2 December 2026, when the log was a list in memory; pilot 9 (planet 4)
    # had cut it to years 9,790-11,113, and the gate's collapse, recovery and tenure measures need every row (Codex
    # recheck of review 046, finding 1). In a mapped file a row costs 96 bytes of disk, so whole planet-4 histories
    # (about 8 million rows by year 11,248, estimated from pilot 9) fit; folding stays as the guard beyond this.
    LIMIT = 40_000_000
    FLOATS = (5, 6)                               # load and capacity
    INTS = (0, 1, 2, 3, 4, 7, 8, 9, 10, 11)        # the rest: whole numbers

    def __init__(self, rows=()):
        from .. import spill
        self._i = spill.alloc((1024, len(self.INTS)), np.int64)
        self._f = spill.alloc((1024, len(self.FLOATS)), np.float64)
        self._w = None                            # row widths, only once a short row has been seen
        self.a = 0                                # the first row in use
        self.n = 0
        self.limit = self.LIMIT
        self.folded = {}                          # polity -> [first year, last year, rows, sum of load/capacity, empire]
        for r in rows:
            self.append(r)

    @classmethod
    def from_arrays(cls, ints, floats, widths=None):
        """A log from its saved arrays. Each may be given as a function that reads it, so that only one decoded array
        is held at a time beside the mapped table it is copied into (Codex review 047, finding 4)."""
        from .. import spill
        get = lambda x: x() if callable(x) else x               # noqa: E731
        a = np.asarray(get(ints), dtype=np.int64)
        n = len(a)
        if a.ndim != 2 or a.shape[1] != len(cls.INTS):
            raise ValueError(f"polity log arrays do not match: {a.shape} whole numbers")
        g = cls()
        cap = max(1024, n + n // 4)
        g._i = spill.alloc((cap, len(cls.INTS)), np.int64)
        g._i[:n] = a
        del a
        f = np.asarray(get(floats), dtype=np.float64)
        if f.ndim != 2 or f.shape[1] != len(cls.FLOATS) or len(f) != n:
            raise ValueError(f"polity log arrays do not match: {n} rows of whole numbers, {f.shape} loads")
        g._f = spill.alloc((cap, len(cls.FLOATS)), np.float64)
        g._f[:n] = f
        del f
        wd = get(widths) if widths is not None else None
        if wd is not None:
            wd = np.asarray(wd)                      # checked before narrowing (Codex recheck 045, finding 4)
            if wd.shape != (n,) or wd.dtype.kind not in "iu" or not np.isin(wd, cls.WIDTHS).all():
                raise ValueError(f"polity log widths do not match its {n} rows")
            if (wd != cls.WIDTH).any():
                g._w = spill.alloc(cap, np.int8, cls.WIDTH)
                g._w[:n] = wd
        g.n = n
        return g

    def _room(self):
        """Room for one more row. When the table is full:
        - an unused start of at least an eighth of the rows kept is reused, the rows moved down a piece at a time;
        - otherwise the table grows: doubling while it is small, but never past 1.25 times the larger of the log's
          limit (`limit`, the rows `yearly` keeps) and the rows it holds now.
        Rows are only kept up to the limit plus one year's rows, so the table never holds more than 1.25 times
        (limit + the largest year's rows), whatever order rows were restored, appended and trimmed in (Codex
        review 045 and its rechecks: rules that guessed the cap from the rows held could still double)."""
        from .. import spill
        if self.a + self.n < len(self._i):
            return
        if self.n > 0 and self.a * 8 >= self.n:
            self._compact()
            return
        cap = len(self._i)
        cap = max(cap + 1, min(2 * cap, max(self.limit + self.limit // 4, self.n + self.n // 4)))
        self._i, self._f = spill.regrow(self._i, cap), spill.regrow(self._f, cap)
        if self._w is not None:
            self._w = spill.regrow(self._w, cap, self.WIDTH)

    def _compact(self):
        a, n = self.a, self.n
        step = max(1, min(a, 65_536))
        cols = [self._i, self._f] + ([self._w] if self._w is not None else [])
        for x in range(0, n, step):               # pieces no longer than the gap never overlap
            y = min(x + step, n)
            for c in cols:
                c[x:y] = c[a + x:a + y]
        self.a = 0

    def append(self, row):
        w = len(row)
        if w not in self.WIDTHS:
            raise ValueError(f"polity log rows have {self.WIDTH} values, not {w}")
        if w != self.WIDTH and self._w is None:
            from .. import spill
            self._w = spill.alloc(len(self._i), np.int8, self.WIDTH)
        self._room()
        vi = [row[k] if k < w else 0 for k in self.INTS]
        if any(int(v) != v for v in vi):
            raise ValueError(f"polity log: a value that is not a whole number in {row}")
        j = self.a + self.n
        self._i[j] = [int(v) for v in vi]
        self._f[j] = [float(row[k]) for k in self.FLOATS]
        if self._w is not None:
            self._w[j] = w
        self.n += 1

    FOLD_FIELDS = ["polity", "first year", "last year", "rows", "sum of load / capacity", "empire"]

    def _fold(self, x, y):
        """Rows x..y (table positions) are leaving the log: what the gate's polity checks read of them is kept per
        polity (Codex review 046, finding 6: a polity's early years were lost with the rows, so a lifetime read from
        the rows kept was too short, and an empire that ended before the cut disappeared)."""
        for c0 in range(x, y, 65_536):
            c1 = min(c0 + 65_536, y)
            yr = self._i[c0:c1, 0]
            pid = self._i[c0:c1, 1]
            ratio = self._f[c0:c1, 0] / np.maximum(self._f[c0:c1, 1], 1e-9)
            full = np.ones(c1 - c0, dtype=bool) if self._w is None else self._w[c0:c1] == self.WIDTH
            emp = full & (self._i[c0:c1, self.INTS.index(10)] >= 2) & (self._i[c0:c1, self.INTS.index(11)] >= 1)
            u, inv = np.unique(pid, return_inverse=True)
            lo = np.full(len(u), np.iinfo(np.int64).max)
            hi = np.full(len(u), np.iinfo(np.int64).min)
            np.minimum.at(lo, inv, yr)
            np.maximum.at(hi, inv, yr)
            cnt = np.bincount(inv, minlength=len(u))
            sr = np.bincount(inv, weights=ratio, minlength=len(u))
            em = np.bincount(inv, weights=emp, minlength=len(u)) > 0
            for k, q in enumerate(u.tolist()):
                r = self.folded.get(q)
                if r is None:
                    self.folded[q] = [int(lo[k]), int(hi[k]), int(cnt[k]), float(sr[k]), bool(em[k])]
                else:
                    r[0], r[1] = min(r[0], int(lo[k])), max(r[1], int(hi[k]))
                    r[2] += int(cnt[k])
                    r[3] += float(sr[k])
                    r[4] = r[4] or bool(em[k])

    def lifetimes(self):
        """Every polity the log has seen, whole: folded rows and rows kept together, as FOLD_FIELDS."""
        out = {q: list(v) for q, v in self.folded.items()}
        for r in self:
            q, ratio = r[1], r[5] / max(r[6], 1e-9)
            emp = len(r) > 11 and r[10] >= 2 and r[11] >= 1
            v = out.get(q)
            if v is None:
                out[q] = [r[0], r[0], 1, ratio, emp]
            else:
                v[0], v[1] = min(v[0], r[0]), max(v[1], r[0])
                v[2] += 1
                v[3] += ratio
                v[4] = v[4] or emp
        return [[q] + v for q, v in sorted(out.items())]

    def fold_arrays(self):
        q = sorted(self.folded)
        i = np.array([[k, self.folded[k][0], self.folded[k][1], self.folded[k][2], int(self.folded[k][4])]
                      for k in q], dtype=np.int64).reshape(-1, 5)
        f = np.array([self.folded[k][3] for k in q], dtype=np.float64)
        return i, f

    def load_fold(self, i, f):
        i, f = np.asarray(i, dtype=np.int64).reshape(-1, 5), np.asarray(f, dtype=np.float64)
        if len(i) != len(f):
            raise ValueError("polity log fold arrays do not match")
        self.folded = {int(r[0]): [int(r[1]), int(r[2]), int(r[3]), float(x), bool(r[4])]
                       for r, x in zip(i.tolist(), f.tolist())}

    def _width(self, j):
        return self.WIDTH if self._w is None else int(self._w[j])

    def _row(self, i):
        j = self.a + i
        out = [0] * self.WIDTH
        for c, k in enumerate(self.INTS):
            out[k] = int(self._i[j, c])
        for c, k in enumerate(self.FLOATS):
            out[k] = float(self._f[j, c])
        return out[:self._width(j)]

    def __len__(self):
        return self.n

    def __iter__(self):
        for x in range(self.a, self.a + self.n, 65_536):       # read in pieces, as lists
            y = min(x + 65_536, self.a + self.n)
            ii, ff = self._i[x:y].tolist(), self._f[x:y].tolist()
            ww = self._w[x:y].tolist() if self._w is not None else None
            for r, (ri, rf) in enumerate(zip(ii, ff)):
                out = [0] * self.WIDTH
                for c, k in enumerate(self.INTS):
                    out[k] = ri[c]
                for c, k in enumerate(self.FLOATS):
                    out[k] = rf[c]
                yield out if ww is None or ww[r] == self.WIDTH else out[:ww[r]]

    def __getitem__(self, i):
        if isinstance(i, slice):
            return [self._row(j) for j in range(*i.indices(self.n))]
        if i < 0:
            i += self.n
        if not 0 <= i < self.n:
            raise IndexError("polity log index out of range")
        return self._row(i)

    def __delitem__(self, s):
        if isinstance(s, slice) and s.start is None and s.step in (None, 1):
            stop = s.indices(self.n)[1]               # the oldest rows: the start moves, nothing is copied
            if stop > 0:
                self._fold(self.a, self.a + stop)
                self.a += stop
                self.n -= stop
            return
        keep = np.ones(self.n, dtype=bool)            # (anything else: not used by the simulation)
        keep[s] = False
        k = int(keep.sum())
        if k == self.n:
            return
        a, n = self.a, self.n
        self._i[:k], self._f[:k] = self._i[a:a + n][keep], self._f[a:a + n][keep]
        if self._w is not None:
            self._w[:k] = self._w[a:a + n][keep]
        self.a, self.n = 0, k

    def __eq__(self, other):
        return list(self) == list(other) and getattr(self, "folded", {}) == getattr(other, "folded", {})

    def rows_at(self, idx) -> list:
        """The rows at these positions (counted from the first row in use), as lists, as iteration gives them. For
        a gate record that keeps some polities' rows (gates/g3.py; Codex review 049, finding 3)."""
        idx = np.asarray(idx, dtype=np.int64) + self.a
        out = []
        for x in range(0, len(idx), 65_536):
            j = idx[x:x + 65_536]
            ii, ff = self._i[j].tolist(), self._f[j].tolist()
            ww = self._w[j].tolist() if self._w is not None else None
            for r, (ri, rf) in enumerate(zip(ii, ff)):
                row = [0] * self.WIDTH
                for c, k in enumerate(self.INTS):
                    row[k] = ri[c]
                for c, k in enumerate(self.FLOATS):
                    row[k] = rf[c]
                out.append(row if ww is None or ww[r] == self.WIDTH else row[:ww[r]])
        return out

    def arrays(self):
        """(whole numbers, loads, widths or None if every row has 12 values)."""
        a, n = self.a, self.n
        w = None
        if self._w is not None and (self._w[a:a + n] != self.WIDTH).any():
            w = self._w[a:a + n]
        return self._i[a:a + n], self._f[a:a + n], w


def _log(w):
    """w.polity_log as a PolityLog (older worlds and saves held a list)."""
    g = getattr(w, "polity_log", None)
    if not isinstance(g, PolityLog):
        g = w.polity_log = PolityLog(g or [])
    return g


# ------------------------------------------------------------------ saving
def to_json(w, with_log=True):
    """`with_log`: the log as rows (for a record or an older reader); saves keep it as arrays (log_arrays)."""
    from dataclasses import asdict
    d = {"next_polity": w.next_polity, "polities": [asdict(p) for p in w.polities.values()],
         "sec_stats": {str(k): v for k, v in w.sec_stats.items()}, "polity_firsts": w.polity_firsts}
    if with_log:
        d["polity_log"] = list(_log(w))
    return d


def log_arrays(w) -> dict:
    i, f, wd = _log(w).arrays()
    d = {"polity_log_i": i, "polity_log_f": f}
    if wd is not None:
        d["polity_log_w"] = wd                     # rows from before conquest (10 values) kept at their width
    if _log(w).folded:                             # what left the log, per polity (review 046, finding 6)
        d["polity_log_fold_i"], d["polity_log_fold_f"] = _log(w).fold_arrays()
    return d


def from_json(w, d, arrays=None):
    w.next_polity = d.get("next_polity", 0)
    w.polities = {}
    for x in d.get("polities", []):
        p = Polity(**x)
        w.polities[p.id] = p
    if arrays is not None and "polity_log_i" in arrays:
        w.polity_log = PolityLog.from_arrays(lambda: arrays["polity_log_i"], lambda: arrays["polity_log_f"],
                                             (lambda: arrays["polity_log_w"]) if "polity_log_w" in arrays else None)
        if "polity_log_fold_i" in arrays:
            w.polity_log.load_fold(arrays["polity_log_fold_i"], arrays["polity_log_fold_f"])
    else:
        w.polity_log = PolityLog(d.get("polity_log", []))
    w.sec_stats = {int(k): v for k, v in d.get("sec_stats", {}).items()}
    w.polity_firsts = d.get("polity_firsts", {})
