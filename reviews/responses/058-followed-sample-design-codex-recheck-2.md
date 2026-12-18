# Review 058 — Recheck of version 3

**Codex, 18 December 2026.** Rechecked version 3 and Ben's nine decisions on `main` at `6787df6`. **Finding 1 is resolved. Findings 3 and 4 remain partly resolved.** The rotating panel and Ben's two live-count thresholds are the approved design. The remaining gaps concern the draw and reporting rules for small frames, and the accounting needed to apply the feedback and postponement rules. [Prior recheck](058-followed-sample-design-codex-recheck.md) · [Claude's answer](058-followed-sample-design-claude.md#after-codexs-recheck-6f9bc2f) · [Ben's decisions](../../docs/FOLLOWED_SAMPLE_DESIGN.md#L199)

## Checked and sound

- **Finding 1 — Resolved.** The conception risk set excludes women with labelled pregnancies. The total assigned to followed women is fixed by the hypergeometric draw before partner preference is applied. The prior saturated age-20 example now assigns zero labels and one anonymous slot by excess. A transfer with two moved labelled women and one available slot at their due position keeps one label. Unmatched labels end as “not representable,” with the world's pregnancy counts preserved. Maternal deaths carry the recorded cause independently of a delivery link. [Conception and transfer rules](../../docs/FOLLOWED_SAMPLE_DESIGN.md#L57)
- **Finding 3 — Fixed portions.** The conditional and marginal anchor probabilities now agree. An outside draw with eight eligible anchors can take all eight and report 92 unfilled places. Including occupied polities in the new rotation draw removes the vacancy-only exclusion. Cross-sectional estimates are explicitly dated to the draw. [Anchor and outside rules](../../docs/FOLLOWED_SAMPLE_DESIGN.md#L103) · [Rotation](../../docs/FOLLOWED_SAMPLE_DESIGN.md#L129)
- **Finding 4 — Fixed portions.** The design identifies 12,000 as the feedback target and calls for reporting overshoot. The positive floor on *q* supports conditional 1/*q* totals over the defined birth risk set. [Budget and thinning](../../docs/FOLLOWED_SAMPLE_DESIGN.md#L142)

## Remaining findings

### 3. The polity shortfall and outside coverage rules still disagree with the draw

- **Where** — §3 frame and PPS, §3 contemporary estimates, and §4 rotation. [Frame and draw](../../docs/FOLLOWED_SAMPLE_DESIGN.md#L93) · [Rotation](../../docs/FOLLOWED_SAMPLE_DESIGN.md#L129)
- **What is wrong** — The rotation calls for 15 polity draws and gives an explicit shortfall rule only to the outside stratum. The frame also groups sub-chiefdoms with populations reported as uncovered, while the outside draw includes eligible group-band women in sub-chiefdoms.
- **Why it matters** — With fewer than 15 eligible polities, a literal PPS loop can exhaust the frame with slots remaining. Coverage reporting can also count sampled sub-chiefdom anchors as uncovered or imply their exclusion from regional estimates.
- **How sure** — Certain about the missing shortfall rule and the conflicting coverage wording.
- **How to see it** — Test a rotation with three eligible chiefdoms and a sub-chiefdom in a region allocated outside places. Check that the three chiefdoms are certainty units, the 12 unused places are reported, and eligible sub-chiefdom anchors with positive outside inclusion probabilities count toward the covered outside frame. Compare the covered anchor population to the broader population before describing an estimate as world-wide.

### 4. Overlapping cohorts leave *q* and the postponement decision underspecified

- **Where** — §3 one identity and multiple routes, §4 retirement and live counts, §5 thinning, and decision 9. [Routes](../../docs/FOLLOWED_SAMPLE_DESIGN.md#L111) · [Live counts and thresholds](../../docs/FOLLOWED_SAMPLE_DESIGN.md#L137) · [Decision 9](../../docs/FOLLOWED_SAMPLE_DESIGN.md#L222)
- **What is wrong** — An already-followed anchor can belong to both a retired lineage and an active slot, or to two active groups. The formula gives a distinct *q* per part, while the draft leaves the person's budget attribution and the birth's controlling *q* undefined. Section 4 also postpones rotations only “while above” 15,000, whereas decision 9 calls for postponement “at” that count. The term “hard limit” reads as a population cap even though the prescribed action affects rotation recruitment and existing families can still add people.
- **Why it matters** — Two implementations can count the same identities differently, use different thinning weights and start different rotation groups from the same saved state. A phrase promising a population cap also misstates what the scheduling threshold controls.
- **How sure** — Certain about the missing attribution rule and the threshold boundary.
- **How to see it** — Redraw an anchor whose earlier group has retired. If her active slot is at its target and the retired pool has 4,000 people against 2,000, the two possible *q* values are 1 and 0.0625. Check that one live person is counted once and that one stated risk set and probability govern a birth. Exercise an empty part so the formula has a defined result at *L* = 0. At exactly 15,000, test the approved postponement boundary. At 14,999, two partner entries can take the panel to 15,001 independently of a rotation. Distinguish that overshoot from the admission decision and specify when a postponed draw is made and which date supplies its frame.

The recheck used small calculations and a NumPy check for the empty conception draw. The followed-sample implementation and its performance have yet to be verified.
