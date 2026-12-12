# G4a check 2: re-scoring on the sampled panel

**Claude, 12 December 2026.**
- **Ben's decisions:** the re-score itself, on 12 December 2026 (`docs/G4A_GATE_REPORT.md`, decision 1). He also chose its design, after Codex's review 052:
  - the comparison is made within like circumstances;
  - each planet has equal weight, shared equally among its measurable histories (Ben, confirmed 12 December 2026 after Codex's recheck of review 052);
  - the pass mark is a ratio of at least 1.5, with the interval's lower end above 1.
- **Status: fixed, not yet computed.** Codex rechecks this text (review 052). Then it is computed on the released records of run 47519964342, and the result is added to the gate report. Nothing here has been computed on those records.

## What it can and cannot show

It uses the scored band-centuries of check 2: whole centuries of sampled bands (the panel is capped at 2,000 bands), with something they could invent, surviving to the next census.
- **What these rows hold:** 849 of the 5,416 main-arm inventions.
- **The question:** whether band-centuries with more connected people more often contain an invention, comparing bands in the same history, the same century and the same way of life (farming or foraging).
- **What a PASS would establish:** that this association, averaged with each planet given equal weight (and each measurable history equal within its planet), has a point estimate of at least 1.5 and an interval clear of 1 under the resampling below.
- **What it would leave open:** the size of any causal effect of the population term, and anything about inventions outside these rows.
- **What a FAIL would establish:** that the estimate is below 1.5 or its interval reaches 1. That is not evidence of no association.
- **Numbers:** they are from the tunable starting values in `origins/params.py`.

## Inputs

- **The roster:** the 50 main histories and the 20 `nopop` histories of the release `gate-g4a-47519964342-1`, each checked against `records.tsv` by sha256.
- **The rows:** a census row is scored by the filter of `gates/g4_report.py::invention_rho`:
  - a whole century ending by the history's end, with the band alive at the next census;
  - a positive count of techniques it could invent;
  - a recorded, finite connected population. The number of rows left out for a missing or non-finite value is reported.
- **The outcome:** a row has an invention if `census_counts` records one or more for its year and band. Unmatched rows count as none.

## The measure

1. **Strata:** each history's scored rows are grouped by census year and farming class (farm share 0.5 and above is farming; below is foraging).
2. **Comparable strata:** those with at least 20 rows, and with connected population not the same in every row. Other strata are left out, and their rows and inventions are counted.
3. **Fifths, ties shared:** in a comparable stratum of n rows, rows are ordered by connected population, and each block of equal values spans a range of rank positions. A row's share of the bottom fifth is the overlap of its block's span with positions [0, n/5), divided by the block's size. Its share of the top fifth uses [4n/5, n). So the order of rows within a tie never matters. The share of each extreme fifth's exposure that comes from blocks cut by the boundary is reported.
4. **Incidence in each stratum s:**
   - bottom: Ib_s = (sum of bottom shares of rows with an invention) / (n/5);
   - top: It_s the same for the top fifth.
5. **Weights.**
   - **Within a history h:** stratum s has weight v_hs = n_s / (its comparable rows in all).
   - **Across histories:** W_h = 1 / (number of planets with a measurable history) × 1 / (number of measurable histories on h's planet).
   - **Measurable:** a history with at least one comparable stratum. Histories and strata with no inventions stay in, contributing zero incidence with their weight.
6. **The ratio:** R = Σ_h W_h Σ_s v_hs It_hs ÷ Σ_h W_h Σ_s v_hs Ib_hs.
   - A zero denominator with a positive numerator gives R infinite.
   - Both zero leaves R undefined.

## Uncertainty

- **Resampling:** 2,000 replicates. In each replicate, planets are taken in ascending order. Each planet's measurable histories, in ascending seed order, are drawn with replacement at their own number, using `numpy.random.default_rng(20261212)` in that order. R is recomputed with the same weights.
- **The interval:** the 2.5th and 97.5th percentiles, taken as order statistics (`numpy.quantile(..., method="inverted_cdf")`).
  - **Undefined replicates** are placed below every defined value, so they count against a pass.
  - **Infinite replicates** are placed above every finite value.
- **Counts reported:** the finite, infinite and undefined replicates.

## Coverage, and the mark

- **Insufficient evidence (no mark)** if either holds:
  - fewer than 25 of the 50 main histories are measurable, which is the plan's half-coverage rule;
  - fewer than 10 distinct histories have an invention in either extreme fifth.
- **PASS** if R ≥ 1.5 and the interval's lower end is above 1.
- **FAIL** otherwise.

## Reported beside it, with no mark

- The absolute incidences Σ W v It and Σ W v Ib, since a large ratio between rare events can mean a small difference.
- Exposure and inventions by fifth, history and planet.
- The same measure over whole histories, without strata: one stratum per history.
- The `nopop` arm measured the same way, beside the main arm. Both summaries use only the planet-and-seed pairs measurable in both arms, with the same weighting rule. The number of such pairs, and their coverage by planet, are reported. This comparison is labelled descriptive.
- Codex's median rank comparison (55.8%), with his caution: 50% means neither group tends to rank higher, not that there is no link.

## Not changed

The published report and its marks stand, and check 2 is recorded as failed. The re-score's result is added beside it. Whether a PASS lifts check 2 from the carried-forward list is Ben's decision once the result is in.

## Result (computed once, 12 December 2026)

- **Computation:** run once on the 100 released records, each matched to `records.tsv` by sha256, after Codex closed review 052. Codex reproduced it independently in review 053.
  - **The script:** `gates/g4a_rescore.py` goes in one step from the release to the mark, after review 053 and its rechecks. It reads only the requested roster's records, once each, and checks those same bytes against the manifest before parsing them. Each record must name its own planet, seed and arm and be completed. No intermediate file is trusted. What it cannot rule out is a forged release together with a matching forged manifest. The manifest's provenance is the gate-results branch, written by the gate's own report job.
  - **The output:** in `docs/G4A_CHECK2_RESCORE_RESULT.txt`, regenerated by the one-step script. Per-history figures are in `docs/G4A_CHECK2_RESCORE_HISTORIES.tsv`.
  - **The verdict:** unchanged by any of these fixes.
- **Coverage:**
  - 49 of 50 main histories were measurable: 10 on each planet except planet 4, which had 9 (seed 6 died out in year 263).
  - 48 histories had an invention in an extreme fifth.
  - No rows lacked a connected population.
  - The 8,043 comparable strata hold 4,214,056 rows and all 849 inventions. The 7,023 rows left out held no invention, including the one eligible row of planet 4 seed 6.
  - **Tied blocks cut at a fifth's boundary:** these supplied a median 0.36% of bottom-fifth exposure (at most 0.91%) and 0.50% of top-fifth exposure (at most 1.08%). Rows split only by a fractional boundary are not counted.
- **Incidence**, planet-weighted: top fifth 2.79 per 10,000 band-centuries, bottom fifth 1.42.
- **R = 1.97, 95% interval 1.62–2.46.** All 2,000 replicates were finite.

**PASS** by the mark fixed beforehand (R ≥ 1.5 and lower end above 1).

**Beside it, with no mark:**
- In 37 of 49 histories the top fifth exceeds the bottom; 5 are equal and 7 below. Ties are judged on the event totals, allowing for floating-point accumulation.
- Over whole histories, without strata: R = 1.54 (1.27–1.89).
- On the 20 planet-and-seed pairs measurable in both arms (4 per planet):
  - main R = 1.82 (1.32–2.68);
  - with the population term switched off, R = 0.65 (0.41–1.04).
  
  This comparison is descriptive.
- **Incidence by fifth, with the mark's weights:** across all planets, 1.42, 2.08, 1.97, 1.92 and 2.79 per 10,000.
  - The top fifth is highest on four planets.
  - On planet 4 the third fifth is highest (2.85), and the top is 2.05.
  - The middle fifths are not ordered. The association is clearest between the extremes, and it is not a steady rise.
  - Raw totals pooled over rows are also printed, labelled as such.

**What this establishes:** within the scored rows, comparing bands of the same history, century and way of life, band-centuries in the top fifth of connected people contain an invention about twice as often as those in the bottom fifth, with an interval clear of 1. The absolute rates are small: 2.8 against 1.4 per 10,000. The arm without the population term shows no such rise. That is consistent with the model's population term producing it, but this is not a causal test. Nothing here covers inventions outside the scored rows.

**Ben's decision (12 December 2026):** this PASS lifts check 2 from G4a's carried-forward list. The published FAIL stays on record.
