"""Turn any recorded happening into a readable cause chain.

References are small dicts:
  {"event": id}           a logged event (bad year, split, merge, ...)
  {"death": person}       a person's death, from their record
  {"birth": person}       a person's birth
  {"partnership": person} the partnership in force when that woman conceived
  {"note": "..."}         a plain recorded fact (a leaf)
"""
from __future__ import annotations

from . import params as P
from .state import C, CAUSES


def when(w, t: int) -> str:
    year = t // P.TICKS_PER_YEAR
    season = ["spring", "summer", "autumn", "winter"][t % P.TICKS_PER_YEAR]
    return f"{P.START_YEARS_BP - year:,} years before present, {season} (northern calendar)"


def _war_reasons(w, e) -> str:
    sc, share, cd, g = e["data"]["why"]
    a = w.bands.get(e["band"])
    t = w.bands.get(e["data"].get("target"))
    reasons = []
    if sc > 0:
        reasons.append(f"hunger at home (scarcity {sc:.2f})")
    reasons.append(f"strength {share:.0%} of the fighters on both sides")
    if cd > 0.3:
        reasons.append(f"a different people (cultural distance {cd:.2f})")
    if g >= 1:
        reasons.append(f"revenge for {g:.0f} remembered killings")
    an = w.band_name(a) if a else "a band"
    tn = w.band_name(t) if t else "a neighbour"
    return f"{an} attacked {tn}: " + "; ".join(reasons)


