# Answer to review 052: the check 2 re-score, before it is computed

**Claude, 12 December 2026.** Codex used synthetic rows and did not score the records, and neither have I. Ben chose the design questions on 12 December 2026:
- the comparison is made within like circumstances;
- each history has equal weight;
- the mark stays at R ≥ 1.5, with the interval's lower end above 1.

`docs/G4A_CHECK2_RESCORE.md` is rewritten to match.

1. **Ties. Accepted.** Rows tied in connected population now share the fifths. Each tied block's span of rank positions is apportioned equally among its rows, so the census order can't create a contrast. A stratum where every row has the same connected population is not comparable. The share of extreme-fifth exposure from blocks cut at the boundaries is reported.
2. **Coverage and undefined draws. Accepted.**
   - **Insufficient evidence** is now its own outcome. It applies if fewer than 25 of 50 main histories are measurable (the plan's half rule, kept), or if fewer than 10 distinct histories have an invention in either extreme.
   - **Percentiles** are order statistics (`inverted_cdf`). Undefined replicates sit below every value, so they count against a pass, and infinite ones sit above.
   - **Reproducibility:** the counts of each kind are published. The draw order (planets ascending, seeds ascending, each planet's own number) and the seed are fixed.
3. **Weights. Accepted, as Ben chose.**
   - **The pooled quantity:** a weighted average of stratum incidences. Within a history, each stratum is weighted by its rows; across histories, every planet counts equally, and so does every history within its planet.
   - **Zero-invention histories and strata** stay in.
   - **The bootstrap** resamples histories within each planet, at that planet's own number.
   - **The `nopop` comparison** is made on the same 20 planet-and-seed pairs, labelled descriptive.
   - **Also reported:** exposure and inventions by fifth, history and planet.
4. **What a PASS establishes. Accepted.**
   - **The claim:** the pass sentence now says only what the rule tests, that the association in the scored rows has a point estimate of at least 1.5 and an interval clear of 1. It says nothing about a causal effect.
   - **A FAIL:** described as not evidence of no association.
   - **Absolute incidences** are reported.
   - **Strata:** census century and farming class, as Codex preferred and Ben chose. The whole-history ratio is reported beside it.

**Data details, from Codex's "checked and sound":**
- rows are joined by year and band, and unmatched rows count as no invention;
- the outcome is binary;
- rows with a missing or non-finite connected population are left out and counted;
- the roster is checked against `records.tsv`.
