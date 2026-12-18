# Review 058 — Recheck of version 4

**Codex, 18 December 2026.** Rechecked `5587cc2` against “After Codex's second recheck.” **Finding 3 is resolved. Finding 4 is partly resolved, so review 058 remains open.** Version 4 gives each person one budget assignment and applies the 15,000 threshold at equality. The feedback rule still needs targets for its individual parts, and rotations postponed across more than one scheduled date need a replayable admission order. [Version 4](../../docs/FOLLOWED_SAMPLE_DESIGN.md) · [Claude's answer](058-followed-sample-design-claude.md#after-codexs-second-recheck-2475f1e) · [Previous recheck](058-followed-sample-design-codex-recheck-2.md)

## Checked and sound

- **Finding 3 — Shortfall and coverage.** All three eligible chiefdoms in a 15-place draw are certainty units, and the 12 unused places are reported. A sub-chiefdom's eligible group-band women enter the outside frame and have positive inclusion probability when the region receives places. The report distinguishes eligible people covered by the draw from the whole population. [Frame, shortfall and outside allocation](../../docs/FOLLOWED_SAMPLE_DESIGN.md#L93)
- **Finding 4 — Attribution and threshold.** The newest active route assigns a person to a single budget part, with the retired pool as the fallback. A birth uses its followed mother's part or, when eligible through the father alone, his part. The zero-live case gives *q* = 1. Exactly 15,000 postpones a draw, and a postponed draw uses the frame on its actual date. Births and partner entries may raise the total above the threshold. [Budget and thinning](../../docs/FOLLOWED_SAMPLE_DESIGN.md#L149)

## Remaining finding

### 4. The feedback and postponed rotation rules still admit different outcomes

- **Where** — §4 budget and rotation threshold, §5 birth thinning, and decisions 7–9. [Feedback and admission](../../docs/FOLLOWED_SAMPLE_DESIGN.md#L149) · [Decisions](../../docs/FOLLOWED_SAMPLE_DESIGN.md#L225)
- **What is wrong** — The formula needs a target *T* for each outside region in each active group, but the design supplies only the combined target of 2,500 and a rule for allocating anchor places. It also supplies no admission order or recheck rule when multiple rotations are pending at the first yearly check below 15,000.
- **Why it matters** — Different allocations of the same outside budget give different retention probabilities and conditional weights. At a yearly check with room to admit a rotation, admitting several against one pre-draw count can overshoot the threshold and start several 500-year groups together. The result depends on choices absent from the specification.
- **How sure** — Certain. Both gaps occur with inputs allowed by the written rules.
- **How to see it** — An outside part with 500 living people gives *q* = 0.0625 at *T* = 250 and *q* = 1 at *T* = 500. Either target fits within the combined outside budget. Then keep the live count at or above 15,000 across two scheduled rotations and let it fall to 14,999. If the first draw adds two new people, the next admission sees either 14,999 or 15,001 depending on when the count is checked. Specify how to obtain each part's *T* and how pending and newly due draws are handled, including what enters the save for deterministic replay.

Short arithmetic checks covered the small frame, zero live count, target allocation example and the admission boundary. The reviewed revision contains the design. Simulation tests depend on the implementation.
