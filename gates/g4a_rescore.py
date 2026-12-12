"""Usage: python -I gates/g4a_rescore.py <release folder> <request json> <records.tsv> [<per-history table out>].
G4a check 2 re-score, exactly as fixed in docs/G4A_CHECK2_RESCORE.md (Codex review 052 and its rechecks).

One step from the release to the mark (Codex's second recheck of review 053, finding 1): for exactly the main and nopop
histories the request names, each record is read once; those bytes are checked against the manifest's size and
sha256, and the same bytes are parsed. The record must name its own planet, seed and arm as its file name does, and
be completed. No intermediate file is trusted. The scored rows follow gates/g4_report.py::invention_rho's filter:
whole centuries, techniques it could invent > 0, a recorded and finite connected population."""
import gzip
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from gates import g4_report as R  # noqa: E402

SRC, REQ = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text())
MANIFEST = {}
for _l in Path(sys.argv[3]).read_text().splitlines():
    if _l.strip():
        _n, _size, _sha = _l.split("\t")
        MANIFEST[_n] = (int(_size), _sha)
TABLE = Path(sys.argv[4]) if len(sys.argv) > 4 else None


def _span(t):
    a, b = (t.split("-") + [t])[:2]
    return range(int(a), int(b) + 1)


def scored_rows(name, ident):
    """(rows, missing, non-finite) of one record, read once and checked against the manifest from those bytes."""
    if name not in MANIFEST:
        sys.exit(f"not scored: {name} is not in the manifest")
    f = SRC / name
    if not f.is_file():
        sys.exit(f"not scored: {name} is missing")
    raw = f.read_bytes()
    size, sha = MANIFEST[name]
    if len(raw) != size or hashlib.sha256(raw).hexdigest() != sha:
        sys.exit(f"not scored: {name} does not match the manifest")
    r = json.loads(gzip.decompress(raw))
    own = (r.get("arm") or "", int(r.get("world_seed", -1)), int(r.get("run_seed", -1)))
    if own != ident or r.get("status") != "completed":
        sys.exit(f"not scored: {name} records planet {own[1]} seed {own[2]} arm '{own[0]}', status {r.get('status')!r}")
    inv = R._by_century(r)[0]
    rows, missing, nonfinite = [], 0, 0
    for row in R._rows(r):
        if row[6] <= 0:
            continue
        if row[3] is None:
            missing += 1
            continue
        x = float(row[3])
        if not math.isfinite(x):
            nonfinite += 1
            continue
        rows.append((row[0], row[1], x, 1 if row[8] >= 0.5 else 0, 1 if inv.get((row[1], row[0]), 0) > 0 else 0))
    return np.array(rows, dtype=float).reshape(-1, 5), missing, nonfinite


want = [("", p, s) for p in _span(REQ["planets"]) for s in _span(REQ["seeds"])]
want += [("nopop", p, s) for p in _span(REQ["planets"]) for s in _span(REQ["arms"]["nopop"])]
recs = {}
for k in want:                           # exactly the requested roster: nothing else is read
    rows, missing, nonfinite = scored_rows(f"run_w{k[1]}_s{k[2]}{'_' + k[0] if k[0] else ''}.json.gz", k)
    recs[k] = dict(rows=rows, missing=missing, nonfinite=nonfinite)


def shares(x):
    """Each row's share of the bottom and top fifths, ties shared: x sorted ascending."""
    n = len(x)
    lo_hi, hi_lo = n / 5.0, 4.0 * n / 5.0
    sb, st = np.zeros(n), np.zeros(n)
    cut = [0.0, 0.0]                             # bottom and top exposure from tied blocks cut at a boundary
    i = 0
    while i < n:
        j = i
        while j < n and x[j] == x[i]:
            j += 1
        k = j - i
        ob = max(0.0, min(j, lo_hi) - max(i, 0.0))
        ot = max(0.0, min(j, n) - max(i, hi_lo))
        sb[i:j], st[i:j] = ob / k, ot / k
        if k > 1 and i < lo_hi < j:          # a genuine tied block cut at a boundary (review 053, finding 4)
            cut[0] += ob
        if k > 1 and i < hi_lo < j:
            cut[1] += ot
        i = j
    return sb, st, cut


def fifth_shares(x):
    """Shares of all five fifths, ties shared (for the description)."""
    n = len(x)
    S = np.zeros((n, 5))
    i = 0
    while i < n:
        j = i
        while j < n and x[j] == x[i]:
            j += 1
        k = j - i
        for q in range(5):
            a, b = q * n / 5.0, (q + 1) * n / 5.0
            S[i:j, q] = max(0.0, min(j, b) - max(i, a)) / k
        i = j
    return S


