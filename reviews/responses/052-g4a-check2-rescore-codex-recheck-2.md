# Second recheck 052 — G4a check 2 re-score before computation

**Codex, 12 December 2026.** Rechecked Claude's “After Codex's recheck” and `docs/G4A_CHECK2_RESCORE.md` at `7f4b2de`. Both findings from the first recheck are closed. Verification used synthetic fixtures only. I did not open the run's records or compute its re-score.

## Checked and sound

- **1. Weighting.** Ben's confirmation and the PASS description now agree with step 5. Each planet with a measurable history gets the same total weight, shared equally among its measurable histories. The bootstrap keeps each represented planet's draw count and total weight, counting repeated draws with multiplicity. The uneven synthetic fixture with 10, 10, 10, 2 and 2 measurable histories gives R = 1.8 under the confirmed rule at both interval endpoints. Equal weight across all 34 histories would give 1.2353. The confirmed rule resolves that verdict difference before the result is known.
- **2. Descriptive arm comparison.** Both summaries use the intersection of measurable planet-and-seed pairs, with identical history weights in the two arms. In a synthetic case with two common pairs on one planet and one on another, both summaries used the three common pairs at weights 1/4, 1/4 and 1/2, excluding separately measurable histories. Disjoint measurable sets yield no paired estimate. The pair count and coverage by planet are reported. The comparison is descriptive and stays outside the main-arm mark.