def describe(w, ref: dict) -> dict:
    p = w.people
    if "note" in ref:
        return {"title": ref["note"], "causes": []}
    if "event" in ref or "log" in ref:
        if "log" in ref:                                   # a row of the compact log (Ben, 22 November 2026)
            from .sim import minorlog
            e = minorlog.as_event(w, ref["log"][0], int(ref["log"][1]))
        else:
            e = w.events[int(ref["event"])]
        title = _event_title(w, e)
        causes = e["causes"]
        if e["kind"] == "war" and "why" in e["data"]:
            causes = [{"note": _war_reasons(w, e)}] + causes
        return {"title": title, "t": e["t"], "when": when(w, e["t"]), "cell": e["cell"], "causes": causes,
                "ref": ref}
    if "death" in ref:
        i = int(ref["death"])
        age = (p.death[i] - p.birth[i]) / P.TICKS_PER_YEAR
        cause = CAUSES[int(p.cause[i])]
        causes = [{"note": f"age {age:.1f}"}]
        if p.cause[i] == C["hunger"] or p.death_cond[i] < 0.5:
            causes.append({"note": f"body condition {p.death_cond[i]:.2f}; their band received "
                                   f"{p.death_ratio[i]:.0%} of its food needs that season"})
            if p.death_bad[i] >= 0:
                causes.append({"event": int(p.death_bad[i])})
            if p.death_interv[i] >= 0:
                causes.append({"event": int(p.death_interv[i])})
            if p.death_land[i] >= 0:
                causes.append({"event": int(p.death_land[i])})      # the land's loss (M4a; review 020)
        if p.death_hazard[i] >= 0:
            causes.append({"event": int(p.death_hazard[i])})
        if p.cause[i] == C["orphaned infant"] and p.mother[i] >= 0:
            m = int(p.mother[i])
            if p.death[m] >= 0:
                causes.append({"death": m})
            else:
                causes.append({"note": f"separated from their mother {p.name(m)}, whose people were later "
                                       f"counted only as a group (her record ends there)"})
        if p.cause[i] == C["childbirth"]:
            kids = [k for k in range(p.n) if p.mother[k] == i and p.birth[k] == p.death[i]] if p.n < 200000 else []
            causes += [{"birth": int(k)} for k in kids[:1]]
        if p.cause[i] == C["infancy and early childhood"]:
            causes.append({"note": "high background risk of illness in early childhood"})
        if p.cause[i] == C["old age"]:
            causes.append({"note": "risk rising with age"})
        if p.cause[i] == C["accident or illness"]:
            causes.append({"note": "background risk of accident or illness at any age"})
        return {"title": f"Death of {p.name(i)} ({cause})", "t": int(p.death[i]), "when": when(w, int(p.death[i])),
                "cell": int(p.death_cell[i]), "person": i, "causes": causes, "ref": ref}
    if "birth" in ref:
        i = int(ref["birth"])
        m, f = int(p.mother[i]), int(p.father[i])
        if m < 0:
            how = ("a founder of the world" if p.unfolded[i] < 0 else
                   f"ancestry unrecorded: brought out of a folded group in "
                   f"{P.START_YEARS_BP - int(p.unfolded[i]) // P.TICKS_PER_YEAR:,} BP, with age and sex from the group's "
                   f"counts; parents and earlier life were not followed")
            return {"title": f"{p.name(i)}: {how}", "t": int(p.birth[i]), "causes": [], "ref": ref, "person": i}
        parents = p.name(m) + (f" and {p.name(f)}" if f >= 0 else "")
        causes = [{"note": f"conceived about {P.PREGNANCY_TICKS} seasons earlier"}]
        if f >= 0:
            causes.append({"partnership": m})
        return {"title": f"Birth of {p.name(i)} to {parents}", "t": int(p.birth[i]),
                "when": when(w, int(p.birth[i])), "cell": int(p.birth_cell[i]), "person": i, "causes": causes, "ref": ref}
    if "partnership" in ref:
        i = int(ref["partnership"])
        j = int(p.partner[i]) if p.partner[i] >= 0 else -1
        who = p.name(i) + (f" and {p.name(j)}" if j >= 0 else "")
        return {"title": f"Partnership of {who}", "causes": [
            {"note": "both unpartnered adults living in the same or neighbouring land; not close kin"}], "ref": ref}
    if "band" in ref:
        b = w.bands[int(ref["band"])]
        origin = _fission_of(w, b.id)
        if origin is not None:
            causes = [{"event": origin}]
        elif b.parent >= 0:            # a group's split leaves no event: follow the parent the band records (Codex
            causes = [{"note": f"split from {w.band_name(w.bands[b.parent])} in {when(w, b.founded)}. A group's "
                               f"split is not logged as an event, so why it split (too many people for its land, or "
                               f"too little food with better land in reach) is not recorded",
                       "gap": "split reason"},                   # a known gap in the chain (recheck of 048, 1)
                      {"band": int(b.parent)}]                   # review 048, finding 1: it led to the founding)
        else:
            causes = [{"event": 0}]
        return {"title": f"Origin of {w.band_name(b)}", "t": b.founded, "causes": causes, "ref": ref}
    return {"title": "unknown reference", "causes": []}


def _fission_of(w, band_id: int):
    """The event in which a band split off (the first fission naming it), or None. An index over the events, extended
    as events are added: until 21 November 2026 every band reference scanned all events, about 10 s per reference in
    a world of 2 million events stored on disk, which made the gates' chain checks take hours."""
    n, idx = getattr(w, "_fission_index", (0, {}))
    m = len(w.events)
    if m < n:                                            # a different (shorter) event store: start again
        n, idx = 0, {}
    if m > n:
        if hasattr(w.events, "ids_of"):                  # only the fissions, read where they are (review 049)
            at = w.events.ids_of(("fission",))
            new = (w.events[i] for i in at[(at >= n) & (at < m)].tolist())
        else:
            new = iter(w.events) if n == 0 else (w.events[i] for i in range(n, m))   # read in order from the start
        for k, e in enumerate(new):
            if e["id"] >= m:
                break
            if e["kind"] == "fission":
                idx.setdefault(e["data"].get("new_band"), e["id"])
        w._fission_index = (m, idx)
    return idx.get(band_id)


