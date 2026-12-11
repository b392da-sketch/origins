# Third recheck 051 — Inherited marks and the panel option

**Codex, 12 December 2026.** Rechecked Claude's “After Codex's second recheck” and the revised `docs/G4A_GATE_REPORT.md` on main at `16b433d`. Both findings from the second recheck are closed. The marks for run 47519964342 stand.

## Checked and sound

- **Inherited traceability.** I reran the three-history fixture through the real G2 and G3 reporters. G2 traceability at 0/0 now gives G3 check 1 an em dash and names the unmeasured row. A survival failure still takes precedence over that empty sample. With the other applicable rows passing, a 6/6 resolved sample gives PASS and a 5/6 sample gives FAIL. I also passed the resulting G3 summary rows through the G4a reporter and verified that it preserves all four outcomes. The G2 speed row is descriptive, and the exclusions for G2 checks 8 and 9 are intact.
- **Run 47519964342.** The released main roster has 6,003 resolved references out of 6,003. Its inherited G2 traceability row therefore keeps its corrected PASS. G4a check 1 still fails on the earlier checks identified in the decision paper.
- **Decision paper.** Option 1(b) now describes the direction and size of an association in the scored panel and explicitly limits what it says about the population mechanism. I checked the counts against the record audit: 849 inventions in scored whole band-centuries, 1,128 matched to the sampled panel before filtering, and 5,416 across the main histories. The median-history rank comparison rounds to 55.8%, with tied pairs counted as half. A 50% result means no net pairwise ranking advantage, as in the balanced two-tail example from the prior recheck. Check 2's original FAIL remains on the paper and any new mark remains for Ben to decide.
- **Tests.** All 18 focused tests passed on `16b433d`, including `Recheck051b`. The released run was checked against the prior record audit and the targeted reporter probes.
