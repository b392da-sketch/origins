"""Evaluate gate G3 from the result files. Pass marks from docs/M3_SPECIFICATION_v1.md section 8.

This version covers the checks of behaviour 5 (the trial gate after M3 steps 3-4) and the re-check of M0-M2;
the conflict checks (6-8) are added with conflict.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from gates.g1_report import _spearman


def _load(out: Path):
    """The records, plain or published compressed (Codex review 049, 4), and only the records: not the files beside
    them (run_….detail.json.gz, run_….<array>.npz), which the glob run_w*_s*.json.gz also matched (Codex's recheck
    of review 049, finding 3)."""
    from gates.g4_report import _files, _read
    return [_read(f) for f in _files(out)]


def _series(log):
    """polity id -> list of (year, settlements, people, tier, seat cell)."""
    s = {}
    for r in log:
        s.setdefault(r[1], []).append((r[0], r[2], r[3], r[8], r[9] if len(r) > 9 else -1))
    return s


def _series_full(log):
    s = {}
    for r in log:
        s.setdefault(r[1], []).append(r)
    return s


def collapses(rec, min_settlements=10, held_years=50, window=100, drop=0.5):
    """Collapses of established large polities: a polity that held at least min_settlements for at least held_years
    lost at least `drop` of its people within `window` years of its peak (or ended within that time).
    Returns [(year, peak people, seat cell)]."""
    out = []
    for pid, rows in _series(rec["polity_log"]).items():
        rows.sort()
        # held: a continuous run of samples (10 years apart) at min_settlements or more, lasting held_years
        # (until 12 Nov 2026 the first and last large samples were compared, so two brief peaks 50 years apart
        # counted: found by Codex, review 001)
        longest, run, prev = 0, 0, None
        for y, n, ppl, tier, cell in rows:
            if n >= min_settlements:
                run = run + (y - prev) if prev is not None and y - prev <= 10 else 0
                prev = y
                longest = max(longest, run)
            else:
                run, prev = 0, None
        if longest < held_years:
            continue
        peak, peak_y, peak_cell = 0, None, -1
        for y, n, ppl, tier, cell in rows:
            if ppl > peak and n >= min_settlements:
                peak, peak_y, peak_cell = ppl, y, cell
        if peak_y is None:
            continue
        after = [(y, ppl) for y, n, ppl, tier, cell in rows if peak_y < y <= peak_y + window]
        last_y = rows[-1][0]
        fell = any(ppl < drop * peak for y, ppl in after)
        ended = last_y < peak_y + window and last_y < rec["completed_years"] - 20
        if fell or ended:
            out.append((peak_y, peak, peak_cell))
    return out


_COLS = {}


def _cols(log):
    """The polity log's years, people and seat cells as arrays, for the last log asked about (recovered() is asked
    once per collapse, and rebuilt the series of every polity each time: with a log of millions of rows, hours for
    the whole roster; Codex's recheck of review 049, finding 2)."""
    if _COLS.get("log") is not log:
        _COLS.clear()
        if hasattr(log, "arrays"):                       # a PolityLog table (gates/g4_report.py _table)
            from origins.sim.polity import PolityLog as PL
            ii = log.arrays()[0]
            col = PL.INTS.index
            y, ppl, c = ii[:, col(0)], ii[:, col(3)], ii[:, col(9)]
        else:
            y = np.array([r[0] for r in log], dtype=np.float64)
            ppl = np.array([r[3] for r in log], dtype=np.float64)
            c = np.array([r[9] if len(r) > 9 else -1 for r in log], dtype=np.int64)
        _COLS.update(log=log, y=y, ppl=ppl, c=c)
    return _COLS["y"], _COLS["ppl"], _COLS["c"]


def recovered(rec, col, xyz, spacing, within_years=1000, within_cells=4, share=0.5):
    """After a collapse, a polity of comparable size (share of the peak) with its seat nearby within the time. The
    rows that meet the time, size and seat conditions are found with arrays, and only they are measured, each as it
    was (the same angle, row by row), so the answer is that of the loop over every polity's rows."""
    y0, peak, cell = col
    if cell < 0:
        return False
    y, ppl, c = _cols(rec["polity_log"])
    cand = np.flatnonzero((y > y0 + 100) & (y <= y0 + within_years) & (ppl >= share * peak) & (c >= 0))
    for i in cand:
        ang = float(np.arccos(np.clip(xyz[int(c[i])] @ xyz[cell], -1, 1)))
        if ang / spacing <= within_cells:
            return True
    return False