def history(rows, stratified=True):
    """(T_h, B_h, info) for one history: Σ_s v_s It_s and Σ_s v_s Ib_s over comparable strata, or None."""
    if len(rows) == 0:
        return None, None, dict(strata=0, rows=0, inv=0, left_rows=0, left_inv=0, ext_events=0.0,
                                cut=(0.0, 0.0), fifths=np.zeros(5), fifths_exp=np.zeros(5), fifths_ev=np.zeros(5),
                                Eb=0.0, Et=0.0)
    keys = np.column_stack([rows[:, 0], rows[:, 3]]) if stratified else np.zeros((len(rows), 2))
    order = np.lexsort((rows[:, 2], keys[:, 1], keys[:, 0]))
    rows, keys = rows[order], keys[order]
    bounds = np.flatnonzero(np.any(np.diff(keys, axis=0) != 0, axis=1)) + 1
    strata = np.split(np.arange(len(rows)), bounds)
    comp, left_rows, left_inv = [], 0, 0
    for s in strata:
        x, y = rows[s, 2], rows[s, 4]
        if len(s) >= 20 and x.max() > x.min():
            comp.append((x, y))
        else:
            left_rows += len(s); left_inv += int(y.sum())
    if not comp:                                 # kept for the tallies (review 053, finding 3)
        return None, None, dict(strata=0, rows=0, inv=0, left_rows=left_rows, left_inv=left_inv, ext_events=0.0,
                                cut=(0.0, 0.0), fifths=np.zeros(5), fifths_exp=np.zeros(5), fifths_ev=np.zeros(5),
                                Eb=0.0, Et=0.0)
    N = sum(len(x) for x, _ in comp)
    T = B = 0.0
    ext_events = sEb = sEt = 0.0
    cut_b = cut_t = ext_exp = 0.0
    fifths_exp, fifths_ev = np.zeros(5), np.zeros(5)
    for x, y in comp:
        n = len(x)
        sb, st, cut = shares(x)
        Eb, Et = float((sb * y).sum()), float((st * y).sum())
        v = n / N
        T += v * Et / (n / 5.0)
        B += v * Eb / (n / 5.0)
        ext_events += Eb + Et
        sEb += Eb; sEt += Et
        cut_b += cut[0]; cut_t += cut[1]; ext_exp += n / 5.0
        S = fifth_shares(x)
        fifths_exp += S.sum(0); fifths_ev += (S * y[:, None]).sum(0)
    return T, B, dict(strata=len(comp), rows=N, inv=int(sum(y.sum() for _, y in comp)), left_rows=left_rows,
                      left_inv=left_inv, ext_events=ext_events, cut=(cut_b / ext_exp, cut_t / ext_exp),
                      fifths=5.0 * fifths_ev / N, fifths_exp=fifths_exp, fifths_ev=fifths_ev, Eb=sEb, Et=sEt)


def ratio(num, den):
    if den > 0:
        return num / den
    return float("inf") if num > 0 else float("nan")


def pooled(H):
    """H: {(planet, seed): (T, B)} measurable histories. Equal weight per planet, shared within it."""
    planets = sorted({p for p, _ in H})
    P = len(planets)
    num = den = 0.0
    for p in planets:
        hs = [H[k] for k in sorted(k for k in H if k[0] == p)]
        num += sum(t for t, _ in hs) / (P * len(hs))
        den += sum(b for _, b in hs) / (P * len(hs))
    return num, den


def bootstrap(H, reps=2000, seed=20261212):
    rng = np.random.default_rng(seed)
    planets = sorted({p for p, _ in H})
    P = len(planets)
    per = {p: [H[k] for k in sorted(k for k in H if k[0] == p)] for p in planets}
    out = []
    for _ in range(reps):
        num = den = 0.0
        for p in planets:
            hs = per[p]
            idx = rng.integers(0, len(hs), len(hs))
            num += sum(hs[i][0] for i in idx) / (P * len(hs))
            den += sum(hs[i][1] for i in idx) / (P * len(hs))
        out.append(ratio(num, den))
    a = np.array(out)
    und, inf = int(np.isnan(a).sum()), int(np.isposinf(a).sum())
    b = np.where(np.isnan(a), -np.inf, a)
    lo, hi = np.quantile(b, [0.025, 0.975], method="inverted_cdf")
    return float(lo), float(hi), len(a) - und - inf, inf, und


def arm(name, stratified=True, only=None):
    H, info = {}, {}
    for (a, p, s), d in recs.items():
        if a != name or (only is not None and (p, s) not in only):
            continue
        h = history(d["rows"], stratified)
        info[(p, s)] = h[2]
        if h[0] is not None:
            H[(p, s)] = h[:2]
    return H, info


main_keys = sorted((p, s) for a, p, s in recs if a == "")
H, info = arm("")
num, den = pooled(H)
Rv = ratio(num, den)
lo, hi, nfin, ninf, nund = bootstrap(H) if H else (float("nan"), float("nan"), 0, 0, 0)
ext_hist = sum(1 for k in info if info[k]["ext_events"] > 0)
print(f"main histories in roster: {len(main_keys)}; measurable: {len(H)} "
      f"(by planet: {dict((p, sum(1 for k in H if k[0] == p)) for p in sorted({p for p, _ in main_keys}))})")
print(f"histories with an invention in an extreme fifth: {ext_hist}")
print(f"rows left out: missing connected people {sum(d['missing'] for (a, p, s), d in recs.items() if a == '')}, "
      f"non-finite {sum(d['nonfinite'] for (a, p, s), d in recs.items() if a == '')}")
