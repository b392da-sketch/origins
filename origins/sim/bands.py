"""Band fission, merging, extinction and map discovery.

reads: people (band, mother, partner, age), bands, stock, planet
writes: people.band, bands (new, merged, ended), known, discovered_by/at, events
"""
from __future__ import annotations

import numpy as np

from .. import params as P
from . import trade
from . import land


def _households(w, members):
    """Group members into households: a woman with her partner and children under 15."""
    p = w.people
    age = w.ages(members)
    mset = set(int(x) for x in members)
    by_mother: dict[int, list] = {}
    for i, a in zip(members, age):
        m = int(p.mother[i])
        if a < 15 and m in mset:
            by_mother.setdefault(m, []).append(int(i))
    assigned, units = set(), []
    for i, a in zip(members, age):
        i = int(i)
        if p.sex[i] == 0 and a >= P.FEMALE_MIN_AGE and i not in assigned:
            u = [i]
            j = int(p.partner[i])
            if j in mset and j not in assigned:
                u.append(j)
            u += [k for k in by_mother.get(i, ()) if k not in assigned]
            assigned.update(u)
            units.append(u)
    where = {i: k for k, u in enumerate(units) for i in u}
    for i, a in zip(members, age):
        i = int(i)
        if i in assigned:
            continue
        f = int(p.father[i])
        if a < 15 and f in where:
            units[where[f]].append(i)
            where[i] = where[f]
        else:
            units.append([i])
            where[i] = len(units) - 1
        assigned.add(i)
    return units


def _best_cell(w, cell, size, occupied):
    nb = w.planet.grid.neighbours
    best, best_val = cell, w.stock[cell] / (occupied.get(cell, 0) + size)
    for m in nb[cell]:
        if m < 0 or not w.planet.land[m]:
            continue
        val = w.stock[m] / (occupied.get(int(m), 0) + size)
        if val > best_val:
            best, best_val = int(m), val
    return best


