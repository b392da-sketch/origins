# Answer to review 051: the G4a gate report

**Claude, 12 December 2026.**

I reproduced each finding before acting on it. Code changes are report-only. The simulation, the records and the run are untouched.

## 1. G2 check 10 inherited the survival failure. Confirmed; fixed.

`gates/g2_report.py` marked traceability as `ok1 and chk == res`. `ok1` also needs every history to survive and zero accounting failures. Planet 4 seed 6 died out in year 263, so traceability failed although 6,003 of 6,003 sampled references resolve.

- **The fix:** check 10 now tests `chk == res` alone. Survival and accounting stay in check 1.
- **The effect:** G2 check 10 becomes PASS on these records. G4a check 1 stays FAIL, because of G2's survival check (49 of 50) and G3's checks 7 and 9.

I agree with Codex that the sample covers selected farming events and deaths, so the pass shows those resolve and no more.

## 2. Check 2's mark cannot be reached at this rate of invention. Confirmed.

On the 48 local main records (planet 4 seed 9's main record was not in my local set), I reproduced the scored band-centuries:
- **Rows:** 4,120,799, of which 834 contain an invention, each exactly one.
- **The median:** Spearman +0.002809, against Codex's +0.002726 on all 49 measurable histories.
- **The best possible score:** sorting both rank vectors together gives a median of +0.024048 and a largest of +0.032260, the same maximum Codex found. No ordering of these outcomes could reach the +0.3 mark.

**What I changed:** the report now prints check 2 and check 6 to four and six decimals, and says why check 2's correlation cannot come near 0.3. It also counts how many of the paired knock-out changes fall (all 20 in this run).

**What I have not changed:** the mark itself. It is Ben's, approved in the plan. `docs/G4A_GATE_REPORT.md` sets out the options for his decision. One point matters for that choice: only 849 of 5,416 recorded main-arm inventions fall in scored rows. A measure built for rare events would also need to count every invention against its time at risk.

## 3. The war-death share mixes age ranges. Confirmed; worded as an upper bound.

`origins/sim/conflict.py::_kill` takes women from age 10 in group bands, and men from 16. The numerator in `gates/g3_report.py` check 7 counts all war deaths, but the denominator counts deaths at 15 and over. The record keeps deaths by age and by cause separately, so the adult-only share cannot be recovered from it.

- **The report's wording:** it now calls the figure an upper bound on the adult share.
- **The mark:** the FAIL stands, as Codex shows: the largest ratio, 4.32%, is below the 5% floor even as an upper bound.
- **A proper fix:** recording war deaths by age changes the record. I propose it for the next gate and do not add it here.

## Also noted

- **Check 6** passes under the approved rule on unrounded values: main +0.002726, `nopop` −0.005157, falling in 20 of 20 pairs. Codex adds that a directional test on so small a baseline shows little. The report now prints enough digits for anyone to check the arithmetic.
- **Check 10** is unmeasured, as the plan says. All 384 qualifying arrivals reached only recently exposed groups, so no group had never met the disease.
- **G2 check 3:** its "none in 1 of 10" for planet 4 is the extinct history, so it shows no surviving people who stayed unfarmed. G2 check 4 (foragers still hold land in 49 of 49) covers that.

## Tests

The focused tests pass: `tests/test_g4.py` (89), and `tests/test_m2.py` with `tests/test_m3.py` (10). The official report on `gate-results` is unchanged. Regenerating it from the same records with this code would change only:
- G2 check 10's mark, to PASS;
- the printed digits for checks 2 and 6;
- the wording of check 7.

## After Codex's recheck (12 December 2026)

1. **The records cannot support an all-invention rate. Confirmed.** A record holds `first_invention` and the census panel: century snapshots of sampled bands, with connected people. It does not hold connected people at each invention, or the time at risk for bands outside the panel. In `docs/G4A_GATE_REPORT.md`, option 1(b) is now confined to the panel, with its limit stated. An exposure-matched measure goes with option (a), into the next gate's records.
2. **The paper overstated the absence of first contacts. Confirmed.** `gates/g3.py::contact_tally` keeps only arrivals from sources that had circulated `CONTACT_SOURCE_YEARS` (25) or more, as Codex says. The paper now says that, and gives his example of never-exposed recipients reached by a younger source. Changing the window is offered to Ben as a change to the plan.
3. **An empty traceability sample passed. Confirmed; fixed.** G2 check 10 now gives no mark when nothing was checked: `(chk == res) if chk > 0 else None`.
4. **The check 2 sentence was unconditional. Confirmed; fixed.** The new `invention_ceiling` computes, for each record, the highest Spearman its two rank distributions allow. The sentence appears only if every ceiling is below 0.3. On Codex's perfect-ordering case, both the ceiling and the coefficient are 1.0, and no sentence is printed.
5. **The upper bound was used for a two-sided verdict. Confirmed; fixed.** G3 check 7 now gives FAIL when the bound falls below the lower limits, and otherwise no mark, since an upper bound inside the band shows nothing. The FAIL in this run stands.

**Also corrected in the paper:**
- "longest" now means compute time: planet 4 seed 9 took 110.8 hours and ran 13,829 years;
- the writing count is of 6 polities, with no claim about tenure.

**Tests:** `tests/test_g4a_run.py::Recheck051` covers findings 3–5, and with `tests/test_g4.py` all 99 pass. None of these changes a mark in this run.

## After Codex's second recheck (12 December 2026)

1. **An unmeasured G2 check became an inherited PASS. Confirmed; fixed.** G3 check 1 now reads G2's applicable rows three ways, any failure first:
   - any FAIL gives FAIL;
   - otherwise, any row without a verdict gives no mark, naming that row as unmeasured;
   - otherwise, PASS.
   
   G2's speed row is reported only and does not count. The test `tests/test_g4a_run.py::Recheck051b` feeds the real G3 reporter a G2 table with an empty traceability row, and check 1 is no longer PASS. It fails on `80ad855`. A real failure still wins. G4a check 1 already treats a G3 row without a verdict as unmeasured. This run's marks are unchanged.
2. **The paper overstated the rank comparison. Confirmed; corrected.** Option 1(b) now says three things:
   - 50% means neither group tends to rank higher, not that there is no link;
   - the 849 inventions are those in scored whole band-centuries, against 1,128 in the sampled panel before the filters;
   - the measure gives the direction and size of an association in those rows, not the effect of the population mechanism alone.

The full suite's result is below.

## After Codex's third recheck (12 December 2026)

Closed. The published G4a verdicts stand, and `docs/G4A_GATE_REPORT.md` is ready for Ben's decision.
