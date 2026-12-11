"""Evaluate gate G4a from the result files. Checks and pass marks: docs/M4_SPECIFICATION_v1.md section 9; how each is
measured: docs/G4A_GATE_PLAN.md (approved by Ben, 21 November 2026, with the review-034 decisions). All rates in the
simulation are tunable starting values, not measurements.

Ben's readings (21 November 2026): "falls clearly" (check 6) is below half the main arm's median; "most histories" is
two thirds of those where a check can be measured; a check counts as measured only if at least half the histories can
measure it (MIN_COVERAGE). Check 10: a disease persists if a spell on a cell lasts PERSIST_YEARS or more; herds and
dense populations meet in a spell-year with HERDERS or more herding on the cell and AROUND or more people around.

A check is PASS or FAIL only when it is measured; otherwise "—" with the reason, never a pass by default (Codex
review 034).
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np

from gates.g1_report import _ranks, _spearman
from origins import params as _P

MOST = 2 / 3                    # "most histories" (Ben, 21 November 2026)
MIN_COVERAGE = 0.5              # a check is measured only if at least half the histories can measure it (Ben, 21 Nov)
KNOCK_SHARE = 0.5               # check 6: the knock-out's median below this share of the main arm's (Ben, 21 Nov 2026)
from gates.g3 import SPELL_PERSIST_YEARS as PERSIST_YEARS   # noqa: E402 (check 10: Ben, 21 November 2026)
from gates.g3 import SPELL_HERDERS as HERDERS, SPELL_AROUND as AROUND   # noqa: E402 (counted in the record)
CENSUS_YEARS = 100
DZ_RETIRE = _P.DZ_RETIRE_YEARS  # for the text (Ben, 21 November 2026)
REQUIRED_CHAINS = ("invention", "loss", "adoption", "goods arrival", "gift exchange", "trade route", "help in need",
                   "new disease", "outbreak", "land and hunger", "land and moves", "place name")


def _read(f: Path):
    """One result, plain or as published compressed (results over 90 MiB are gzipped: Codex review 049, finding 4),
    its polity rows held as a table (_table) and its other long lists of rows on disk until read (_OnDisk)."""
    if f.name.endswith(".gz"):
        import gzip
        with gzip.open(f, "rt") as g:
            return _on_disk(_table(json.load(g)))
    return _on_disk(_table(json.loads(f.read_text())))


def _table(r):
    """The record's polity rows as a table that reads back as the same rows (origins/sim/polity.py PolityLog: whole
    numbers as int, load and capacity as float, rows of 10 values kept at 10), rather than lists: the largest part of
    a planet-4 record once read, 147 MB as lists at year 11,113 (Codex review 049, finding 1: the report holds every
    record at once)."""
    rows = r.get("polity_log")
    if not isinstance(rows, list) or len(rows) < 1000 or any(len(x) not in (10, 12) for x in rows):
        return r
    from origins.sim.polity import PolityLog as PL
    wd = np.fromiter((len(x) for x in rows), dtype=np.int8, count=len(rows))
    full = [x if len(x) == 12 else x + [0, 0] for x in rows]

    def ints():
        return np.array([[x[k] for k in PL.INTS] for x in full], dtype=np.int64)

    def floats():
        return np.array([[x[k] for k in PL.FLOATS] for x in full], dtype=np.float64)
    t = PL.from_arrays(ints, floats, wd)
    if any(a != b for a, b in zip(t, rows)):              # (a row that a table cannot hold exactly stays a list)
        return r
    r["polity_log"] = t
    return r


ON_DISK_ROWS = 50_000          # parts with more rows than this wait on disk until read (_OnDisk)


class _OnDisk:
    """A long list of rows from a record, kept in a file until it is read: iterating reads it whole each time, and
    nothing of it stays in memory between readings (Codex review 049, finding 1: the report holds all 100 records
    while each check reads one part of each in turn). The report only iterates these parts (and asks their length);
    shorter parts, and parts read as arrays (spec_log, gini_log), stay in memory."""

    def __init__(self, rows):
        import pickle
        import tempfile
        global _DISK
        if _DISK is None:
            import atexit
            import shutil
            _DISK = tempfile.mkdtemp(prefix="origins-report-")
            atexit.register(shutil.rmtree, _DISK, True)
        fd, self.path = tempfile.mkstemp(dir=_DISK, suffix=".pkl")
        with os.fdopen(fd, "wb") as f:
            pickle.dump(rows, f, protocol=pickle.HIGHEST_PROTOCOL)
        self.n = len(rows)

    def __len__(self):
        return self.n

    def __bool__(self):
        return self.n > 0

    def __iter__(self):
        import pickle
        with open(self.path, "rb") as f:
            rows = pickle.load(f)
        yield from rows


_DISK = None


def _on_disk(r):
    """The record with its long lists of rows on disk (_OnDisk)."""
    for k, v in list(r.items()):
        if isinstance(v, list) and len(v) > ON_DISK_ROWS and k not in ("spec_log", "gini_log", "demog"):
            r[k] = _OnDisk(v)
    return r


def _files(out: Path):
    """The records: run_w<planet>_s<seed>[_<arm>].json, or .json.gz as published; not the files beside a record
    (<record>.detail.json.gz, <record>.<array>.npz: Codex review 049, finding 3)."""
    import re
    pat = re.compile(r"run_w\d+_s\d+(_[a-z0-9]+)?\.json(\.gz)?")
    return sorted(f for f in out.glob("run_w*_s*.json*") if pat.fullmatch(f.name))


def _load(out: Path):
    return [_read(f) for f in _files(out)]


def _med(x):
    x = [v for v in x if v is not None and not (isinstance(v, float) and np.isnan(v))]
    return float(np.median(x)) if x else float("nan")


def _verdict(flags, n_hist):
    """(PASS/FAIL/None, text): two thirds of the measurable histories, if at least half the histories are measurable."""
    m = [f for f in flags if f is not None]
    if not m or len(m) < MIN_COVERAGE * n_hist:
        return None, f"measurable in {len(m)} of {n_hist} histories (needs at least half)"
    return sum(m) >= MOST * len(m), f"{sum(m)} of {len(m)} measurable histories (of {n_hist})"


def _rows(r):
    """Census rows that cover a whole century: the band lived to the next census and the century ended before the
    history did (Codex review 034, finding 5)."""
    end = r.get("end_year", 10 ** 9)
    return [row for row in r.get("census", []) if row[-1] is True and row[0] + CENSUS_YEARS <= end]


def _by_century(r):
    """({(band, century): inventions}, {(band, century): practised losses}): from the record's counts for the
    band-centuries its census covers (gates/g4.py census_counts; Codex review 049, finding 3), or from the rows of
    older records."""
    if "census_counts" in r:
        inv, lost = {}, {}
        for y, b, ni, nl in r["census_counts"]:
            if ni:
                inv[(b, y)] = ni
            if nl:
                lost[(b, y)] = nl
        return inv, lost
    inv, lost = {}, {}
    for y, b, t in r.get("inventions_by_band", []):
        inv[(b, (y // CENSUS_YEARS) * CENSUS_YEARS)] = inv.get((b, (y // CENSUS_YEARS) * CENSUS_YEARS), 0) + 1
    for y, b, t, practised, _c in r.get("losses_by_band", []):
        if practised:
            key = (b, (y // CENSUS_YEARS) * CENSUS_YEARS)
            lost[key] = lost.get(key, 0) + 1
    return inv, lost


def invention_rho(r, col):
    """Spearman over whole band-centuries: inventions in the century against census column col (3 connected people,
    5 mean need of what it could invent); foragers and farmers apart (farm share 0.5). Rows with nothing it could
    invent are left out."""
    inv = _by_century(r)[0]
    xs, ys, farm = [], [], []
    for row in _rows(r):
        if row[6] <= 0 or row[col] is None:
            continue
        xs.append(row[col])
        ys.append(inv.get((row[1], row[0]), 0))
        farm.append(row[8] >= 0.5)
    xs, ys, farm = np.array(xs, float), np.array(ys, float), np.array(farm, dtype=bool)
    if len(xs) < 20 or ys.sum() == 0:
        return float("nan"), float("nan"), float("nan"), len(xs)
    sp = lambda m: _spearman(xs[m], ys[m]) if m.sum() >= 20 and ys[m].sum() > 0 else float("nan")   # noqa: E731
    return _spearman(xs, ys), sp(~farm), sp(farm), len(xs)


def invention_ceiling(r, col=3):
    """The highest Spearman check 2 could give on this record: the same two rank distributions (connected people,
    inventions per scored band-century) put in the same order. Few inventions mean many tied zeros, which caps it."""
    inv = _by_century(r)[0]
    xs, ys = [], []
    for row in _rows(r):
        if row[6] <= 0 or row[col] is None:
            continue
        xs.append(row[col])
        ys.append(inv.get((row[1], row[0]), 0))
    if len(xs) < 20 or sum(ys) == 0:
        return float("nan")
    rx, ry = np.sort(_ranks(np.array(xs, float))), np.sort(_ranks(np.array(ys, float)))
    return float(np.corrcoef(rx, ry)[0, 1])


def loss_by_reach(r):
    """Henrich-kind losses (practised, for want of skill) per whole band-century, by fifth of connected people (equal
    counts; empty fifths dropped), and the change in techniques known against the change in connected people
    between consecutive censuses of the same band (knowledge falls where contact falls)."""
    lost = _by_century(r)[1]
    rows = _rows(r)
    if len(rows) < 50:
        return None, float("nan"), float("nan"), 0
    reach = np.array([row[3] for row in rows], float)
    rate = np.array([lost.get((row[1], row[0]), 0) for row in rows], float)
    order = np.argsort(reach, kind="stable")
    fifths = np.array_split(order, 5)
    rates = [float(rate[f].mean()) for f in fifths if len(f)]
    by = {}
    for row in r.get("census", []):
        by.setdefault(row[1], []).append(row)
    dr, dk = [], []
    for b, rs in by.items():
        rs.sort(key=lambda x: x[0])
        for a, c in zip(rs, rs[1:]):
            if c[0] - a[0] == CENSUS_YEARS:
                dr.append(np.log1p(c[3]) - np.log1p(a[3]))
                dk.append(c[7] - a[7])
    rk = _spearman(dr, dk) if len(dr) >= 20 else float("nan")
    return rates, _spearman(np.arange(len(rates)), rates), rk, int(rate.sum())


# fields only G4a's record has: left out when G3's (and through it G2's) report reads the same records, so they are
# not written and parsed again (Codex review 037, finding 3)
G4_ONLY = ("census", "census_fields", "chains", "chains_fields", "first_adoptions", "first_adoptions_fields",
           "first_invention", "goods_falloff", "help_by_year", "help_fields", "inventions_by_band", "land_cells",
           "census_counts", "census_counts_fields", "disease_contact", "disease_spell_tally",
           "land_cells_fields", "land_events", "land_exposure", "learned_share", "learned_share_fields",
           "losses_by_band", "writing_log", "writing_inventions")


def _g3(runs):
    from gates.g3_report import report as g3report
    return g3report(None, records=[{k: v for k, v in r.items() if k not in G4_ONLY} for r in runs])


def roster(out: Path, recs):
    """The histories the request asked for (request.json beside the results, as the workflow puts it) against those
    that arrived completed. Returns (expected, missing, incomplete) as names "w<planet>_s<seed>[_<arm>]"; expected is
    None without a request (Codex review 037, finding 1: a history must not drop out of the denominator unseen)."""
    def name(ws, rs, arm):
        return f"w{ws}_s{rs}" + (f"_{arm}" if arm else "")
    got = {name(r["world_seed"], r["run_seed"], r.get("arm") or "") for r in recs if r.get("status") == "completed"}
    inc = sorted(name(r["world_seed"], r["run_seed"], r.get("arm") or "") for r in recs
                 if r.get("status") != "completed")
    req = out / "request.json"
    if not req.exists():
        return None, [], inc
    from gates.plan import _plan
    exp = set()
    for j in _plan(json.loads(req.read_text()))["include"]:
        if j["kind"] == "run" or (j["kind"].startswith("run_") and j["kind"] not in ("run_nostore", "run_noinst")):
            exp.add(name(j["ws"], j["rs"], j["kind"][4:] if j["kind"] != "run" else ""))
    return sorted(exp), sorted(exp - got), inc


INCOMPLETE = {"flag": False}


def _ident(r):
    return f"w{r['world_seed']}_s{r['run_seed']}" + (f"_{r['arm']}" if r.get("arm") else "")


def select(recs, exp):
    """The completed records the checks use: one per history, and, with a request, only requested histories (Codex
    review 046, finding 5: a duplicate or an unrequested record was counted beside a roster that said all was well).
    Returns (records, duplicated names, unrequested names)."""
    done = [r for r in recs if r.get("status") == "completed"]
    seen, dup = {}, set()
    for r in done:
        k = _ident(r)
        if k in seen:
            dup.add(k)
        seen.setdefault(k, r)
    extra = sorted(k for k in seen if exp is not None and k not in exp)
    keep = [r for k, r in seen.items() if k not in dup and (exp is None or k in exp)]
    return keep, sorted(dup), extra


def goods_flag(r, rf=None):
    """Check 7's goods half for one history: every good whose source the planet has must be measured (five distances
    or more and a defined correlation) and fall with distance; otherwise unmeasured, not failed or passed (Codex
    review 046, finding 4)."""
    fo = r.get("goods_falloff", {})
    ok_goods = []
    for g in r.get("goods_sources", ["fine_stone", "salt", "shell"]):
        b = fo.get(g)
        x = _spearman([int(k) for k in b], [b[k][1] for k in b]) if b and len(b) >= 5 else float("nan")
        if not np.isnan(x) and rf is not None:
            rf.setdefault(g, []).append(x)
        ok_goods.append(None if np.isnan(x) else x < 0)
    return all(ok_goods) if ok_goods and None not in ok_goods else None


def land_flag(r, det=None):
    """Check 9 for one history: yields, game and (where any dry land was irrigated) salt all measured and in the
    expected direction, and land-linked hunger and moves or abandoned fields; otherwise unmeasured (review 046, 4)."""
    cells = r.get("land_cells", [])
    if not cells:
        return None
    # fields: 0 cell, 1 lived, 2 fertility, 3 salt, 4 slow game, 5 fast game, 6 forest, 7 crop factor first,
    # 8 last, 9 years cropped, 10 years irrigated, 11 village years, 12 unbroken, 13 hunting pressure,
    # 14 years hunted, 15 rain

    def sign(x, positive):                     # an undefined correlation is unmeasured, not a failure
        return None if np.isnan(x) else (x > 0 if positive else x < 0)
    crop = [c for c in cells if c[9] >= 20 and c[7] is not None]
    y_ok = None
    if len(crop) >= 10:
        y_s = sign(_spearman([c[9] for c in crop], [c[8] for c in crop]), False)
        y_ok = None if y_s is None else bool(y_s and np.mean([c[8] < c[7] for c in crop]) > 0.5)
    dry = [c for c in cells if c[10] > 0 and c[15] < 500]
    s_ok = sign(_spearman([c[10] for c in dry], [c[3] for c in dry]), True) if len(dry) >= 5 else None
    hunted = [c for c in cells if c[13] is not None and c[14] >= 20]
    g_ok = sign(_spearman([c[13] for c in hunted], [c[4] for c in hunted]), False) if len(hunted) >= 10 else None
    ev = r.get("land_events", {})
    happened = ev.get("land_hunger", 0) > 0 and (ev.get("land_move", 0) + ev.get("land_abandoned", 0)) > 0
    if det is not None:
        det["yield"].append(y_ok)
        det["salt"].append(s_ok)
        det["game"].append(g_ok)
    # salt is required where any dry land was irrigated: too few such cells leave the history unmeasured (one dry
    # irrigated cell had passed with salt "in 0 of 0")
    if y_ok is None or g_ok is None or (dry and s_ok is None):
        return None
    return bool(y_ok and g_ok and (s_ok if dry else True) and happened)


def report(out: Path) -> str:
    recs = _load(out)
    exp, missing, inc = roster(out, recs)
    allr, dup, extra = select(recs, None if exp is None else set(exp))
    # a requested history recorded twice is not counted: the gate is incomplete; an unrequested one is only left out
    # (Codex recheck of review 046, finding 4)
    dup_req = [k for k in dup if exp is None or k in set(exp)]
    missing = sorted(set(missing) | set(dup_req))
    del recs
    runs = [r for r in allr if not r.get("arm")]
    arms = {}
    for r in allr:
        if r.get("arm"):
            arms.setdefault(r["arm"], []).append(r)
    n = len(runs)
    L = []
    add = L.append
    add("# Gate G4a report — 'knowledge and exchange'\n")
    INCOMPLETE["flag"] = bool(missing)
    if exp is None:
        add("**Roster not checked:** no request.json beside the results.\n")
    elif missing:
        add(f"**GATE INCOMPLETE: {len(missing)} of {len(exp)} requested histories did not complete:** "
            + ", ".join(missing) + (f" (stopped unfinished: {', '.join(inc)})" if inc else "")
            + ". The checks below cover only the completed histories and are not a gate verdict.\n")
    else:
        add(f"Roster: all {len(exp)} requested histories completed.\n")
    if dup_req:
        add(f"**Recorded more than once, left out and counted as missing:** {', '.join(dup_req)}.\n")
    if extra:
        add(f"**Not in the request, left out:** {', '.join(extra)}.\n")
    add(f"Main histories: {n} on {len(sorted({r['world_seed'] for r in runs}))} planets. Arms: "
        + (", ".join(f"{a} {len(v)}" for a, v in sorted(arms.items())) or "none")
        + ". All rates are tunable starting values (origins/params.py), not measurements.\n")
    if not runs:
        return "\n".join(L)
    checks = []

    # 1 M0-M3 still hold: G3's own table; a check without a verdict is unmeasured, not passed (finding 4)
    g3txt = _g3(runs)
    main = g3txt.split("\n## G2 checks")[0]
    rows = [l for l in main.splitlines() if l.startswith("| ") and not l.startswith("| Check") and "---" not in l]
    waived = {"5": "needs no-institution histories, not run in G4a (waived in G3 run 3 too)"}
    nomark = {"11", "12"}
    fails, unmeasured = [], []
    for l in rows:
        name = l.split("|")[1].strip()
        num = name.split(".")[0]
        res = l.split("|")[2].strip()
        if num in waived or num in nomark:
            continue
        if res == "FAIL":
            fails.append(name)
        elif res != "PASS":
            unmeasured.append(name)
    ok1 = False if fails else (None if unmeasured else True)
    checks.append(("1. M0-M3 still hold", ok1,
                   "G3's checks on these histories (each carrying G2's, and G2's carrying M0-M1's survival, accounting "
                   "and cause chains): " + ("failing: " + "; ".join(fails) if fails else "none failing")
                   + ("; without a verdict: " + "; ".join(unmeasured) if unmeasured else "")
                   + ". Not re-measured: G3 check 5 (" + waived["5"] + "). Carried forward from M3: check 9's herd half "
                   "(see G3's check 9 below). M1's carried-forward items are re-measured beside the checks."))

    # 2 innovation tracks connected population; 3 need beside it (finding 5)
    rho2 = [invention_rho(r, 3) for r in runs]
    rho3 = [invention_rho(r, 5) for r in runs]
    meas2 = [x[0] for x in rho2 if not np.isnan(x[0])]
    ceil2 = [c for c in (invention_ceiling(x) for x in runs) if not np.isnan(c)]
    m2 = _med(meas2)
    ok2 = (m2 > 0.3) if len(meas2) >= MIN_COVERAGE * n else None
    checks.append(("2. Innovation tracks connected population", ok2,
                   f"median Spearman, over whole band-centuries, of inventions with the connected people invention "
                   f"uses: {m2:+.4f} in {len(meas2)} of {n} measurable histories (foragers {_med([x[1] for x in rho2]):+.4f}, "
                   f"farmers {_med([x[2] for x in rho2]):+.4f}) (pass: median above 0.3)"
                   + (f"; the highest this run's rank distributions allow, per history, is a median of {_med(ceil2):+.4f} "
                      f"(largest {max(ceil2):+.4f}), so the mark could not be reached here (Codex review 051, finding 2)"
                      if ceil2 and max(ceil2) < 0.3 else "")))
    checks.append(("3. Risk matters too, or doesn't (no mark)", None,
                   f"median Spearman of inventions with the mean need of what the band could invent: "
                   f"{_med([x[0] for x in rho3]):.2f} (foragers {_med([x[1] for x in rho3]):.2f}, farmers "
                   f"{_med([x[2] for x in rho3]):.2f})"))

    # 4 diffusion follows contact (finding 6)
    shares, rhos4 = [], []
    for r in runs:
        s = [o / k for _b, k, o in r.get("learned_share", []) if k]
        shares.append(_med(s) if len(s) >= 10 else None)
        per = {}
        for row in r.get("first_adoptions", []):
            steps, after = row[4], row[6]
            if steps is not None and after is not None:
                per.setdefault(row[2], []).append((steps, after))
        tr = [_spearman([a for a, _ in v], [b for _, b in v]) for v in per.values() if len(v) >= 10]
        rhos4.append(_med(tr) if tr else None)
    m4a = _med(shares)
    ok4a = (m4a > 0.6) if sum(x is not None for x in shares) >= MIN_COVERAGE * n else None
    ok4b, t4b = _verdict([None if x is None or np.isnan(x) else x > 0 for x in rhos4], n)
    ok4 = None if ok4a is None or ok4b is None else (ok4a and ok4b)
    checks.append(("4. Diffusion follows contact", ok4,
                   f"(a) median share of a people's techniques that its line last acquired from others (recorded "
                   f"acquisitions; lost and relearned counts as learned): {m4a:.2f} (pass: above 0.6); (b) time to "
                   f"reach a people rises with transmission steps from an invention, through any route (contact, "
                   f"partners, trade, migrants, captives), in {t4b} (median per-technique Spearman {_med(rhos4):.2f}; "
                   f"pass: most)"))

    # 5 isolation causes loss (finding 6)
    flags, rq_all, rk_all = [], [], []
    for r in runs:
        rates, rq, rk, nloss = loss_by_reach(r)
        if rates is None or np.isnan(rq) or np.isnan(rk):
            flags.append(None)
            continue
        flags.append(nloss > 0 and rq < 0 and rk > 0)
        rq_all.append(rq)
        rk_all.append(rk)
    ok5, t5 = _verdict(flags, n)
    checks.append(("5. Isolation causes loss", ok5,
                   f"losses for want of skill occur, their rate falls across fifths of connected people (median "
                   f"Spearman {_med(rq_all):.2f}), and a band's techniques fall when its contact falls between censuses "
                   f"(median Spearman of the changes {_med(rk_all):.2f}), in {t5} (pass: most)"))

    # 6 knock-out (finding 5): the approved rule on all histories, and the paired change as a robustness check
    knock = arms.get("nopop", [])
    rk6 = [invention_rho(r, 3)[0] for r in knock]
    meask = [x for x in rk6 if not np.isnan(x)]
    mk = _med(meask)
    pair = {(r["world_seed"], r["run_seed"]): invention_rho(r, 3)[0] for r in runs}
    diffs = [x - pair[(r["world_seed"], r["run_seed"])] for r, x in zip(knock, rk6)
             if (r["world_seed"], r["run_seed"]) in pair]
    diffs = [d for d in diffs if not np.isnan(d)]          # pairs with both sides defined (Codex review 046, 4)
    ok6 = None
    # each arm measured in at least half its histories, as for every check (review 046, finding 4)
    if knock and ok2 is not None and len(meask) >= MIN_COVERAGE * len(knock):
        ok6 = bool(m2 > 0 and mk < KNOCK_SHARE * m2)
    checks.append(("6. Knock-out: no population effect", ok6,
                   (f"check 2's median with the population term off: {mk:+.6f} (measurable in {len(meask)} of "
                    f"{len(knock)} histories), against "
                    f"{m2:+.6f} with it (pass: below half, and the main arm's median positive); paired change on the "
                    f"same planet and seed: median {_med(diffs):+.6f} over {len(diffs)} pairs, falling in "
                    f"{sum(d < 0 for d in diffs)}") if knock
                   else "no knock-out histories"))

    # 7 trade follows supply and distance (finding 7)
    fl, hl, rf, rh = [], [], {}, []
    for r in runs:
        fl.append(goods_flag(r, rf))
        h = r.get("help_by_year", {})
        ys = [y for y, v in h.items() if v[0] > 0]                     # years with any band holding partners
        if len(ys) >= 20:
            need = [h[y][1] / h[y][0] for y in ys]                        # share of partnered band-seasons short
            gave = [h[y][3] / max(h[y][0], 1) for y in ys]                # food given per partnered band-season
            x = _spearman(need, gave)
            rh.append(x)
            hl.append(x > 0 if not np.isnan(x) else None)
        else:
            hl.append(None)
    okf, tf = _verdict(fl, n)
    okh, th = _verdict(hl, n)
    ok7 = None if okf is None or okh is None else (okf and okh)
    checks.append(("7. Trade follows supply and distance", ok7,
                   f"fine stone, salt and shell per person all fall with cell steps from their sources (each good "
                   f"whose source the planet has, measured at 5+ distances) in {tf} "
                   f"(median Spearman: " + ", ".join(f"{g} {_med(v):.2f}" for g, v in rf.items())
                   + f"); among bands with partners, food given per band-season rises with the share short before "
                   f"help, year by year (zero years kept), in {th} (median Spearman {_med(rh):.2f}) (pass: both, most)"))

    # 8 conserved, over the whole roster
    inv = sum(r.get("invariant_failures", 0) for r in allr)
    checks.append(("8. Goods are conserved", inv == 0 if allr else None,
                   f"{inv} accounting failures (goods, food, people) in the {len(allr)} completed histories (pass: none). "
                   f"Histories missing from the roster are listed under 'Roster'."))

    # 9 the land answers back (finding 3), as exposure, not cause (Ben, 20 November 2026)
    fl9, det = [], {"yield": [], "salt": [], "game": []}
    for r in runs:
        fl9.append(land_flag(r, det))
    ok9, t9 = _verdict(fl9, n)
    cnt = lambda v: f"{sum(1 for x in v if x)} of {sum(1 for x in v if x is not None)}"   # noqa: E731
    checks.append(("9. The land answers back", ok9,
                   f"crop yields fall with years cropped (yields in {cnt(det['yield'])} histories), slow game is lower "
                   f"where hunting pressure is high ({cnt(det['game'])}), salt rises with years irrigated on dry land "
                   f"where any is irrigated ({cnt(det['salt'])}), and land-linked hunger and moves or abandoned fields "
                   f"occur: all together in {t9}. Stated as exposure, not cause (Ben, 20 November 2026) (pass: most)"))

    # 10 diseases from animals (finding 2; Ben's numbers, 21 November 2026)
    p_years = p_dense = 0
    short_wild, n_wild = 0, 0
    fc = {"never": [0.0, 0.0], "recent": [0.0, 0.0], "long ago": [0.0, 0.0]}
    mixed = {"never": [0.0, 0.0], "met": [0.0, 0.0]}
    meas10 = 0
    meas10c = 0                                          # histories with first-contact evidence (review 046, 4)
    meas10p = meas10f = 0                                # with persistent spells; with finished wild or small spells
    from gates.g3 import spell_tally
    for r in runs:
        # summed when the record was built (gates/g3.py spell_tally; Codex review 049, finding 3), or here from the
        # spells of older records
        st = r.get("disease_spell_tally") or spell_tally(r, list(r.get("disease_spells", [])), r.get("end_year", 10 ** 9))
        p_years += st["p_years"]
        p_dense += st["p_dense"]
        n_wild += st["n_wild"]
        short_wild += st["short_wild"]
        has_persist, has_fade, spells = st["persist"], st["fade"], st["spells"]
        meas10p += has_persist                           # each comparison's own evidence (recheck of 046, finding 3)
        meas10f += has_fade
        meas10 += bool(spells)
        f = r.get("disease_log_fields", [])
        if len(f) != 17:
            continue
        # 3 how (2 = contact), 5 source's years of unbroken circulation, 8/9 never met, 10/11 within a generation,
        # 12/13 longer ago or unknown: summed when the record is built (gates/g3.py contact_tally; Codex review 049,
        # finding 3), or here from the rows of older records
        from gates.g3 import contact_tally
        ct = r.get("disease_contact") or contact_tally(list(r.get("disease_log", [])))
        for key in ("never", "recent", "long ago"):
            fc[key][0] += ct[key][0]
            fc[key][1] += ct[key][1]
        for key in ("never", "met"):
            mixed[key][0] += ct[f"mixed {key}"][0]
            mixed[key][1] += ct[f"mixed {key}"][1]
        contact_here = ct["reached both"]
        meas10c += contact_here
    rate = {k: (v[1] / v[0] if v[0] > 0 else float("nan")) for k, v in fc.items()}
    mrate = {k: (v[1] / v[0] if v[0] > 0 else float("nan")) for k, v in mixed.items()}
    share = p_dense / p_years if p_years else float("nan")
    fade = short_wild / n_wild if n_wild else float("nan")
    half1 = None if np.isnan(share) or np.isnan(fade) else (share > 0.5 and fade > 0.5)
    others = [rate["recent"], rate["long ago"]]
    half2 = None
    if not np.isnan(rate["never"]) and any(not np.isnan(x) for x in others) and not any(np.isnan(x) for x in mrate.values()):
        half2 = rate["never"] > max(x for x in others if not np.isnan(x)) and mrate["never"] > mrate["met"]
    ok10 = None if half1 is None or half2 is None or min(meas10p, meas10f, meas10c) < MIN_COVERAGE * n \
        else (half1 and half2)
    checks.append(("10. Diseases from animals", ok10,
                   f"of the spell-years of diseases circulating {PERSIST_YEARS}+ years on a cell, {share:.0%} had "
                   f"{HERDERS}+ herders on the cell and {AROUND:,}+ people around; of finished wild-origin or "
                   f"small-group spells, {fade:.0%} ended within {PERSIST_YEARS} years ({n_wild}). After first contact "
                   f"(a source circulating 25+ years), deaths per person: never met {rate['never']:.3f}, met within a "
                   f"generation {rate['recent']:.3f}, longer ago {rate['long ago']:.3f}; in arrivals reaching both, "
                   f"never met {mrate['never']:.3f} against met {mrate['met']:.3f}. Spells with diseases in {meas10} of "
                   f"{n} histories: persistent spells in {meas10p}, finished wild or small spells in {meas10f}, first "
                   f"contact reaching both the never-met and the met in {meas10c} (each needs at least half). Disease slots: {sum(r.get('disease_counts', {}).get('dz_retired', 0) for r in runs)} "
                   f"reused after a disease left people for {DZ_RETIRE} years; new starts blocked because all slots "
                   f"held a disease: {sum(r.get('disease_counts', {}).get('dz_blocked_starts', 0) for r in runs)} in "
                   f"{sum(1 for r in runs if r.get('disease_counts', {}).get('dz_blocked_starts', 0))} histories "
                   f"(Codex review 037) (pass: most persistence where herds and dense populations meet, wild and small "
                   f"starts mostly fade, and the never-met heaviest; Ben, 20-21 November 2026)"))

    # 11 traceable: every required kind present, and every sampled chain resolving (finding 9)
    tot = {}
    for r in allr:
        for k, v in r.get("chains", {}).items():
            t = tot.setdefault(k, [0, 0, 0, 0])
            for i in range(min(4, len(v))):
                t[i] += v[i]
    gapped = sum(v[3] for v in tot.values())
    old = any(len(v) < 4 for r in allr for v in r.get("chains", {}).values())
    absent = [k for k in REQUIRED_CHAINS if tot.get(k, [0])[0] == 0]
    bad = {k: v for k, v in tot.items() if v[1] != v[2]}
    ok11 = False if bad else (None if absent else bool(tot))
    checks.append(("11. Traceable", ok11,
                   "; ".join(f"{k}: {v[2]:,} of {v[1]:,} sampled resolve ({v[0]:,} events"
                             + (f"; {v[3]:,} through a group's split whose reason is not recorded" if v[3] else "")
                             + ")" for k, v in sorted(tot.items()))
                   + (f". Never happened in any history: {', '.join(absent)}" if absent else "")
                   + (f". Chains resolving only through a group's split whose reason is not recorded (the split names "
                      f"its parent): {gapped:,} of {sum(v[1] for v in tot.values()):,} sampled (Codex's second recheck "
                      f"of review 048, finding 1)" if not old else ". Chains through an unrecorded split: not counted "
                      "in records from before 4 December 2026")))

    # 12 variation: which, where and when; 13 speed
    first = {}
    for r in runs:
        for t, (y, c) in r.get("first_invention", {}).items():
            first.setdefault(t, []).append((y, r["world_seed"]))
    checks.append(("12. Same rules, different histories (no mark)", None,
                   "first invention by technique, histories with it, earliest-median-latest year, planets: "
                   + "; ".join(f"{t} {len(v)} ({min(y for y, _ in v):,}/{int(np.median([y for y, _ in v])):,}/"
                               f"{max(y for y, _ in v):,}, planets {sorted({p for _, p in v})})"
                               for t, v in sorted(first.items(), key=lambda x: -len(x[1])))))
    secs = [r["seconds"] for r in allr]
    recs = [r.get("record_seconds", 0) for r in allr]
    checks.append(("13. Speed (no mark)", None,
                   f"worker time {min(secs) / 3600:.1f}–{max(secs) / 3600:.1f} h per history (median "
                   f"{np.median(secs) / 3600:.1f} h; simulating, plus saving and restoring between stages); building "
                   f"the record {max(recs) / 60:.0f} min at most (before writing it; Codex review 049, finding 5)"))
    add("| Check | Result | Evidence |")
    add("|---|---|---|")
    for name, ok, ev in checks:
        add(f"| {name} | {'—' if ok is None else 'PASS' if ok else 'FAIL'} | {ev} |")

    # the arms agreed for the gate (Ben, 21 November 2026)
    add("\n## The agreed comparisons (arms, no marks)\n")
    for arm, label in (("nocuration", "no curation"), ("noprestige", "no prestige goods"),
                       ("fourpartners", "fixed four partners")):
        rs = arms.get(arm, [])
        if not rs:
            add(f"- **{label}:** no histories")
            continue
        pairs = [(r, next((m for m in runs if (m["world_seed"], m["run_seed"]) == (r["world_seed"], r["run_seed"])), None))
                 for r in rs]
        def fs_at(rec, k):
            b = rec.get("goods_falloff", {}).get("fine_stone", {}) if rec else {}
            return b.get(str(k), [0, float("nan")])[1]
        lines = []
        for r, m in pairs:
            lines.append(f"planet {r['world_seed']} seed {r['run_seed']}: fine stone per person at 8 / 12 cells "
                         f"{fs_at(r, 8):.2g} / {fs_at(r, 12):.2g} (main {fs_at(m, 8):.2g} / {fs_at(m, 12):.2g}); "
                         f"largest polity {max((x[2] for x in r.get('polity_log', [])), default=0)} "
                         f"(main {max((x[2] for x in m.get('polity_log', [])), default=0) if m else '—'})")
        add(f"- **{label}** ({len(rs)} histories): " + "; ".join(lines))
    cuts = sum(r.get("events", {}).get("technique_cut_off", 0) for r in runs)
    metal = sum(1 for r in runs if any(t in r.get("first_invention", {}) for t in ("copper_working", "smelting", "bronze", "iron")))
    add(f"- **Dependence on imports:** {cuts:,} techniques cut off by lost imports across the main histories; "
        f"{metal} of {n} histories worked metal")

    # beside the checks
    add("\n## Beside the checks (no marks)\n")
    seqs = {}
    gaps = {}
    order_keys = ("pottery", "copper_working", "bronze", "iron", "writing")
    for r in runs:
        fi = r.get("first_invention", {})
        seq = sorted([t for t in order_keys if t in fi], key=lambda t: fi[t][0])
        seqs[" < ".join(seq)] = seqs.get(" < ".join(seq), 0) + 1
        for a, b in zip(seq, seq[1:]):
            gaps.setdefault(f"{a} to {b}", []).append(fi[b][0] - fi[a][0])
    add("- **Order of first appearance** (pottery, copper, bronze, iron, writing), by history: "
        + "; ".join(f"{k or 'none'} ({v})" for k, v in sorted(seqs.items(), key=lambda x: -x[1])))
    add("- **Spacing:** " + ("; ".join(f"{k} median {_med(v):,.0f} years ({len(v)})" for k, v in gaps.items()) or "none"))
    lag = [r["polity_firsts"]["state"] - r["first_village_year"] for r in runs
           if r.get("first_village_year") is not None and "state" in r.get("polity_firsts", {})]
    add(f"- **First village to first state:** {len(lag)} histories with a state; median {_med(lag):,.0f} years; "
        f"historically 2.7–3.1 millennia (Borcan, Olsson & Putterman 2021)")
    # writing against tenure (finding 8): each polity's years at tier 2+, and whether its seat practised writing then
    ten, wr = [], []
    censored = [0]
    for r in runs:
        rows = r.get("polity_log", [])
        if not rows:
            continue
        tier = {}
        for row in rows:
            if row[8] >= 2:
                tier.setdefault(row[1], set()).add(row[0])
        practised = {}
        for row in r.get("writing_log", []):
            if row[4] and row[7]:
                practised.setdefault(row[2], set()).add(row[0])
        cov = r.get("polity_log_coverage", {})
        first_kept = cov.get("from_year") if cov.get("truncated") else None
        seen_from = {}
        for row in rows:
            seen_from[row[1]] = min(seen_from.get(row[1], row[0]), row[0])
        for pid, ys in tier.items():
            if first_kept is not None and seen_from.get(pid) == first_kept:
                censored[0] += 1           # its earlier years were cut from the log: left out, not binned short
                continue                   # (Codex recheck of review 046, finding 1)
            ten.append(len(ys) * 10)
            wr.append(bool(practised.get(pid, set()) & ys))
    cut = [r for r in runs if r.get("polity_log_coverage", {}).get("truncated")]
    if ten:
        ten, wr = np.array(ten), np.array(wr)
        bins = [(0, 50), (50, 200), (200, 10 ** 9)]
        add("- **Writing against tenure** (polities that reached tier 2+; years there, from 10-year samples): "
            + "; ".join(f"{a}–{b if b < 10 ** 9 else ''} years: {int(wr[(ten >= a) & (ten < b)].sum())} of "
                        f"{int(((ten >= a) & (ten < b)).sum())} practised writing at the seat"
                        for a, b in bins)
            + (f". **The polity log was cut in {len(cut)} of {len(runs)} histories** (earliest kept year: "
               + ", ".join(f"w{r['world_seed']}s{r['run_seed']} {r['polity_log_coverage']['from_year']:,}" for r in cut)
               + f"); {censored[0]} polities seen from that year, whose earlier years are missing, are left out"
               if cut else "; the polity log is whole in every history"))
    # M1's carried-forward items (Ben, 21 November 2026)
    cs, ss = [], []
    for r in runs:
        for split, shared, km, diff in r.get("g1_language_pairs", []):
            (cs if diff else ss).append((split, shared))
    if cs and ss:
        cs, ss = np.array(cs), np.array(ss)
        parts = []
        for a, b in ((0, 1000), (1000, 3000), (3000, 10 ** 6)):
            c = cs[(cs[:, 0] >= a) & (cs[:, 0] < b)]
            s = ss[(ss[:, 0] >= a) & (ss[:, 0] < b)]
            if len(c) >= 3 and len(s) >= 3:
                parts.append(f"{a}–{b if b < 10 ** 6 else ''} years apart: {c[:, 1].mean():.0%} across the sea vs "
                             f"{s[:, 1].mean():.0%} on the same land")
        add("- **M1: island peoples diverge faster?** Shared words: " + ("; ".join(parts) or "too few pairs"))
    else:
        add("- **M1: island peoples diverge faster?** no language pairs across the sea")
    dshare = []
    for r in runs:
        dc = r.get("deaths_since_village", {}).get("by_cause", {})
        tot_d = sum(dc.values())
        if tot_d:
            dshare.append(dc.get("disease outbreak", 0) / tot_d)
    add(f"- **M1: share of deaths from epidemics** (after the first village): median {_med(dshare):.1%} "
        f"({len(dshare)} histories), against about 9% from M1's outbreaks in G1")
    add("- **M1: barren land** (G1 check 2's spread across uncrossable country) is about the first 5,000 years and is "
        "not re-measured here")
    kept = {"small": [0, 0], "middle": [0, 0], "large": [0, 0]}
    lay = []
    for r in runs:
        for p in r.get("places", []):
            band = "small" if p["size"] < 1 / 3 else "middle" if p["size"] < 2 / 3 else "large"
            lay.append(len(p["layers"]))
            for l in p["layers"]:
                if l[2] in ("kept", "replaced"):
                    kept[band][0] += 1
                    kept[band][1] += l[2] == "kept"
    add("- **Place names:** layers per place median " + f"{_med(lay):.0f} (mean {np.mean(lay) if lay else 0:.2f}); kept "
        "by newcomers: " + "; ".join(f"{k} features {v[1] / v[0]:.0%} of {v[0]:,}" if v[0] else f"{k} features none"
                                     for k, v in kept.items())
        + " (size is the feature's size at the end; a settlement's can differ from its size when named)")
    add("- **Not reported:** the Seshat comparison of technology against scale (no measure of it is recorded)")
    # roster
    seen = {(r["world_seed"], r["run_seed"], r.get("arm", "")) for r in allr}
    add(f"\n## Roster\n\n{len(allr)} completed histories: {sorted(seen)}")
    add("\n## G3 checks on these histories\n")
    add("\n".join(l for l in g3txt.splitlines() if l.startswith("|")))
    return "\n".join(L)