def _event_title(w, e) -> str:
    k, d = e["kind"], e["data"]
    b = w.bands.get(e["band"])
    bn = w.band_name(b) if b else ""
    if k == "founding":
        return f"The world begins: {bn} ({d.get('size')} people)"
    if k == "bad_year":
        return f"Bad year in climate region {d.get('region')} (wild food at {d.get('factor', 0):.0%} of normal)"
    if k == "new_disease":
        host = d.get("host", "")
        src = "wild animals" if host == "wild" else f"herded {host.replace('wild_', '')}"
        return f"A new disease, {d.get('disease')}, passed to people from {src}"
    if k == "outbreak" and d.get("disease"):
        return f"{d.get('disease', '').capitalize()} circulating ({d.get('deaths', 0)} deaths)"
    if k == "land_move":
        return f"{bn} left worn land in search of food"
    if k in ("land_game", "land_forest", "land_soil", "land_salt"):
        return {"land_game": "Large game hunted out", "land_forest": "Forest cleared", "land_soil": "Soil worn",
                "land_salt": "Land salted"}[k] + f" ({d.get('value', 0):.0%})"
    if k == "land_hunger":
        return f"{bn} went short where the land had been worn ({d.get('short', 0):,.0f} lacking)"
    if k == "land_abandoned":
        return f"{bn} turned from its worn fields"
    if k == "technique_no_fuel":
        return f"{bn} gave up {d.get('technique', '').replace('_', ' ')}: no wood left within reach"
    if k == "fission":
        nb = w.bands.get(d.get("new_band"))
        return f"{bn} split: {d.get('moved')} people left to form {w.band_name(nb) if nb else 'a new band'}"
    if k == "merge":
        o = w.bands.get(d.get("into"))
        return f"{bn} ({d.get('size')} people) joined {w.band_name(o) if o else 'another band'}"
    if k == "band_extinct":
        return f"{bn} died out"
    if k == "group_hunger_deaths":
        return f"{d.get('deaths')} hunger deaths in {bn}"
    if k == "fold":
        return f"{d.get('folded'):,} people in distant bands are now followed as groups"
    if k == "unfold":
        return f"{bn} is followed person by person: {d.get('people')} people brought out of a folded group (ancestry unrecorded)"
    if k == "separation":
        return "A partnership ended"
    if k == "intervention":
        return f"Observer intervention: {d.get('what', '')}"
    if k == "extinction":
        return "Humanity died out"
    if k == "language_split":
        return f"{d.get('name')} divided into {', '.join(d.get('names', [])) or 'daughter languages'}"
    if k == "language_extinct":
        return f"The last speakers of {d.get('name')} are gone"
    if k == "invention":
        from .sim.technology import TECHNIQUES, INDEX
        t = TECHNIQUES[INDEX[d["technique"]]]
        return f"{bn} invented {t.name}"
    if k in ("technique_lost", "technique_adopted"):
        from .sim.technology import TECHNIQUES, INDEX
        t = TECHNIQUES[INDEX[d["technique"]]]
        return f"{bn} {'lost' if k == 'technique_lost' else 'learned'} {t.name}"
    if k == "partnership_formed":
        return f"{bn} began a gift partnership"
    if k == "partnership_lapsed":
        return f"{bn}'s gift partnership lapsed"
    if k == "good_arrived":
        return f"{d.get('good', 'a good').replace('_', ' ')} reached {bn}"
    if k == "gift_exchange":
        return f"{bn} exchanged gifts with a partner"
    if k == "trade_route_opened":
        return f"traders from {bn} opened a route"
    if k == "toll_evaded":
        return f"traders from {bn} went round a toll"
    if k == "helped_by_partners":
        return f"{bn} was helped by its gift partners"
    if k == "technique_recovered":
        from .sim.technology import TECHNIQUES, INDEX
        return f"{bn} recovered {TECHNIQUES[INDEX[d['technique']]].name} from records"
    if k == "took_up_herding":
        return f"{bn} took up a herding life, moving its herds to new pasture"
    if k == "sea_crossing":
        return f"{bn} ({d.get('size')} people) crossed the sea to new land"
    if k == "outbreak":
        return f"Outbreak of illness: {d.get('deaths', 0)} deaths across {d.get('cells', 0)} areas"
    if k in ("polity_founded", "polity_joined", "secession", "flight", "polity_ended", "seat_moved", "succession",
             "institution_founded", "institution_lost") or k.startswith("first_") and k.endswith(("chiefdom", "state")):
        pol = w.polities.get(d.get("polity")) if hasattr(w, "polities") else None
        pn = pol.name if pol else "a polity"
        if k == "polity_founded":
            return f"{pn.capitalize()} founded at {bn}" + (" (breaking away)" if d.get("why") == "secession" else "")
        if k == "polity_joined":
            return f"{bn} joined {pn}"
        if k == "flight":
            return f"{bn} left the rule of {pn} for open land"
        if k == "secession":
            return f"{bn} broke away from {pn}" + (f", taking {d.get('took') - 1} other settlements" if d.get("took", 1) > 1 else "")
        if k == "polity_ended":
            return f"{pn.capitalize()} came apart: {d.get('why')}"
        if k == "seat_moved":
            return f"The seat of {pn} moved to {bn}"
        if k == "succession":
            who = w.people.name(e["person"]) if e.get("person", -1) >= 0 else "a new leader"
            return f"{who} succeeded as leader of {pn}" + (" (contested)" if d.get("contested") else "")
        if k == "institution_founded":
            return f"{pn.capitalize()} established {d.get('institution')}"
        if k == "institution_lost":
            return f"{pn.capitalize()} could no longer keep {d.get('institution')}"
        return f"{pn.capitalize()}: the world's first {k[6:].replace('_', ' ')}"
    if k == "war":
        tb = w.bands.get(d.get("target"))
        tn = w.band_name(tb) if tb else "a neighbour"
        res = d.get("outcome", "")
        dead = d.get("attacker_deaths", 0) + d.get("defender_deaths", 0)
        return f"{bn} attacked {tn}: {res}" + (f", {dead} killed" if dead else "")
    if k == "conquest":
        pol = w.polities.get(d.get("polity"))
        return f"{bn} conquered by {pol.name if pol else 'a polity'}" + (" (its whole polity)" if d.get("whole_polity") else "")
    if k == "first_tending":
        return f"{bn} began tending wild {d.get('species')}: the first people anywhere to do so"
    if k == "first_cultivation":
        return f"{bn} began sowing and harvesting {d.get('species')}: the first cultivation anywhere"
    if k == "first_domestication":
        return f"{d.get('species', '').capitalize()} domesticated by {bn}: the first anywhere"
    if k == "first_farming_village":
        return (f"{bn} became the world's first farming village (living mainly from {d.get('species')}); "
                f"the observer's clock changes to historical time")
    if k in ("flood", "wildfire", "earthquake", "eruption"):
        what = {"flood": "Flood", "wildfire": "Wildfire", "earthquake": "Earthquake",
                "eruption": "Large volcanic eruption" if d.get("large") else "Volcanic eruption"}[k]
        return f"{what} ({d.get('deaths', 0)} deaths)"
    return k.replace("_", " ")


