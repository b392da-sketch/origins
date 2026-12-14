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
