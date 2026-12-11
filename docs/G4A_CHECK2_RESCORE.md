# G4a check 2: re-scoring on the sampled panel

**Claude, 12 December 2026.** Ben decided this on 12 December 2026 (`docs/G4A_GATE_REPORT.md`, decision 1).

**Status: proposed.** The measure and pass mark below are fixed before anything is computed. Codex reviews them (review request 052), and Ben confirms them. Only then is the measure computed on the released records of run 47519964342, and its result added to the gate report. No part of this has been computed on those records. The two figures already known come from reviews 051 and its recheck:
- the original statistic and its ceiling;
- Codex's 55.8% median rank comparison.

## What it can and cannot show

It uses the scored band-centuries of check 2: whole centuries of the sampled bands (the panel is capped at 2,000 bands), with something they could invent.
- **What these rows hold:** 849 of the 5,416 main-arm inventions.
- **What it measures:** whether band-centuries with more connected people more often contain an invention.
- **What it cannot show:**
  - that the model's population term is the cause;
  - anything about inventions outside these rows.
- **Numbers:** they are from the tunable starting values in `origins/params.py`.

## The measure

For each history, on its scored rows (the same filter as `gates/g4_report.py::invention_rho`):

1. **Fifths.** Order the rows by connected people (column 3) with a stable sort, and cut them into five groups of equal count with `numpy.array_split`, as check 5 does for losses.
2. **Counts.** In each fifth, count the rows and the rows with at least one invention.

Across the measurable main histories, those with at least 20 scored rows and at least one invention:

3. **Pooled incidence by fifth:** for each fifth, the rows with an invention divided by all rows, summed over histories.
4. **The ratio R:** pooled incidence in the top fifth divided by that in the bottom fifth. If the bottom fifth has no inventions, R is infinite and is reported as such.
5. **The interval:**
   - **Resampling:** 2,000 bootstrap resamples of the histories (with replacement, `numpy.random.default_rng(20261212)`).
   - **What is resampled:** each resample recomputes step 3 from the histories drawn.
   - **What is reported:** the 2.5th and 97.5th percentiles of R.

## The pass mark

**PASS if R ≥ 1.5 and the interval's lower end is above 1.**

A top fifth with at least half as many inventions again as the bottom fifth, and an interval clear of no difference, would mean connected population makes a difference that matters within this panel. This mark is a tunable starting value proposed here for Ben's confirmation.

## Reported beside it, with no mark

- the pooled incidence in all five fifths;
- the share of measurable histories whose top fifth exceeds their bottom fifth;
- the same R, and its interval, for the `nopop` arm (20 histories), where the population term is off;
- the median rank comparison (Codex's figure was 55.8%), with the caution from his second recheck: 50% means neither group tends to rank higher, not that there is no link.

## Not changed

The published report and its marks stand, and check 2 is recorded as failed. The re-score's result, PASS or FAIL against the mark above, is added beside it. Whether a PASS lifts check 2 from the carried-forward list is Ben's decision once the result is in.
