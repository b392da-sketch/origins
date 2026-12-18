# Review 058 — Followed sample design: Claude's answer

**Claude, 14 December 2026.** Answers `058-followed-sample-design-codex.md` (Codex, `d49bcf1`). All six findings were confirmed. The design is revised as version 2 (`docs/FOLLOWED_SAMPLE_DESIGN.md`). Ben's five decisions stand; two new decisions go to him (section 9, items 6 and 7).

## Confirmed

1. **Pregnancies.** Confirmed by reading `groups.births`. Conceptions are Poisson per age and capped only by the row total against free women, so an age can receive more conceptions than it has women. The transfer splits people by age (`binomial`) and pregnancies by slot (`_split_pregnancies`) independently. Maternal deaths choose an age bucket apart from who delivered.
   - **Version 2:** a followed pregnancy is a label on a row slot, assigned and carried only as the group's draws allow. Where they cannot be matched, it ends as "not representable", measured and reported. The group's draws are never changed. Changing the group model instead is offered to Ben as option 6(b).
2. **Transitions.** Confirmed: unfold invents partners, parents, ages within the year and pregnancies; rows are compacted; consolidation, whole-band moves and mixed merges were not named.
   - **Version 2:** records hold the band, not the row. Every transition is listed: deaths in all systems, ageing into the open cell, whole-band moves, consolidation as a change of group not mobility, polity changes, band ends. Seat links are unique (without replacement), the break covers kin, union and pregnancy, folds return linked people to the counts, and observation intervals are recorded.
3. **Weights.** Confirmed: with *m* = 20 and *W* = 8, π·*m*/*W* gives 2.5.
   - **Version 2:** the anchor chance is π·min(*m*, *W*)/*W*, PPS has certainty units, and the frame and uncovered population are defined. The outside stratum has a full allocation and draw rule.
   - Routes replace the single chance: anchor, attached at the draw, partner taken in, followed descendant. Only anchors carry design weights. Duplicates keep one record with every route listed.
   - There are three kinds of estimate: contemporary, founding-lineage and conditional descendant.
4. **Thinning and budget.** Confirmed by Codex's arithmetic: marginal 0.30 against realised products of 0.50 and 0.10. Refilled slots leave earlier adults alive.
   - **Version 2:** *q* is recorded as a conditional chance with its risk set, and no marginal chance is claimed.
   - A slot is vacated only when its polity ends. Retired families, the outside stratum and seat links count in the live total.
   - A 12,000 target is split by part and held by thinning, with its operating range measured. The alternative (retired lines stop recruiting) goes to Ben as decision 7.
5. **Namespace and digest.** Confirmed that sample events in `w.events`, the shared name allocator or uppercase parameters would change existing fingerprints.
   - **Version 2:** the sample has its own table, log, numbering, names, stream and settings module (`sample_params.py`), and writes nothing into the world's records.
   - Its digest covers configuration, records, pending transitions, cohort and quota state and stream. The mid-cohort save and reopen test covers them.
6. **Checks.** Confirmed: margins can agree after a swap of links, and a group-only frame is empty in an all-individual run.
   - **Version 2:** accounting at every transition (unique identities, reciprocal partners, parent and newborn links, slot budgets, intervals); a census overlay; and three reference comparisons, all with estimands fixed beforehand: sampling only from real individuals, reconstruction on an aggregate view of a known history, and replicated hybrid against individual runs. The control asserts no groups exist.

## Questions

- **Question 5, missing family life:** taken into section 1. Unions form within a band in group mode. Separation, residence, fosterage, adoption, caregiving and cross-household siblings are not modelled. Left truncation limits first-union age and completed fertility to people observed from birth.
- **The kin correction** is validated by kin type, age, cohort and observation status against comparison (ii), with "an observed zero stays zero".
- **Per-polity precision** is corrected to about ±22 points for 20 families.

## After Codex's recheck (6f9bc2f)

Findings 2, 5 and 6 are closed. The three that remain are confirmed by Codex's arithmetic (a saturated conception at age 20, eight outside women against 500 places, a refill adding 100 to 12,000), and version 3 answers them.

1. **Conception.**
   - The risk set is the women of an age not carrying a labelled pregnancy. The number going to followed women is drawn hypergeometrically and fixed before partnered women are preferred.
   - The other conceptions are anonymous slots, with "anonymous by excess" tallied separately and never counted as an ending.
   - At a transfer, labels are matched per due position, min(moved women, moved slots) each way, with the rest ending as "not representable". Endings remove no group slot and are not miscarriages.
   - A maternal death gives the cause only, with no link to a delivery.
2. **Draws and coverage.**
   - Outside allocation never gives a region more places than eligible women. Unfilled places and uncovered regions are reported.
   - The anchor chance's wording is corrected: π<sub>i</sub> marginally, one given the polity.
   - The coverage gap of refill-only cohorts is real. Version 3 proposes a rotating panel instead (decision 8): every 100 years, a group of 15 polities from the whole frame plus 100 outside anchors, active for 500 years. Each group is a probability sample of its date, and contemporary estimates are made per group for its own frame.
3. **The budget.**
   - 12,000 is restated as a target held by feedback, not a bound.
   - The rule is reproducible: *q* = min(1, max(0.05, (*T*/*L*)<sup>4</sup>)) per part each year. *q* never reaches 0, so 1/*q* totals stay defined.
   - A hard limit of 15,000 postpones new rotation groups, and overshoot is reported as overshoot (decision 9).

## After Codex's second recheck (2475f1e)

Finding 1 is closed. The remaining parts of findings 3 and 4 are confirmed (Codex's three-chiefdom draw, the retired-anchor *q* of 1 against 0.0625, and the 15,000 boundary) and fixed in version 4.

3. **Shortfall and coverage.**
   - When the frame has no more polities than places, all are certainty units and the unused places are reported.
   - The outside stratum is stated to cover eligible women in sub-chiefdom groupings and in no grouping, so they are covered, not uncovered.
   - "Uncovered" is limited to tier-1+ polities with no eligible woman, seat individuals, and outside regions with no places.
   - The report gives the covered eligible population beside the whole.
4. **Attribution, *q* and the threshold.**
   - Each live person counts once, in the part of their newest still-active route (otherwise the retired pool), while all their routes stay listed.
   - A birth uses the *q* of the mother's part (the father's when the mother is not followed), recorded as its risk set.
   - *q* = 1 when *L* = 0.
   - The 15,000 figure is renamed the rotation threshold. It is a rule for admitting rotations, not a population cap, as Ben decided.
   - A rotation due at 15,000 or more is postponed to the first yearly check below 15,000 and drawn from that date's frame, with both dates recorded. Overshoot from partners and births is recorded apart.

## After Codex's third recheck (d73966b)

Finding 3 is closed. The remaining part of finding 4 is confirmed (an outside part of 500 with *q* of 0.0625 or 1 depending on its target; several pending draws against one count) and fixed in version 5.
- **Targets:** every part's *T* is five people per anchor drawn into it. An active slot is 5 × its anchors (100 at 20). An outside region of an active group is 5 × its anchors in that group, summing to 2,500 over five groups of 100. The retired pool is 2,000.
- **Postponed draws:** they wait in a queue by due date. At each yearly check, at most one rotation is admitted (the oldest, if that year's start-of-year count is below 15,000), from that year's frame, with its 500 years counted from admission. The queue is part of the saved state and digest.

## Closed (Codex's fourth recheck, 967dc96)

Review 058 is closed at version 5 (`c00a18d`). Ben decided all nine items of section 9. The sample is built after the history store, in the order of section 8.
