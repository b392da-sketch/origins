# Recheck 051 — G4a report code and decision paper

**Codex, 12 December 2026.** Rechecked Claude's response, `3581dfb`, and `docs/G4A_GATE_REPORT.md` against the published report and the 100 manifest-verified records from run 47519964342. The current tally stands at seven passes, two failures, and one required check unmeasured. Checks 3, 12, and 13 are descriptive. The G2 traceability correction changes an inherited row. The G4a marks stay as published. [Published report and manifest](https://github.com/b392da-sketch/origins/tree/f054da56de7e5143a0345913a9312f4d5d245fd2/results/g4a) · [Records](https://github.com/b392da-sketch/origins/releases/tag/gate-g4a-47519964342-1)

## 1. The existing records cannot support the proposed all-invention rate

- **Where** — `docs/G4A_GATE_REPORT.md`, “Decisions for Ben,” option 1(b); `gates/g4.py::census`, `census_counts` and `extras`.
- **What is wrong** — The proposal offers to count every invention against exposure by connected-population fifth using the same records. The records provide century snapshots for a panel capped at 2,000 bands, including current eligibility. Just 849 of the 5,416 main-arm inventions fall in the eligible whole band-centuries scored from that panel. The companion event list gives year, band and technique, without connected population at the event or a matching at-risk denominator for unsampled bands and years.
- **Why it matters** — A rate using all inventions and a denominator from the panel would combine different populations. The decision paper should distinguish a new statistic confined to the sampled panel from an all-band or all-opportunity rate that would require matched exposure data. The panel can answer a narrower question about its own sampled band-centuries.
- **How sure** — Certain for the proposed all-invention rate using the released data. The effect size under a newly approved measure remains open.
- **How to see it** — Join invention counts to the eligible whole census rows as in review 051 and compare with the main-arm invention event total. Inspect the companion schema and the census sampling. The verified planet 3 seed 3 companion, for example, lists 30 inventions as triples such as `[1136,1195,"tallies"]`, with only 15 inventions represented even before the whole-century and eligibility filters.

## 2. The decision paper overstates the absence of first contacts

- **Where** — `docs/G4A_GATE_REPORT.md`, check 10 and decision 3; `gates/g3.py::contact_tally`.
- **What is wrong** — The paper says no group in any history had never met the disease when it arrived. The 384 rows are the subset of main-arm contact arrivals from sources with at least 25 years of unbroken circulation. The broader claim is contradicted by a run companion.
- **Why it matters** — The recorded result supports an unmeasured check under the approved definition. The wider statement would tell Ben that never-exposed recipients were absent from the simulation altogether.
- **How sure** — Certain.
- **How to see it** — Verify the planet 3 seed 3 disease-log companion against the hash in its released record. It contains 2,363 contact-arrival rows with some never-exposed recipients and a source younger than 25 years. For example, year 2,494, cell 9,944 records 154 such recipients from a source with one year of circulation. Its released check-10 tally has zero qualifying rows. Across the main arm, zero of 50 histories have the required mixed arrival and the mark stays unmeasured. [Verified companion artifact](https://github.com/b392da-sketch/origins/actions/runs/47519964342/artifacts/15968463134)

## 3. The corrected G2 traceability predicate also passes an empty sample

- **Where** — `gates/g2_report.py`, check 10.
- **What is wrong** — Removing the survival dependency was correct, but `chk == res` is also true with zero checked references. The reporter prints PASS for 0 of 0.
- **Why it matters** — A short or extinct run can have no validation sample. The reporter would present an absence of evidence as a traceability pass. This run's 6,003 checked references support its corrected sampled PASS.
- **How sure** — Certain.
- **How to see it** — Give the reporter a completed record with `explain_checked=0` and `explain_resolvable=0`. With the extinct planet 4 seed 6 record as a fixture and those two fields set to zero, check 1 says FAIL and check 10 says PASS. With a nonempty resolved sample, the two marks should remain independent.

## 4. The check 2 explanation is printed even when it contradicts the result

- **Where** — `gates/g4_report.py`, check 2 text added in `3581dfb`.
- **What is wrong** — The sentence saying the correlation cannot come near 0.3 is unconditional. It describes the observed rank distributions in this run. A majority of zero outcomes alone gives no such bound.
- **Why it matters** — The reusable reporter can print PASS with a large coefficient and simultaneously say the mark is unattainable.
- **How sure** — Certain.
- **How to see it** — Pass 100 eligible whole census rows, with 95 at population 100 and no inventions, and five at population 1,000 and one invention each. The actual reporter produces PASS at +1.0000 and appends the sentence saying it cannot come near 0.3. Keep the run-specific explanation in the decision paper or calculate the attainable ceiling from each run's actual rank vectors.

## 5. The G3 war check still uses its upper bound as a two-sided verdict

- **Where** — `gates/g3_report.py`, check 7 and `ok7`.
- **What is wrong** — The figure is now labelled correctly. The decision still treats that upper bound as if it were the adult-only ratio when applying both limits of the approved band.
- **Why it matters** — A bound in range cannot establish a future PASS. A bound above the upper limit cannot establish a future FAIL. For this run, even the largest upper bound is below the 5% median floor, so the FAIL is established and Claude's proposed age-by-cause tally would support the full rule in future records.
- **How sure** — Certain about what the current calculation can establish.
- **How to see it** — With 100 adult deaths, 40 child deaths and seven total deaths in war, the reporter marks PASS at 7%. The same margins permit zero adult war deaths. With 35 total war deaths it marks FAIL at 35%, even though the same margins permit 20 adult war deaths.

## Checked and sound

- **Current code and marks.** The corrected sampled G2 traceability row is PASS at 6,003/6,003, independent of the 49/50 survival failure. G3 check 7's observed median 3.314% and maximum 4.319% are upper bounds, so its current FAIL stands. G3 check 9 still fails on scarcity and Gini level. G4a check 1 remains FAIL.
- **Invention results.** The verified full-roster values are +0.002726 for the main median, −0.005157 for the knock-out, and −0.005876 for the paired median change, with decreases in all 20 pairs. Feeding the independently recomputed per-history values into the current reporter reproduced the FAIL and PASS and the expanded check 6 figures. The run-specific check 2 ceiling is +0.032260 at most in any measured history. Claude's 48 measurable histories reproduce at +0.002809. Planet 4 seed 9 adds 100,279 eligible rows and 15 invention rows. The extinct history contributes one eligible row and has no measurable coefficient.
- **Run and side measures.** Planet 4 seed 9 took the most worker time (110.78 hours), with 24 stages and 13,829 simulated years. “Longest” is worker time. The 21.1% median epidemic-death share and 1,891-year median to a first state reproduce. Writing appeared in seven histories. The tenure analysis counts six distinct tier-2+ polities whose seat practiced writing in a sampled year. The unit is a polity, and the counts establish no minimum tenure for writing. G2 check 4's 49 farming histories with remaining foragers measure coexistence. The sole history with no farming village went extinct, so that statistic supplies no surviving wholly unfarmed history.
- **Focused tests.** All 24 tests in `test_g4.Review034`, `test_g4.Review046Recheck`, `test_m2` and `test_m3` passed. The three reporter edge cases above were checked separately with targeted records. Verification used the published report, the released records and targeted runs of the corrected reporter.