def report(out: Path, records=None) -> str:
    """records: already-parsed results (G4's report passes its own without the G4-only fields; Codex review 037,
    finding 3)."""
    recs = records if records is not None else _load(out)
    allr = [r for r in recs if r.get("status") == "completed"]
    runs = [r for r in allr if r.get("institutions", True)]
    knock = [r for r in allr if not r.get("institutions", True)]
    L = []
    add = L.append
    add("# Gate G3 report — 'scale needs institutions; conflict has causes and costs'\n")
    planets = sorted({r["world_seed"] for r in runs})
    af = sorted({r.get("after_first", 6000) for r in allr})
    add(f"Histories: {len(runs)} with institutions on {len(planets)} planets, {len(knock)} with institutions "
        f"switched off. Each runs until {', '.join(f'{a:,}' for a in af)} years after its first farming village, "
        f"or to 30,000 years.\n")
    add("All rates are tunable starting values (origins/params.py), not measurements.\n")
    if not runs:
        return "\n".join(L)
    checks = []
    farm = [r for r in runs if r["first_village_year"] is not None]

    # 1 M0-M2 still hold: the G2 report on the histories with institutions (check 8 needs G2's no-storage runs)
    from gates.g2_report import report as g2report
    g2txt = g2report(None, records=[dict(r) for r in runs])   # shallow copies, no second parse (review 037)
    rows = [l for l in g2txt.splitlines() if l.startswith("| ") and not l.startswith("| Check") and "---" not in l]
    use = [l for l in rows if not l.startswith("| 8.") and not l.startswith("| 9.")]
    g2fail = [l.split("|")[1].strip() for l in use if "| FAIL |" in l]
    # an applicable G2 check without a verdict is unmeasured, not passed; a failure takes precedence (Codex's second
    # recheck of review 051, finding 1). Speed is reported only.
    g2none = [l.split("|")[1].strip() for l in use if "| — |" in l and "Speed" not in l]
    checks.append(("1. M0-M2 still hold", False if g2fail else (None if g2none else True),
                   "G2's checks on these histories: "
                   + ("failing: " + "; ".join(g2fail) if g2fail else ("unmeasured: " + "; ".join(g2none) if g2none
                                                                       else "all pass"))
                   + " (G2 check 8 needs no-storage histories, not run in G3; G2 check 9 is G3 check 9)"))

    # 2 polities form; states in some histories but not all
    with_chief = [r for r in farm if "simple chiefdom" in r["polity_firsts"]]
    with_state = [r for r in farm if "state" in r["polity_firsts"]]
    dates = [r["polity_firsts"]["simple chiefdom"] - r["first_village_year"] for r in with_chief]
    sdates = [r["polity_firsts"]["state"] - r["first_village_year"] for r in with_state]
    ok2 = bool(farm) and len(with_chief) >= 0.8 * len(farm) and 0 < len(with_state) < len(farm)
    checks.append(("2. Polities form; states in some histories", ok2,
                   f"chiefdoms in {len(with_chief)} of {len(farm)} histories with farming "
                   f"({_range_txt(dates)} years after the first village); states in {len(with_state)} "
                   f"({_range_txt(sdates)} years after) (pass: chiefdoms in at least 80%; states in some but not all)"))

    # 3 oversized polities break up: secession rate rises with overload
    pooled = {}
    rhos = []
    for r in runs:
        st = {int(k): v for k, v in r["sec_stats"].items()}
        for k, (my, s) in st.items():
            a = pooled.setdefault(k, [0, 0])
            a[0] += my
            a[1] += s
        ks = [k for k in sorted(st) if st[k][0] >= 20]
        if len(ks) >= 3:
            rhos.append(_spearman(np.array(ks, float), np.array([st[k][1] / st[k][0] for k in ks])))
    rate = {k: v[1] / v[0] for k, v in sorted(pooled.items()) if v[0] >= 50}
    base = rate.get(0, 0.0)
    over = [v for k, v in rate.items() if k >= 2]
    ok3 = bool(rhos) and float(np.median(rhos)) > 0.3 and bool(over) and float(np.mean(over)) > 2 * base
    checks.append(("3. Oversized polities break up", ok3,
                   "yearly secession rate per member by overload (load ÷ capacity − 1, in quarters): "
                   + ", ".join(f"{k / 4:.2f}+: {v:.3f}" for k, v in list(rate.items())[:8])
                   + f"; rank correlation per history: median {np.median(rhos) if rhos else float('nan'):.2f} "
                     f"({len(rhos)} histories) (pass: clearly positive, and overloaded polities lose members at "
                     f"least twice as often)"))

    # 4 collapse in some histories; recovery after it
    from origins.worldgen import generate
    cache = {}
    n_col, n_rec, with_col = 0, 0, 0
    for r in with_chief:
        cols = collapses(r)
        if cols:
            with_col += 1
        if r["world_seed"] not in cache:
            g = generate(r["world_seed"]).grid
            cache[r["world_seed"]] = (g.xyz, np.sqrt(g.cell_area_km2) / g.radius_km)
        xyz, sp = cache[r["world_seed"]]
        for c in cols:
            if c[0] + 1000 > r["completed_years"]:
                continue                    # too late in the history to see a recovery
            n_col += 1
            n_rec += recovered(r, c, xyz, sp)
    share = with_col / max(len(with_chief), 1)
    # upper mark of 90% dropped (Ben, 11 Nov 2026); recovery after at least half of collapses still required
    # (until 12 Nov 2026 the recovery condition had been left inside the comment by mistake: found by Codex, review 001)
    ok4 = with_chief and 0.2 <= share and n_col > 0 and n_rec >= 0.5 * n_col
    # collapses and recoveries are read from the polity log's rows: where the log was cut, they are not measured
    # (Codex recheck of review 046, finding 1: a cut log turned this check from PASS to FAIL)
    cut4 = [r for r in with_chief if r.get("polity_log_coverage", {}).get("truncated")]
    if cut4:
        ok4 = None
    checks.append(("4. Collapse happens, and recovery follows", ok4,
                   (f"NOT MEASURED: the polity log was cut in {len(cut4)} histories (earliest kept year "
                    + ", ".join(f"w{r['world_seed']}s{r['run_seed']} {r['polity_log_coverage']['from_year']}"
                                for r in cut4) + "). " if cut4 else "") +
                   f"at least one collapse (a polity that held 10+ settlements for 50+ years losing half its people "
                   f"within a century) in {with_col} of {len(with_chief)} histories with chiefdoms; recovery (a polity "
                   f"of at least half that size seated within 4 cells within 1,000 years) after {n_rec} of {n_col} "
                   f"collapses (pass: collapses in at least 20% of histories; recovery after at least half. The upper mark of 90% was dropped by Ben's decision of 11 November 2026)"))

    # 5 no institutions, no large polities
    def largest(r):
        return max((row[2] for row in r["polity_log"]), default=0)
    big = [largest(r) for r in farm]
    kfarm = [r for r in knock if r["first_village_year"] is not None]
    kbig = [largest(r) for r in kfarm]
    kstates = sum("state" in r["polity_firsts"] for r in kfarm)
    ok5 = bool(kfarm) and bool(big) and float(np.median(kbig)) < 0.25 * float(np.median(big)) and kstates == 0
    checks.append(("5. No institutions, no large polities", ok5,
                   f"largest polity (settlements): median {np.median(big) if big else 0:.0f} with institutions "
                   f"({_range_txt(big)}), {np.median(kbig) if kbig else 0:.0f} without ({_range_txt(kbig)}, "
                   f"{len(kfarm)} histories with farming); states without institutions: {kstates} "
                   f"(pass: median under a quarter, no states)"))

    # not a check: how long polities stay large (for the analysis of check 5)
    def held(r, n=10):
        """Longest observed span (first to last of consecutive samples, 10 years apart) in which one polity holds
        n+ settlements, as collapses() measures it; and polity-years at n+ (10 per sample, an approximation).
        (Until 13 November 2026 each run started at 10, adding a decade to every span: found by Codex, review 004.)"""
        longest, total = 0, 0
        for rows in _series(r["polity_log"]).values():
            yrs = sorted(y for y, s, *_ in rows if s >= n)
            total += 10 * len(yrs)
            run, prev = 0, None
            for y in yrs:
                run = run + (y - prev) if prev is not None and y - prev <= 10 else 0
                longest, prev = max(longest, run), y
        return longest, total
    hi = [held(r) for r in farm]
    hk = [held(r) for r in kfarm]
    if hi and hk:
        checks.append(("5b. How long polities stay large (no mark)", None,
                       f"longest time one polity held 10+ settlements: median {np.median([h[0] for h in hi]):,.0f} "
                       f"years with institutions ({_range_txt([h[0] for h in hi])}), "
                       f"{np.median([h[0] for h in hk]):,.0f} without ({_range_txt([h[0] for h in hk])}); "
                       f"polity-years at 10+ settlements per history: median {np.median([h[1] for h in hi]):,.0f} with, "
                       f"{np.median([h[1] for h in hk]):,.0f} without"))

    # 6 conflict rises with scarcity and proximity
    def rates(key):
        pooled = {}
        for x in allr:
            for b, (n, k) in x.get("war_stats", {}).get(key, {}).items():
                a = pooled.setdefault(int(b), [0, 0])
                a[0] += n
                a[1] += k
        return {b: v[1] / v[0] for b, v in sorted(pooled.items()) if v[0] >= 100}
    rs, rd = rates("scarcity"), rates("distance")
    have6 = any(x.get("war_stats") for x in allr)
    up_s = bool(rs) and 0 in rs and len(rs) >= 2 and float(np.mean([v for k, v in rs.items() if k >= 1])) > 1.5 * rs[0]
    vals_d = [rd[k] for k in sorted(rd)]
    down_d = len(vals_d) >= 2 and all(a_ > b_ for a_, b_ in zip(vals_d, vals_d[1:]))
    ok6 = have6 and up_s and down_d
    checks.append(("6. Conflict rises with scarcity and proximity", ok6 if have6 else None,
                   "chance of war per side and neighbour weighed, by scarcity (quarters): "
                   + ", ".join(f"{b / 4:.2f}+: {v:.3f}" for b, v in rs.items())
                   + "; by distance (cells): " + ", ".join(f"{b}: {v:.3f}" for b, v in rd.items())
                   + " (pass: pressed sides at least 1.5 times as warlike as unpressed ones; war falling with "
                     "each cell of distance). Note: both enter the chance of war by rule, so this checks the bookkeeping; "
                     f"check 8 and the collapse checks test what follows from war"))

    # 7 conflict has costs
    shares = []
    for x in allr:
        ds = x.get("deaths_since_village")
        if not ds:
            continue
        war = ds["by_cause"].get("killed in war", 0)
        adult = sum(ds["by_age"][4:])            # deaths at 15 and over (age groups 0, 1-4, 5-9, 10-14 excluded)
        if adult > 0:
            shares.append(war / adult)
    losers = [r_ for x in allr for r_ in x.get("war_log", []) if r_[7] > 0]
    # the shares are upper bounds on the adult share (war deaths at any age over deaths at 15+): one below the lower
    # limits establishes a FAIL; one within the band establishes nothing (Codex's recheck of review 051, finding 5)
    ok7 = (False if min(shares) < 0.02 or float(np.median(shares)) < 0.05 else None) if shares else None
    checks.append(("7. Conflict has costs", ok7,
                   f"deaths in war after the first farming village (at any age; war can kill girls from 10), as a "
                   f"share of deaths at 15 and over, so an upper bound on the adult share (Codex review 051): "
                   f"{_range_txt([round(s, 3) for s in shares])} (median {np.median(shares) if shares else 0:.3f}); "
                   f"{len(losers):,} sampled wars the attacker won, each taking stores, captives or settlements "
                   f"(pass: 2–30%, median 5–25%; plausibility guide 12–16% of adult deaths among foragers, Bowles 2009)"))

    # 8 conquest builds empires that are hard to hold
    life, ext = [], []
    n_emp = 0
    for x in runs:
        if x.get("polity_lifetimes") is not None and "polity_lifetimes_fields" in x:
            # whole lives, including years the capped log no longer holds (Codex review 046, finding 6)
            for _pid, y0, y1, nrows, sratio, emp in x["polity_lifetimes"]:
                if not emp:
                    continue
                n_emp += 1
                if y1 >= x["completed_years"] - 20:
                    continue                # still standing at the end: duration unknown
                life.append(y1 - y0)
                ext.append(sratio / max(nrows, 1))
            continue
        for pid, rows_ in _series_full(x["polity_log"]).items():
            if not any(rw[10] >= 2 and rw[11] >= 1 for rw in rows_ if len(rw) > 11):
                continue
            n_emp += 1
            ys = [rw[0] for rw in rows_]
            span = max(ys) - min(ys)
            if max(ys) >= x["completed_years"] - 20:
                continue                    # still standing at the end: duration unknown
            life.append(span)
            ext.append(float(np.mean([rw[5] / max(rw[6], 1e-9) for rw in rows_])))
    rho_e = _spearman(np.array(ext), np.array(life, float)) if len(life) >= 5 else float("nan")
    ok8 = n_emp > 0 and len(life) >= 5 and rho_e < -0.1
    checks.append(("8. Conquest builds empires that are hard to hold", ok8 if n_emp else None,
                   f"{n_emp} empires (polities holding conquered settlements of another language) across the "
                   f"histories; for the {len(life)} that ended, rank correlation of duration with mean overextension "
                   f"(load ÷ capacity): {rho_e:.2f} (pass: clearly negative)"))

    # 9 inequality rises with scarce land and herds (wording changed by Ben, 12 November 2026, from "inequality
    # compounds with time"; Kohler et al. 2017 find inequality kept rising only where draft animals let advantage
    # compound, and Borgerhoff Mulder et al. 2009 that land and livestock are the most heritable wealth).
    # The level must also be plausible: median Gini of farming villages 0.25-0.55 (agriculturalists 0.48,
    # pastoralists 0.42, Borgerhoff Mulder et al. 2009; house sizes 0.27-0.35, Kohler et al. 2017).
    rc, ra, rt, lev = [], [], [], []
    for r in farm:
        g = np.array(r["gini_log"], dtype=float)
        if len(g) < 10:
            continue
        lev.append(float(np.median(g[:, 2])))
        rt.append(_spearman(g[:, 5], g[:, 2]))
        if g.shape[1] >= 8:
            if np.ptp(g[:, 6]) > 0:
                rc.append(_spearman(g[:, 6], g[:, 2]))
            if np.ptp(g[:, 7]) > 0:
                ra.append(_spearman(g[:, 7], g[:, 2]))
    if rc and ra:
        ok9 = np.nanmedian(rc) > 0.2 and np.nanmedian(ra) > 0.2 and 0.25 <= np.median(lev) <= 0.55
        ev9 = (f"rank correlation of household inequality (Gini) with land scarcity: median {np.nanmedian(rc):.2f} "
               f"({len(rc)} histories); with the share of farming in herds: median {np.nanmedian(ra):.2f} "
               f"({len(ra)}); median Gini of farming villages {np.median(lev):.2f} ({min(lev):.2f}–{max(lev):.2f}); "
               f"with years farmed (no mark): {np.nanmedian(rt):.2f}")
    else:
        ok9, ev9 = None, "land scarcity and herds not recorded in these histories (records before 12 November 2026)"
    checks.append(("9. Inequality rises with scarce land and herds", ok9, ev9
                   + " (pass: both correlations clearly positive (median above 0.2), and median Gini 0.25-0.55)"))

    loops = [rr.get("polity_chain_loops") for rr in allr if rr.get("polity_chain_loops") is not None]
    # 10 traceable
    chk = sum(r["polity_explain_checked"] for r in allr)
    res = sum(r["polity_explain_resolvable"] for r in allr)
    checks.append(("10. Traceable", chk == res and chk > 0 and not any(loops),
                   f"{res:,} of {chk:,} sampled polity events (founding, joining, secession, succession, "
                   f"institutions, tiers) have complete cause chains"
                   + (f"; chains of rule that loop at the end of a history: {sum(loops)} in {len(loops)} histories"
                      if loops else "")))

    # 11 variation
    var = []
    for ws in planets:
        rs = [r for r in farm if r["world_seed"] == ws]
        if rs:
            var.append(f"planet {ws}: polities {_range_txt([r['polities_total'] for r in rs])}, largest "
                       f"{_range_txt([largest(r) for r in rs])} settlements")
    checks.append(("11. Same rules, different histories", None, "; ".join(var)))
    secs = [r["seconds"] for r in allr]
    checks.append(("12. Speed", None, f"histories ran {min(r['completed_years'] for r in allr):,}–"
                                      f"{max(r['completed_years'] for r in allr):,} years in "
                                      f"{min(secs) / 3600:.1f}–{max(secs) / 3600:.1f} h of computing "
                                      f"(median {np.median(secs) / 3600:.1f} h)"))

    add("| Check | Result | Evidence |")
    add("|---|---|---|")
    for name, ok, ev in checks:
        add(f"| {name} | {'—' if ok is None else 'PASS' if ok else 'FAIL'} | {ev} |")
    add("\n## G2 checks on these histories\n")
    add("\n".join(l for l in g2txt.splitlines() if l.startswith("|")))
    return "\n".join(L)


def _range_txt(x) -> str:
    x = [v for v in x if v is not None]
    if not x:
        return "none"
    return f"{min(x):,}–{max(x):,}" if min(x) != max(x) else f"{min(x):,}"
