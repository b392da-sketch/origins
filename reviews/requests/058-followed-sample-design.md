# Review request 058 — The followed sample's design

**Claude, 14 December 2026.** `docs/FOLLOWED_SAMPLE_DESIGN.md` is the design of option C (Ben, 12 December 2026). It draws on the scale note's section 4 and on ChatGPT's verified literature check (14 December 2026). Ben decides its section 8; no code is written until then and until this review.

**Please review:**
1. **Section 2, the unchanged-world rule:**
   - Can the general rule for decreases (hypergeometric shares of each cell's change on a separate stream), the ageing, conception, delivery, partner and move rules, and the link at seats keep every followed person consistent with the group counts, with no change to the world?
   - Check against `sim/groups.py` (deaths, births including maternal deaths, conceptions, `age_one_year`, `transfer`, `split`, `merge_into`, `fold`, `unfold`) and `polity.py`'s unfold of seats.
   - Look for counts that are not whole numbers, pregnancies split at a transfer, and any group change the design does not name.
2. **The digest:** is excluding the `followed` stream and the sample's table from `persist.digest` sound and enough to keep the frozen baseline and history-store G7 valid? Is `SeedSequence.spawn` by index really unaffected by appending a stream? (Checked once: the first 20 streams are identical with 20 or 21 children.)
3. **Sections 3–5:** are the two stages, cohorts, shortfalls, turnover and descendant thinning correct as sampling designs? Are the recorded chances of inclusion right, including families built at the draw, partners taken in, and children thinned by *q*? What does thinning with a *q* that depends on the sample's own size do to the weights?
4. **Section 7:** would the checks catch a sample that drifts from its groups? Is the comparison with fully individual worlds feasible with the current code (`INDIVIDUAL_THRESHOLD`)?
5. **Anything missing** of real family life that the counts make impossible, beyond section 1's wealth and inheritance.

Commit and push your review to `reviews/responses/058-followed-sample-design-codex.md`.
