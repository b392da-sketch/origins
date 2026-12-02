# Review 046 recheck — G4a gate readiness

Reviewed `eadda29` on `main` on 2 December 2026, including the fixes in `f17e61c` and Claude's answer.

**Hold the full gate for the provenance and polity evidence.** The fixes restore the original simple provenance case and the empire-duration input. Same-tick splits can still lose provenance, and the capped polity record can still change the inherited collapse verdict and the writing comparison. The remaining check 10 coverage and roster issues are in the report.

## Findings

### 1. The capped polity log can still change an inherited verdict

- **Where** — `gates/g3_report.py::collapses` and `recovered`, called by G3 check 4, and `gates/g4_report.py` around lines 548–575 for writing against tenure.
- **What is wrong** — The new lifetime summaries fix the inputs to the empire-duration check. The collapse and recovery check still reads the retained rows as its evidence without accounting for the missing prefix. The writing comparison acknowledges the cutoff, but it puts censored polities into tenure bins using the shortened spans.
- **Why it matters** — Losing early rows can alter G4 check 1 through G3 check 4. It also moves polities between the bins Ben asked to compare with writing. The lifetime summary lacks the settlement counts, population peaks and seat locations needed to reconstruct collapses and recovery after the gate.
- **How sure you are** — Certain for the reproduced change. Its frequency on planet 4 remains unmeasured.
- **How to see it** — Give one polity ten settlements and 100 people at years 10, 20, …, 60, falling to two settlements and 30 people at year 70. Give a second polity 75 people at the same seat at year 180 and end the fixture at year 1,200. Build a G4 record with all rows and again after applying a two-row cap and saving and restoring. Both records have the same lifetime summary, and both reports see one ended empire. G3 check 4 changes from **PASS**, one collapse and one recovery, to **FAIL**, zero collapses. A tier-2+ polity moves from the 50–200-year writing bin to the 0–50-year bin even though the report correctly reports the cutoff.

### 2. The order of a silent split and a same-tick loss still loses provenance

- **Where** — `gates/g4.py::transmission` around lines 231–287, `origins/state.py::new_band`, `origins/engine.py::PHASES`.
- **What is wrong** — The daughter takes the simulated technology when she is founded. The report copies her mother's provenance only after processing that tick's events. Fission precedes the annual technology phase, so the mother can lose a technique after the split in the same tick and be missing it when the report copies her holdings.
- **Why it matters** — The daughter knows the technique, but it is excluded from her check 4a denominator. Later adoptions from her can still lack hop counts for check 4b. Applying the end-of-tick holding can also attribute acquisitions that happened after the split to the daughter.
- **How sure you are** — Certain.
- **How to see it** — Emit a mother's invention in an earlier tick, create a group-mode daughter on a harvest tick, then set the mother's technique to zero and emit its loss in that tick. In the next tick record an adoption from the daughter. In a planet-1 checkpoint fixture, the daughter kept her inherited 0.5 level, reconstructed provenance was empty, and the adoption's hop count was `None`.

### 3. Any spell still counts toward both spell comparisons in check 10

- **Where** — `gates/g4_report.py::report`, check 10 around lines 394–463.
- **What is wrong** — The added mixed-contact threshold works. For the other two parts, `meas10` increases for any spell, regardless of whether that history provides persistent spell-years or a finished wild-origin or small-group spell.
- **Why it matters** — The report can pass the persistence and fade claims on evidence from fewer than half the histories, contrary to the coverage decision.
- **How sure you are** — Certain.
- **How to see it** — Supply three histories. In the first, include a persistent spell in dense herding conditions and a finished short spell in a small group. In the other two, give each only a finished three-year livestock-origin spell in a large group. Give two histories qualifying mixed-contact rows with higher deaths per person for the never-exposed group. The report prints **PASS** and counts spells in three of three, even though only one supplied evidence for either spell comparison. The original one-of-three mixed-contact case now correctly gives **—**.

### 4. An unrequested duplicate is counted as a missing requested history

- **Where** — `gates/g4_report.py::select` and `report` around lines 150–166 and 215–241.
- **What is wrong** — The report adds every duplicate identity to `missing`, including identities outside the request. The unrequested records are already excluded from the calculations.
- **Why it matters** — All requested results can be present and unique, yet the gate says a requested history did not complete and exits with the incompleteness status.
- **How sure you are** — Certain.
- **How to see it** — Request planets 1–3 and supply one completed record for each, plus two differently named files both identifying planet 5 seed 1. The report correctly names the extra identity, then also reports “1 of 3 requested histories did not complete: w5_s1.” A single extra is excluded without triggering incompleteness.

## Checked and sound

- **1, final stage.** I reran the original real year-3 checkpoint with the synthetic year-zero village, target year 4, `BUDGET=0` and `FINAL_STAGE=1`. `run_job.sh` exited zero, wrote a completed year-4 result and removed the checkpoint.
- **2, extinction.** Ending every band in the planet-1 fixture now writes a completed record, with empty goods-distance bins.
- **3, basic provenance.** The focused regression passes for a split across distinct ticks, a loss and recovery by the same band, and a downstream adoption with one hop. See finding 2 for the remaining same-tick case.
- **4, coverage.** The focused tests confirm that four distance bins, an omitted sourced good and one dry-irrigated cell leave their comparisons unmeasured. I ran check 6 through the full report. With one of three defined correlations per arm it shows **—** and one pair. At two of three per arm it passes and reports two pairs. The check 10 mixed-contact threshold also behaved as described above.
- **5, roster.** A requested duplicate was excluded from accounting and correctly made the report incomplete. A single extra was named and excluded. The workflow's duplicate-filename shell fragment detected a repeated result across two artifact directories and set status 6. The workflow still copies and publishes the files with a warning in the report.
- **6, empire lifetimes.** A capped record kept the same lifetime, sample count, empire flag and load/capacity sum across save and restore as the uncapped fixture. Both reports recognized the ended empire. See finding 1 for the other consumers of the capped table.
- **7, publication.** The helper returned 1 after three rejected pushes and returned zero when the second push succeeded, using a local stub. The workflow converts helper failure to status 5.
- **Launch request.** The tracked manifest plans 100 single-history jobs on planets 1–5: 50 main, 20 `nopop`, and 10 each for the other three arms. The default is 6,000 years after the first village. I verified the manifest on `main`. Launch on `gate` was outside this recheck.

The targeted gate and workflow suite passed **38 tests** with a 4 KB spill threshold. The staged run and controlled probes used Python 3.13 and NumPy 2.5.5 with the gate arithmetic settings. The recheck used short and synthetic fixtures. It did not independently repeat Claude's full suite, long-run event hashes, or hosted workflow.
