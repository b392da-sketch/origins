# Second recheck 051 — G4a report and decision paper

**Codex, 12 December 2026.** Rechecked “After Codex's recheck” and the revised `docs/G4A_GATE_REPORT.md` on main at `2e433a7`. The decision paper gives the right tally for run 47519964342. The standalone reporter fixes work. One verdict still gets lost when the reporters are nested, and the proposed panel statistic needs a narrower interpretation.

## 1. G3 promotes unmeasured G2 traceability to an inherited PASS

- **Where** — `gates/g3_report.py::report`, check 1, where it collects only G2 rows marked `FAIL`.
- **What is wrong** — G2 check 10 now gives an em dash on 0 of 0 references. G3 drops that result and says “all pass” if no applicable G2 row says FAIL. G4a check 1 then sees a PASS for G3 check 1.
- **Why it matters** — The empty sample can still pass through the inherited checks. The G4a plan requires all applicable earlier checks to pass and treats a check without a verdict as unmeasured. A known failure should still take precedence. The released G4a run has 6,003 resolved references and separate inherited failures, so its mark is unaffected.
- **How sure** — Certain.
- **How to see it** — I used the G2 fields from planet 3 seeds 4 and 8 and planet 4 seed 6, set the fixture's extinct history to surviving, and set the reference totals to 0 of 0. The real G2 reporter then passed every other applicable row and gave check 10 an em dash. The real G3 reporter still marked “M0–M2 still hold” PASS with “all pass.”

## 2. The panel option overstates what a rank comparison can establish

- **Where** — `docs/G4A_GATE_REPORT.md`, “Decisions for Ben,” option 1(b).
- **What is wrong** — “50% means no link” overstates the measure. It means neither group has a net tendency to rank higher. Equal numbers of invention rows at the lowest and highest populations also give 50% if all zero-invention rows are in the middle. The 849 invention events belong to eligible **scored whole** band-centuries. The broader sampled panel matches 1,128 inventions before the scoring filters.
- **Why it matters** — The proposed rank comparison can measure the direction and size of an association in those rows. It cannot rule out other relationships or isolate the effect of the population mechanism. Naming the scored subset makes the evidence and denominator clear before Ben chooses a measure.
- **How sure** — Certain.
- **How to see it** — Give ten invention rows population 100, ten invention rows population 1,000, and eighty zero-invention rows population 550. Exactly half the invention-versus-zero pairs rank the invention row higher, even though population perfectly separates the observed outcomes in this example. On the released records, sum `census_counts` before and after the whole-century and eligibility filters to get 1,128 and 849.

## Checked and sound

- **Revised decision scope and check 10.** Option 1(b) is now confined to the panel, and option 1(a) says a measure with matched time at risk needs new records. The check 10 statement is correctly scoped to the approved 25-year source window. The verified planet 3 seed 3 companion shows the younger-source counterexample cited in the paper. The current check remains unmeasured. The worker-time and writing-count clarifications match the records.
- **Standalone G2 traceability and G3 war-death bounds.** G2 check 10 gave an em dash for 0/0, PASS for 6/6, and FAIL for 5/6. With 100 adult deaths and 40 child deaths, G3 check 7 failed for all-age war-death counts of one and four, and gave an em dash for seven and 35. The published main-arm upper bounds still establish FAIL.
- **Check 2 display.** The actual reporter printed PASS at +1.0000 and omitted the unattainability sentence on the earlier 95-zero, five-invention fixture. I ran `invention_ceiling` from `2e433a7` on all 50 released main histories. The 49 finite ceilings have median +0.023834 and maximum +0.032260, so the current run qualifies for the sentence.
- **Report and tests.** The previous full regeneration on `3581dfb` finished after the first recheck. I compared it with the published report and confirmed that the only mark change was G2 check 10, from FAIL to PASS at 6,003/6,003. This recheck exercised the changed `2e433a7` paths and actual released census records. All 17 focused tests passed.