print(f"comparable strata {sum(i['strata'] for i in info.values())}, rows {sum(i['rows'] for i in info.values())}, "
      f"inventions {sum(i['inv'] for i in info.values())}; left out: rows {sum(i['left_rows'] for i in info.values())}, "
      f"inventions {sum(i['left_inv'] for i in info.values())}")
ci = [info[k]["cut"] for k in H]
if ci:                                   # none measurable: no diagnostic, and the verdict below (recheck of 053, 3)
    print(f"exposure from tied blocks cut at a fifth's boundary (rows split only by a fractional boundary not counted): "
          f"bottom fifth median {np.median([c[0] for c in ci]):.4f}, largest {max(c[0] for c in ci):.4f}; "
          f"top fifth median {np.median([c[1] for c in ci]):.4f}, largest {max(c[1] for c in ci):.4f}")
if H:                                    # an empty sample has no rate, not a rate of zero (second recheck of 053, 2)
    print(f"incidence (planet-weighted): top {num:.6f}, bottom {den:.6f}; R = {Rv:.4f}")
    print(f"bootstrap 95%: [{lo:.4f}, {hi:.4f}]; replicates finite {nfin}, infinite {ninf}, undefined {nund}")
else:
    print("no measurable history: no incidence, ratio or interval")
cover = len(H) >= 25 and ext_hist >= 10
verdict = ("INSUFFICIENT EVIDENCE" if not cover else ("PASS" if Rv >= 1.5 and lo > 1 else "FAIL"))
print("VERDICT:", verdict)
# beside: incidence by fifth with the mark's weights (each history's fifth incidence, histories equal within a planet,
# planets equal), and raw totals labelled as such (review 053, finding 4)
planets_m = sorted({p for p, _ in H})
allw = np.zeros(5)
for p in planets_m:
    ks = sorted(k for k in H if k[0] == p)
    w = np.mean([info[k]["fifths"] for k in ks], axis=0)
    allw += w / len(planets_m)
    fe = sum(info[k]["fifths_exp"] for k in ks); fv = sum(info[k]["fifths_ev"] for k in ks)
    print(f"planet {p}: {len(ks)} histories; incidence by fifth, histories equal: {np.round(w * 1e4, 2).tolist()} per "
          f"10,000; raw totals (pooled over rows): inventions {np.round(fv, 1).tolist()} in exposure "
          f"{np.round(fe).astype(int).tolist()}")
if planets_m:
    print(f"all planets, planets equal: incidence by fifth {np.round(allw * 1e4, 2).tolist()} per 10,000")
# T and B are 5 x (events in the extreme fifth) / (comparable rows) in each history, so compare the event totals,
# allowing for floating-point accumulation (review 053, finding 2)
cmp_ = [(0 if math.isclose(info[k]["Et"], info[k]["Eb"], rel_tol=1e-9, abs_tol=1e-12)
         else (1 if info[k]["Et"] > info[k]["Eb"] else -1)) for k in H]
print(f"histories whose top exceeds their bottom: {cmp_.count(1)} of {len(H)} (equal: {cmp_.count(0)}, "
      f"below: {cmp_.count(-1)})")
if TABLE:
    with TABLE.open("w") as fh:
        fh.write("planet\tseed\tcomparable strata\tcomparable rows\tinventions\trows left out\t"
                 "events by fifth (1..5)\texposure by fifth (1..5)\tincidence by fifth per 10,000 (1..5)\n")
        for k in sorted(info):
            i = info[k]
            fh.write(f"{k[0]}\t{k[1]}\t{i['strata']}\t{i['rows']}\t{i['inv']}\t{i['left_rows']}\t"
                     f"{' '.join(f'{v:.4f}' for v in i['fifths_ev'])}\t{' '.join(f'{v:.1f}' for v in i['fifths_exp'])}\t"
                     + (f"{' '.join(f'{v * 1e4:.2f}' for v in i['fifths'])}" if i["rows"] else "—")   # no exposure:
                     + "\n")                                 # no rate (third recheck of 053)
Hw, _ = arm("", stratified=False)
if Hw:
    nw, dw = pooled(Hw); low, hiw, *_ = bootstrap(Hw)
    print(f"whole histories, no strata: R = {ratio(nw, dw):.4f}, 95% [{low:.4f}, {hiw:.4f}], {len(Hw)} measurable")
else:
    print("whole histories, no strata: no measurable history, not estimated")
Hn, _ = arm("nopop")
pairs = sorted(set(Hn) & set(H))
Hm2 = {k: H[k] for k in pairs}; Hn2 = {k: Hn[k] for k in pairs}
if not pairs:
    print("paired main and nopop: no pair measurable in both arms, not estimated")
for lab, HH in (("main", Hm2), ("nopop", Hn2)) if pairs else ():
    a, b = pooled(HH); l, h, *_ = bootstrap(HH)
    print(f"paired {lab} on {len(pairs)} pairs (by planet {dict((p, sum(1 for k in pairs if k[0] == p)) for p in sorted({p for p, _ in pairs}))}): "
          f"R = {ratio(a, b):.4f}, 95% [{l:.4f}, {h:.4f}]")
