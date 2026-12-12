# Review 053 — Computed G4a check 2 re-score

**Codex, 12 December 2026.** Reviewed `fad0567` against the scoring specification fixed before computation. I rechecked the names, byte sizes and SHA-256 digests of all 100 cached release downloads against the pinned `gate-results` manifest and independently read the 50 main and 20 `nopop` archives directly. The independent procedure validates internal history keys and completion status, computes fractional fifths from block overlaps in integer fifths-of-a-row units, and generates the stipulated 2,000 draws in planet and seed order. It uses no extracted data or calculations from the project scripts. Separately, a clean extraction and run of the project scripts under Python 3.13 and NumPy 2.5.5 reproduced the committed output byte for byte. [Released records](https://github.com/b392da-sketch/origins/releases/tag/gate-g4a-47519964342-1) · [Manifest and run record](https://github.com/b392da-sketch/origins/tree/f054da56de7e5143a0345913a9312f4d5d245fd2/results/g4a)

**The re-score reproduces PASS.** The independently calculated top and bottom incidences are 2.794185 and 1.418456 band-centuries containing an invention per 10,000. The point estimate is 1.969878 and its interval is 1.617335–2.456300. All 2,000 replicates are finite. Coverage is 49 measurable main histories, of which 48 have an event in an extreme fifth.

| Comparison | Independent R | 95% interval |
|---|---:|---:|
| Main, stratified | 1.969878 | 1.617335–2.456300 |
| Main, whole-history fifths | 1.542919 | 1.268007–1.888274 |
| Main on the common pairs | 1.820533 | 1.315023–2.683598 |
| `nopop` on the common pairs | 0.645313 | 0.408519–1.038531 |

## 1. The scripts can mark a partial or stale input as a valid run

- **Where** — `gates/g4a_rescore_extract.py`, input loop and `dst.exists()`; `gates/g4a_rescore.py`, input loop and `cover`; the approved specification's “Inputs.”
- **What is wrong** — The extractor verifies neither the manifest nor record identity and completion. An existing extracted file skips its source completely. The scorer accepts whichever NPZ files it finds, silently overwrites duplicate keys and uses the 25-history evidence floor without first requiring the full 50-main and 20-knock-out roster.
- **Why it matters** — Evidence coverage applies after checking that the full approved input roster is present. A partial transfer or a cached extraction from a different source can earn a mark. The independent PASS above is from verified release inputs.
- **How sure** — Certain.
- **How to see it** — I supplied only 25 synthetic main histories with R = 2, and the scorer printed PASS with “main histories in roster: 25.” With the extractor, I altered a source record from zero to one eligible event and reran into the same rows folder. The existing NPZ still reported zero. A reproducible entry point needs to bind the verified roster to the extraction or require a fresh output directory after a documented, fail-closed verification step.

## 2. Two exact ties are reported as directional results

- **Where** — `gates/g4a_rescore.py:170`, the output's history-count line and the result section in `docs/G4A_CHECK2_RESCORE.md`.
- **What is wrong** — Strict comparisons of the separately accumulated floating-point incidences treat equal mathematical sums as different. Planet 1 seed 6 is counted above and planet 5 seed 10 below, although exact fractional aggregation gives equal incidences in each.
- **Why it matters** — The descriptive result is **37 of 49 above, 5 equal and 7 below**, instead of 38 above and 3 equal. This count does not enter the primary mark.
- **How sure** — Certain.
- **How to see it** — In each history the extreme exposure is the same, so compare the shared event totals with exact fractions. Planet 1 seed 6 has incidence 1/13,114 in both extremes and planet 5 seed 10 has 20/98,481 in both. Running the project `history` function on the same rows produced differences of roughly one floating-point step, in opposite directions.

## 3. The reported exclusions omit the sole row of the unmeasurable history

- **Where** — `gates/g4a_rescore.py::history`, `arm` and the exclusions printed from `info`; both the saved output and the result's coverage paragraph.
- **What is wrong** — `history` returns `None` when it has no comparable stratum, so that history's excluded rows and inventions disappear from the output. The released planet 4 seed 6 has one eligible row and no comparable stratum.
- **Why it matters** — Across the main roster the 4,221,079 input rows partition into 4,214,056 kept and **7,023** excluded, with zero inventions excluded. The tally of 7,022 covers only histories with a comparable stratum. The extra row has no statistical weight and leaves PASS unchanged.
- **How sure** — Certain.
- **How to see it** — Apply the original census eligibility filter to planet 4 seed 6 and then apply the 20-row stratum threshold. The first filter retains one row. The second excludes it. Add that excluded row to 7,022.

## 4. Fifth-by-fifth diagnostics mix weighting and boundary definitions

- **Where** — `gates/g4a_rescore.py::shares`, `history` and the per-planet fifths output, alongside the prose about the middle fifths and tied boundaries.
- **What is wrong** — The printed planet table pools event mass over row exposure, which weights histories on a planet by how many comparable rows they contribute. The marked analysis gives those histories equal weight. The plan also calls for exposure and events by history and for the boundary-tie exposure of each extreme. The output lacks the history table and combines both extremes. Its cut exposure counts single rows split by fractional bin boundaries as well as genuine tied blocks.
- **Why it matters** — The raw planet totals are useful if labelled as such, while interpretation of the marked association should use its weighting. The middle-fifth description survives that check. The equal-weight rates across planets are **1.42, 2.08, 1.97, 1.92, 2.79** per 10,000. The top is highest on four planets. On planet 4 the third is 2.85 and the top 2.05, which is more precise than “close to it.” The displayed median 0.7% boundary statistic is reproducible as a combined share for cut blocks, with singleton splits included.
- **How sure** — Certain.
- **How to see it** — Compare the line summing `fifths_ev` and `fifths_exp` across histories with `pooled`, which averages incidences over histories. With 21 distinct population values, `shares` reports 0.4 rows of cut exposure despite no ties. The incidence calculations themselves share the fractional boundaries correctly.

## Checked and sound

- **Marked calculation.** For the verified records, extraction applies the original whole-century and eligibility filters, joins invention counts by band and year, and excludes missing and non-finite population values. None were excluded for those population reasons in the main arm. History, century and initial farming class define the strata. Tie sharing, the 20-row and nonconstant-population filters, row weights within history, equal planet weights, ratio conventions, stratified bootstrap order and percentile rule all reproduce the specified mark.
- **Writing the result.** “Consistent with” the population term is warranted as a descriptive reading of the point estimates on the same 20 pairs, with four per planet. The `nopop` interval includes 1, so “shows no such rise” should refer to the observed estimate. These are intervals for each arm's ratio. They give no interval for the arm contrast and do not establish the isolated causal contribution of the population term. The result describes the incidence of band-centuries with an invention. The plan page's opening status still says “not yet computed” and should be reconciled with its dated result section.