def fission_and_merge(w):
    from . import groups, trade
    p = w.people
    rng = w.rng["fission"]
    live = w.living_bands()
    ids, _pos = w.live_index()
    sz = np.rint(w.live_sizes()).astype(np.int64).tolist()     # aligned with live
    fsv = (w.farm_share[ids] >= 0.5).tolist()
    occupied: dict[int, float] = {}
    for k, b in enumerate(live):
        occupied[b.cell] = occupied.get(b.cell, 0) + float(sz[k])
    group_at = {}
    from .farming import land_tables
    tables = land_tables(w)
    gb = [b for b in live if b.mode == "group"]
    for b, key in zip(gb, group_keys(w, gb, tables)):
        if key not in group_at:
            group_at[key] = b
    for k, b in enumerate(live):
        s = sz[k]
        limit = P.GROUP_FISSION_SIZE if b.mode == "group" else P.FISSION_SIZE
        if b.village:
            limit = max(limit, P.VILLAGE_FISSION_SIZE)
        if 0 < s <= limit and (s < P.STRESS_FISSION_MIN or b.last_ratio >= P.STRESS_FISSION_RATIO):
            continue
        if s == 0:
            if b.mode == "group" and w.groups.total(b.group) > 0:
                # emptied before this pass but joined since by people moving in from a neighbouring group earlier in
                # it (groups.transfer, below): a living population again, not ended. Until 5 December 2026 it was
                # ended with them inside, a population with no band (G4a, planet 5 seed 9, year 2638)
                continue
            end_band(w, b, "no surviving members")
            continue
        stressed = s >= P.STRESS_FISSION_MIN and b.last_ratio < P.STRESS_FISSION_RATIO
        if not (s > limit or stressed):
            continue
        target = _best_cell(w, b.cell, s // 2, occupied)
        if b.village:
            from .farming import best_farm_cell
            target = best_farm_cell(w, b, occupied)
            if target is None:
                continue
        if s <= limit:
            here = w.stock[b.cell] / max(occupied.get(b.cell, s), 1)
            there = w.stock[target] / (occupied.get(target, 0) + s // 2)
            if target == b.cell or there < 1.3 * here:
                continue
        if b.mode == "group" and target == b.cell:
            continue          # a local population splitting within its own land would only be recombined at once
        if b.mode == "group":
            now = w.groups.total(b.group)          # current size: this group may already have taken people in this season
            dst = group_at.get(group_key(w, b, cell=target, tables=tables))   # only into the same kind of people
            # (until 14 Nov 2026 by (cell, farming) alone, so people moved into another polity or way of life
            # without a record: Codex, review 006)
            if dst is not None and dst.alive and dst.id != b.id:
                # people moving into a neighbouring local population join it directly (the same result as
                # splitting off a new group that then combines with it, without creating a band record)
                count = groups.transfer(w, b, dst, rng)
                if count == 0:
                    continue
                carry(w, b, dst, "migration", count)     # movers bring their skills
                frac = min(1.0, count / max(now, 1e-9))
                share = b.store * frac
                dst.store, b.store = dst.store + share, b.store - share
                crop = w.crop_store[b.id] * frac
                w.crop_store[dst.id] += crop
                w.crop_store[b.id] -= crop
                land.move_crop_loss(w, b.id, dst.id, frac)
                trade.move_share(w, b.id, dst.id, frac)        # and their share of goods
                occupied[b.cell] -= count
                occupied[target] = occupied.get(target, 0) + count
                w.counts["group_splits"] = w.counts.get("group_splits", 0) + 1
                continue
            res = groups.split(w, b, target, rng)
            if res is None:
                continue
            nb_, count = res
            group_at[group_key(w, nb_, tables=tables)] = nb_   # same key as lookups (Codex, review 007)
        else:
            mem = w.members(b.id)
            units = _households(w, mem)
            moving, count = [], 0
            for k in rng.permutation(len(units)):
                if count >= s / 2:
                    break
                moving += units[int(k)]
                count += len(units[int(k)])
            now = len(mem)
            if count == 0 or count == now:
                continue
            moving = np.array(moving)
            leader = int(moving[np.argmin(p.birth[moving])])
            nb_ = w.new_band(target, parent=b.id, leader=leader)
            p.band[moving] = nb_.id
            w.people_changed()
        frac = min(1.0, count / max(now, 1e-9))
        share = b.store * frac
        nb_.store, b.store = share, b.store - share
        crop = w.crop_store[b.id] * frac               # the standing crop is shared with the people
        w.crop_store[nb_.id] += crop
        w.crop_store[b.id] -= crop
        land.move_crop_loss(w, b.id, nb_.id, frac)
        trade.move_share(w, b.id, nb_.id, frac)            # and their share of goods
        nb_.last_ratio = b.last_ratio
        occupied[b.cell] -= count
        occupied[target] = occupied.get(target, 0) + count
        if s > limit:
            why = f"{w.band_name(b)} grew to {s} people ({'groups' if b.mode == 'group' else 'bands'} split above {limit})"
        else:
            why = (f"{w.band_name(b)} ({s} people) received only {b.last_ratio:.0%} of its food needs; "
                   f"better land nearby")
        if b.mode == "group":
            # a group splitting is people spreading within a local population: counted, not logged
            w.counts["group_splits"] = w.counts.get("group_splits", 0) + 1
            continue
        w.event("fission", cell=target, band=b.id, causes=[{"note": why}],
                new_band=nb_.id, moved=int(count), stayed=int(s - count))
    nbr = w.planet.grid.neighbours
    live = w.living_bands()
    ids, _pos = w.live_index()
    sizes = dict(zip(ids.tolist(), np.rint(w.live_sizes()).astype(np.int64).tolist()))
    by_cell: dict[int, list] = {}
    for o in live:
        by_cell.setdefault(o.cell, []).append(o)
    for b in [b for b in live if sizes[b.id] < P.MERGE_SIZE]:
        if not b.alive:
            continue
        s = int(sizes[b.id])
        if s == 0:
            end_band(w, b, "no surviving members")
            continue
        if s >= P.MERGE_SIZE:
            continue
        near = {b.cell} | {int(x) for x in nbr[b.cell] if x >= 0}
        others = [o for c in near for o in by_cell.get(c, ()) if o.alive and o.id != b.id and sizes[o.id] > 0]
        if not others:
            continue
        o = max(others, key=lambda o: (float(sizes[o.id]), -o.id))
        if b.mode == "individual" and o.mode == "individual":
            mem = w.members(b.id)
            p.band[mem] = o.id
            if b.language != o.language:          # joining another people: they take up its speech
                p.lang[mem] = o.language
            w.people_changed()
        else:
            groups.merge_into(w, b, o)
        carry(w, b, o, "merge", s)                    # the people who join bring what they know
        trade.move_share(w, b.id, o.id, 1.0)          # and all they have
        sizes[o.id] += s
        sizes[b.id] = 0
        o.store += b.store
        b.store = 0.0
        w.crop_store[o.id] += w.crop_store[b.id]       # and the crops they sowed (Codex review 023, finding 2)
        w.crop_store[b.id] = 0.0
        land.move_crop_loss(w, b.id, o.id, 1.0)
        w.event("merge", cell=o.cell, band=b.id,
                causes=[{"note": f"{w.band_name(b)} shrank to {s} people (below {P.MERGE_SIZE}) "
                                 f"and joined {w.band_name(o)}"}], into=o.id, size=int(s))
        end_band(w, b, "merged", log=False)
    consolidate_groups(w)
    w.people_changed()


def group_key(w, b, cell=None, tables=None) -> tuple:
    """Which local population a group belongs to: groups with the same key in a cell are one population; groups with
    different keys stay separate peoples. The key is (cell, farming, herding now, polity). (Farming since M2; herding
    and polity from 13-14 November 2026: Codex reviews 005 and 006. Herding is the current way of life, not the
    historical marker herder_since.)"""
    from . import pastoral
    farming = bool(w.farm_share[b.id] >= 0.5)
    herder = farming and pastoral.is_herder(w, b, *(tables or (None, None)), cell=cell)   # at the cell asked about
    pol = int(w.polity_of[b.id]) if hasattr(w, "polity_of") and b.id < len(w.polity_of) else -1
    return (b.cell if cell is None else cell, farming, herder, pol)


def group_keys(w, bands, tables) -> list:
    """group_key(w, b, tables=tables) for many bands at their own cells, at once (the same keys; speed, 28 November
    2026)."""
    from . import pastoral
    if not bands:
        return []
    ids = np.fromiter((b.id for b in bands), dtype=np.int64, count=len(bands))
    farming = (np.asarray(w.farm_share[ids], dtype=float) >= 0.5).tolist()
    herd = pastoral.herders_now(w, bands, *tables)
    po = getattr(w, "polity_of", None)
    pol = [int(po[i]) if po is not None and i < len(po) else -1 for i in ids.tolist()]
    return [(b.cell, f, f and h, p_) for b, f, h, p_ in zip(bands, farming, herd, pol)]


def carry(w, src, dst, route, carriers):
    """People joining another band bring what they know: techniques (technology.combine, at a quality that depends
    on how many bring it) and domestication skills (the better of the two, as farming's learning from neighbours
    already does without an event per band; Ben, 14 November 2026, decision 6: until then merges dropped them)."""
    from . import technology, disease
    technology.combine(w, src, dst, route, carriers)
    disease.combine(w, src, dst, carriers if carriers is not None else w.band_size(src.id))
    if route in ("combined", "merge"):
        # a whole people joining is a change of record, not of history: last year's receipts from trade and any
        # past herding go with it (Codex review 035, finding 6)
        ti = getattr(w, "trade_in", None)
        if ti is not None and max(src.id, dst.id) < len(ti):
            ti[dst.id] += ti[src.id]
            ti[src.id] = 0.0
        hs = getattr(w, "herder_since", None)
        if hs is not None and max(src.id, dst.id) < len(hs) and hs[src.id] >= 0:
            hs[dst.id] = hs[src.id] if hs[dst.id] < 0 else min(hs[dst.id], hs[src.id])
    if hasattr(w, "skill"):
        w.skill[dst.id] = np.maximum(w.skill[dst.id], w.skill[src.id])
        cache = getattr(w, "_herder_cache", None)       # dst's way of life may have changed (Codex review 009, finding 2)
        if cache is not None:
            cache[1].pop(dst.id, None)


def release_rows(w, band_id: int):
    """An ended band gives up its band rows at the end of the tick (sweep_rows), after each system has moved, folded
    or cleared what they held: until then they read as they stood when it ended, as a row for every band id did.
    Reading a released row raises."""
    if getattr(w, "band_rows", None) is not None:
        w.__dict__.setdefault("rows_kept", set()).add(int(band_id))


def sweep_rows(w):
    """End of each tick: ended bands give up their rows, except the seat of a living polity, which keeps them, as they
    stood, until the polity has a new seat or ends (the polity pass reads its customs and specialists until then).
    The seats are those the living polities name (Codex review 043, finding 5), not the seat's own polity entry."""
    kept = getattr(w, "rows_kept", None)
    if not kept:
        return
    seats = {p.seat for p in getattr(w, "polities", {}).values() if p.alive}
    goods = getattr(w, "goods", None)
    for i in sorted(kept):
        if i not in seats:
            # releasing clears the row: goods still on it would vanish after the tick's goods check (Codex review
            # 048, finding 3); the normal end of a band books them as lost first, so any here is a fault
            if goods is not None and goods.has([i])[0] and np.any(goods[i] != 0):
                w.invariant_failures.append(f"t={w.t}: goods left on ended band {i}'s row when it was released")
            w.band_rows.release(i)
            kept.discard(i)


def consolidate_groups(w):
    """Groups sharing a cell become one local population (a change of representation, not a social event)."""
    from . import groups
    first: dict[tuple, object] = {}
    from . import farming as _farming
    tables = _farming.land_tables(w) if hasattr(w, "farm_share") else None
    for b in w.living_bands():
        if b.mode != "group":
            continue
        # villages and foragers sharing land stay separate peoples (different ways of life, different stores)
        key = group_key(w, b, tables=tables)
        o = first.get(key)
        if o is None:
            first[key] = b
            continue
        n = w.groups.total(b.group)
        groups.merge_into(w, b, o)
        carry(w, b, o, "combined", n)                # one people now: it keeps what either part knew
        trade.move_share(w, b.id, o.id, 1.0)
        trade._unlink_all(w, b.id, joined=o.id)   # partnerships end, record kept (reviews 013, 015)
        o.store += b.store
        b.store = 0.0
        w.crop_store[o.id] += w.crop_store[b.id]     # the standing crop goes with the people
        w.crop_store[b.id] = 0.0
        land.move_crop_loss(w, b.id, o.id, 1.0)
        b.alive = False
        b.ended = w.t
        from . import disease
        disease.release(w, b.id)                     # its disease rows are freed (origins/rows.py)
        release_rows(w, b.id)                        # and its row in every other per-band array
        del b.trail[:-3]
        b.last_move = f"combined with {w.band_name(o)} (same land)"
        w.counts["consolidated"] = w.counts.get("consolidated", 0) + 1
        w.bands_changed()


def fold_distant(w):
    """Keep individuals under the threshold by folding the bands farthest from the focus."""
    from . import groups
    n_ind = len(w.alive_idx())
    if n_ind <= P.INDIVIDUAL_THRESHOLD:
        return
    xyz = w.planet.grid.xyz
    # Who is followed person by person depends only on the world, never on what the observer is watching:
    # bands farthest from the centres of rule (the seats of chiefdoms and states) fold first; before there are
    # any, those farthest from the people's first home.
    sizes = np.bincount(w.people.band[w.alive_idx()], minlength=w.next_band)
    seats = {p.seat for p in getattr(w, "polities", {}).values()
             if (p.alive and p.tier >= 1) or w.t < p.notable_until}   # kept for a while after a polity drops below a chiefdom,
    # or ends altogether while its seat lives on (until 13 Nov 2026 an ended polity's seat lost its memory: Codex, review 005)
    focus_cells = sorted({w.bands[s].cell for s in seats}) or [int(w.planet.start_cell)]
    fx = xyz[np.array(focus_cells)]
    focus = focus_cells[0]
    cands = [b for b in w.living_bands() if b.mode == "individual" and b.id not in seats]
    near = {b.id: float((fx @ xyz[b.cell]).max()) for b in cands}
    cands.sort(key=lambda b: (near[b.id], b.id))   # farthest from every centre first
    target = P.FOLD_TARGET * P.INDIVIDUAL_THRESHOLD
    folded = 0
    for b in cands:
        if n_ind <= target:
            break
        n_ind -= int(sizes[b.id])
        folded += int(sizes[b.id])
        groups.fold(w, b)
    if folded:
        w.event("fold", cell=focus, causes=[{"note": f"more than {P.INDIVIDUAL_THRESHOLD:,} individuals; "
                                                     f"{folded:,} people in distant bands now followed as groups"}],
                folded=folded)


def end_band(w, b, why, log=True):
    if b.mode == "group" and 0 <= b.group < w.groups.n and w.groups.active[b.group] and w.groups.total(b.group) > 0:
        # a band ends only when nobody is left in it, or after its people have been moved (merge): people left in an
        # ended band's group row would live on with no band (G4a, 5 December 2026)
        raise RuntimeError(f"band {b.id} would end ({why}) with {w.groups.total(b.group):.0f} people in its group row")
    b.alive = False
    if b.mode == "group" and b.group >= 0 and b.group < w.groups.n and w.groups.active[b.group]:
        G = w.groups                                     # an ended band's group row ends with it (Codex review 035)
        if G.total(b.group) <= 0:
            G.F[b.group] = 0
            G.M[b.group] = 0
            G.preg[b.group] = 0
            G.active[b.group] = False
    del b.trail[:-3]                  # ended bands keep only their last steps (memory)
    w.bands_changed()
    b.ended = w.t
    trade.band_ended(w, b.id)
    from . import disease
    disease.release(w, b.id)                           # its disease rows are freed (origins/rows.py)
    if getattr(w, "crop_store", None) is not None and b.id < len(w.crop_store):
        w.crop_store[b.id] = 0.0                       # fields nobody is left to harvest (not yet counted as food)
    land.drop_crop_loss(w, b.id)
    release_rows(w, b.id)                              # its row in every other per-band array (origins/rows.py)
    if b.store:
        w.ledger["spoiled"] += b.store
        b.store = 0.0
    if log:
        p = w.people
        # members who died (not those who were folded into a group, who are no longer followed one by one)
        dead = np.nonzero((p.band[:p.n] == b.id) & ~p.alive[:p.n] & (p.death[:p.n] >= 0))[0]
        causes = [{"note": why}]
        if len(dead):
            last = int(dead[np.argmax(p.death[dead])])
            causes.append({"death": last})
        w.event("band_extinct", cell=b.cell, band=b.id, causes=causes)


def reveal(w):
    nb = w.planet.grid.neighbours
    pending = [w.bands[i] for i in sorted(w.reveal_pending) if w.bands[i].alive]
    w.reveal_pending.clear()
    for b in pending:
        cells = [b.cell] + [int(x) for x in nb[b.cell] if x >= 0]
        for c in cells:
            if not w.known[c]:
                w.known[c] = True
                w.discovered_by[c] = b.id
                w.discovered_at[c] = w.t