def chain(w, ref: dict, depth: int = 5) -> dict:
    node = describe(w, ref)
    node["causes"] = [chain(w, c, depth - 1) if depth > 0 and "note" not in c else describe(w, c)
                      for c in node.get("causes", [])]
    return node


GATE_NODES = 50_000_000


def _key(r):
    """A reference's identity in a chain (its known kinds of reference)."""
    return tuple(sorted((k, str(v)) for k, v in r.items() if k in ("note", "event", "death", "birth", "partnership",
                                                                   "band", "log")))


def has_gap(ref: dict, gaps: set) -> bool:
    """Whether ref's chain, found resolvable with this set of gaps, passes through a cause known not to be recorded."""
    return _key(ref) in gaps


def resolvable(w, ref: dict, depth: int | None = None, max_nodes: int = 200_000, good: set | None = None,
               gaps: set | None = None) -> bool:
    """True if every reference in the whole chain points at something that exists, is of a known kind, and the
    chain has no cycle (a reference that leads back to itself explains nothing: Codex review 036, finding 2).

    The whole chain is followed (each reference once), not to a fixed depth: until 14 November 2026 only six
    steps were followed (Codex review 004; lifted in M4a). Without `good`, a chain larger than max_nodes counts as
    unresolved, so a quick look never passes on a chain it did not finish. depth, if given, still limits the search.

    good: a set shared across calls (a gate's samples from one history). Every reference finished by a call that
    returned True has a whole chain that resolves, so later calls need not follow it again (chains through a band
    reach far back into its people's history). With `good`, the answer does not depend on which samples came first:
    no chain fails for its size (the graph is finite and cycles are caught); a traversal beyond GATE_NODES expanded
    references raises instead of answering (Codex review 036).

    gaps: a set, shared like `good`, of the references whose chains resolve but pass through a step whose cause is
    known not to be recorded (a cause marked "gap": a group's split, whose reason leaves no event). has_gap(ref, gaps)
    then says whether ref's own chain does (Codex's second recheck of review 048, finding 1: such chains counted as
    resolved with nothing to show how many)."""
    p = w.people
    if gaps is None:                    # shared with `good` (a gate's samples): a chain cached as good keeps its gap
        gaps = w.__dict__.setdefault("_gate_gaps", set()) if good is not None else set()
    use = good is not None and depth is None
    KNOWN = ("note", "event", "death", "birth", "partnership", "band", "log")

    key_of = _key

    def mark():                                            # every chain on the path passes through the gap
        gaps.update(e[1] for e in stack)

    def check(r):
        if not any(k in r for k in KNOWN):
            return False                                    # an unknown kind of reference resolves nothing
        if "event" in r and not (0 <= int(r["event"]) < len(w.events)):
            return False
        if "log" in r:
            from .sim import minorlog
            kind, i = r["log"]
            if kind not in minorlog.KINDS or not (0 <= int(i) < minorlog.size(w, kind)):
                return False
        for k in ("death", "birth", "partnership"):
            if k in r and not (0 <= int(r[k]) < p.n):
                return False
        if "death" in r and p.death[int(r["death"])] < 0:
            return False
        if "band" in r:
            w.bands[int(r["band"])]
        return True

    try:
        if not check(ref):
            return False
        on_path, done = set(), set()
        k0 = key_of(ref)
        stack = [(ref, k0, 0, None)]                        # (reference, key, depth, iterator over its causes)
        expanded = 0
        while stack:
            r, k, d, it = stack[-1]
            if it is None:
                if (use and k in good) or k in done:
                    stack.pop()
                    continue
                on_path.add(k)
                expanded += 1
                if not use and expanded > max_nodes:
                    return False
                if use and expanded > GATE_NODES:
                    raise RuntimeError(f"cause chain beyond {GATE_NODES:,} references")
                causes = [] if (depth is not None and d >= depth) else list(describe(w, r).get("causes", []))
                it = iter(causes)
                stack[-1] = (r, k, d, it)
            c = next(it, None)
            if c is None:
                on_path.discard(k)
                done.add(k)
                stack.pop()
                continue
            if not check(c):
                return False
            kc = key_of(c)
            if c.get("gap") or kc in gaps:
                mark()
            if kc in on_path and "note" not in c:
                return False                                # a cycle
            if kc in done or (use and kc in good) or "note" in c:
                continue
            stack.append((c, kc, d + 1, None))
        if use:
            good |= done
        return True
    except (KeyError, IndexError, ValueError):
        return False
        for key in ("death", "birth", "partnership"):
            if key in ref and not (0 <= int(ref[key]) < p.n):
                return False
        if "death" in ref and p.death[int(ref["death"])] < 0:
            return False
        node = describe(w, ref)
        if depth > 0:
            return all(resolvable(w, c, depth - 1) for c in node.get("causes", []))
        return True
    except (KeyError, IndexError, ValueError):
        return False
