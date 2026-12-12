"""Usage: python -I gates/g4a_rescore.py <rows folder>. G4a check 2 re-score, exactly as fixed in docs/G4A_CHECK2_RESCORE.md (Codex review 052 and its rechecks)."""
import sys
from pathlib import Path
import numpy as np

X = Path(sys.argv[1])
recs = {}
for f in sorted(X.glob("*.npz")):
    z = np.load(f, allow_pickle=False)
    recs[(str(z["arm"]), int(z["planet"]), int(z["seed"]))] = dict(rows=z["rows"], missing=int(z["missing"]),
                                                                   nonfinite=int(z["nonfinite"]))


def shares(x):
    """Each row's share of the bottom and top fifths, ties shared: x sorted ascending."""
    n = len(x)
    lo_hi, hi_lo = n / 5.0, 4.0 * n / 5.0
    sb, st = np.zeros(n), np.zeros(n)
    cut = 0.0                                    # extreme exposure from blocks cut at a boundary
    i = 0
    while i < n:
        j = i
        while j < n and x[j] == x[i]:
            j += 1
        k = j - i
        ob = max(0.0, min(j, lo_hi) - max(i, 0.0))
        ot = max(0.0, min(j, n) - max(i, hi_lo))
        sb[i:j], st[i:j] = ob / k, ot / k
        if i < lo_hi < j:
            cut += ob
        if i < hi_lo < j:
            cut += ot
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
        return None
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
    if not comp:
        return None
    N = sum(len(x) for x, _ in comp)
    T = B = 0.0
    ext_events = 0.0
    cut_exp = ext_exp = 0.0
    fifths_exp, fifths_ev = np.zeros(5), np.zeros(5)
    for x, y in comp:
        n = len(x)
        sb, st, cut = shares(x)
        Eb, Et = float((sb * y).sum()), float((st * y).sum())
        v = n / N
        T += v * Et / (n / 5.0)
        B += v * Eb / (n / 5.0)
        ext_events += Eb + Et
        cut_exp += cut; ext_exp += 2 * n / 5.0
        S = fifth_shares(x)
        fifths_exp += S.sum(0); fifths_ev += (S * y[:, None]).sum(0)
    return T, B, dict(strata=len(comp), rows=N, inv=int(sum(y.sum() for _, y in comp)), left_rows=left_rows,
                      left_inv=left_inv, ext_events=ext_events, cut_share=cut_exp / ext_exp,
                      fifths_exp=fifths_exp, fifths_ev=fifths_ev)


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
        if h is not None:
            H[(p, s)] = h[:2]; info[(p, s)] = h[2]
    return H, info


main_keys = sorted((p, s) for a, p, s in recs if a == "")
H, info = arm("")
num, den = pooled(H)
Rv = ratio(num, den)
lo, hi, nfin, ninf, nund = bootstrap(H)
ext_hist = sum(1 for k in info if info[k]["ext_events"] > 0)
print(f"main histories in roster: {len(main_keys)}; measurable: {len(H)} "
      f"(by planet: {dict((p, sum(1 for k in H if k[0] == p)) for p in sorted({p for p, _ in main_keys}))})")
print(f"histories with an invention in an extreme fifth: {ext_hist}")
print(f"rows left out: missing connected people {sum(d['missing'] for (a, p, s), d in recs.items() if a == '')}, "
      f"non-finite {sum(d['nonfinite'] for (a, p, s), d in recs.items() if a == '')}")
print(f"comparable strata {sum(i['strata'] for i in info.values())}, rows {sum(i['rows'] for i in info.values())}, "
      f"inventions {sum(i['inv'] for i in info.values())}; left out: rows {sum(i['left_rows'] for i in info.values())}, "
      f"inventions {sum(i['left_inv'] for i in info.values())}")
print(f"extreme-fifth exposure from blocks cut at a boundary: median {np.median([i['cut_share'] for i in info.values()]):.4f}, "
      f"largest {max(i['cut_share'] for i in info.values()):.4f}")
print(f"incidence (planet-weighted): top {num:.6f}, bottom {den:.6f}; R = {Rv:.4f}")
print(f"bootstrap 95%: [{lo:.4f}, {hi:.4f}]; replicates finite {nfin}, infinite {ninf}, undefined {nund}")
cover = len(H) >= 25 and ext_hist >= 10
verdict = ("INSUFFICIENT EVIDENCE" if not cover else ("PASS" if Rv >= 1.5 and lo > 1 else "FAIL"))
print("VERDICT:", verdict)
# beside: by planet, fifths
for p in sorted({p for p, _ in H}):
    ks = [k for k in info if k[0] == p]
    fe = sum(info[k]["fifths_exp"] for k in ks); fv = sum(info[k]["fifths_ev"] for k in ks)
    print(f"planet {p}: {len(ks)} histories; inventions by fifth {np.round(fv, 1).tolist()} in exposure "
          f"{np.round(fe).astype(int).tolist()}; incidence {np.round(fv / fe * 1e4, 2).tolist()} per 10,000")
tops = sum(1 for k in H if H[k][0] > H[k][1]); ties = sum(1 for k in H if H[k][0] == H[k][1])
print(f"histories whose top exceeds their bottom: {tops} of {len(H)} (equal: {ties})")
Hw, _ = arm("", stratified=False)
nw, dw = pooled(Hw); low, hiw, *_ = bootstrap(Hw)
print(f"whole histories, no strata: R = {ratio(nw, dw):.4f}, 95% [{low:.4f}, {hiw:.4f}], {len(Hw)} measurable")
Hn, _ = arm("nopop")
pairs = sorted(set(Hn) & set(H))
Hm2 = {k: H[k] for k in pairs}; Hn2 = {k: Hn[k] for k in pairs}
for lab, HH in (("main", Hm2), ("nopop", Hn2)):
    a, b = pooled(HH); l, h, *_ = bootstrap(HH)
    print(f"paired {lab} on {len(pairs)} pairs (by planet {dict((p, sum(1 for k in pairs if k[0] == p)) for p in sorted({p for p, _ in pairs}))}): "
          f"R = {ratio(a, b):.4f}, 95% [{l:.4f}, {h:.4f}]")
