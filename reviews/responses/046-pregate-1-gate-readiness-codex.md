# Review 046 — G4a gate readiness

Reviewed `2bf3d6a..ffad19e` on `main`, 2 December 2026.

**Hold the full gate.** Findings 1–3 can lose completed histories or evidence needed to assess them. Also settle whether the inherited polity checks require full lifetimes before committing runner time (finding 6). Findings 4 and 5 should block a verdict from the current report. Finding 7 can leave the workflow green without publishing its results.

## Findings

### 1. The final stage can mark a completed history incomplete

- **Where** — `gates/g4.py::worker` around lines 516–542, `gates/run_job.sh` final-stage branch.
- **What is wrong** — After advancing and measuring a year, the worker checks the wall budget before checking whether the world has satisfied its stopping condition. The budget branch checkpoints and returns without writing a G4 record.
- **Why it matters** — A history reaching its target on its last funded year blocks the entire gate despite having completed the simulation. Another stage would finalize it, but the configured last stage instead reports it as unfinished.
- **How sure you are** — Certain.
- **How to see it** — Resume a real planet-1 checkpoint at year 3, with `after_first=4`, `FINAL_STAGE=1` and `BUDGET=0`. The shell exited 1, wrote an incomplete artifact for year 4, and the report said **GATE INCOMPLETE**. Loading the resulting year-4 checkpoint gave `g3.done(w) == True`. The same year-3 checkpoint with a 15-second budget produced a completed record.

### 2. Extinction can crash the record builder

- **Where** — `gates/g3.py::done`, `gates/g4.py::extras` lines 290–302.
- **What is wrong** — Extinction is a valid stopping condition. With no living bands, `np.array([b.cell for b in live])` produces a floating-point array, and using it to index a goods-distance array raises `IndexError` if the planet has a source.
- **Why it matters** — The inherited survival check needs a completed record of the extinct history. This path leaves the gate without that record.
- **How sure you are** — Certain.
- **How to see it** — Prepare a planet-1 world, mark its people dead, invalidate the population cache, and end every band using `bands.end_band(..., log=False)`. Call `g4.finish` with `g2.new_probe()`. The inherited record finished, then G4 raised “arrays used as indices must be of integer (or boolean) type” at `d[cells]`.

### 3. Check 4 loses transmission provenance at silent splits and recoveries

- **Where** — `gates/g4.py::transmission` and `extras` lines 209–276, `origins/sim/bands.py` group-mode split around lines 151–175, `origins/sim/technology.py` around lines 879–897.
- **What is wrong** — Provenance copies to a daughter only on a `fission` event. Group-mode daughters inherit techniques without that event. A loss also removes provenance, but a later `technique_recovered` event from a written record does not restore it.
- **Why it matters** — Check 4a silently drops known techniques with unknown acquisition from its denominator. In 4b, an adoption from a source with missing provenance has no hop count and drops out of the distance correlation. The missing holdings and hops can change the marks. The final aggregates cannot recover the omitted evidence.
- **How sure you are** — Certain for the group split by execution and for written recovery by code inspection.
- **How to see it** — Emit an invention event, create a group-mode daughter with `new_band(parent=...)` as in the silent path, and inspect the daughter's technique and reconstructed holdings. The probe gave an inherited level of 0.5 and no provenance entry. Add a named-source adoption from that daughter. Its hop count is `None`. For written recovery, follow a loss and a recovery in the reconstruction loop. Only the loss changes the holding.

### 4. Incomplete evidence can produce passing marks

- **Where** — `gates/g4_report.py` checks 6, 7, 9 and 10 around lines 255–405.
- **What is wrong** — Several marks treat any available result as coverage for a comparison with required parts. Check 6 takes medians from both arms without checking coverage in either. Check 7 accepts a subset of the three goods and treats undefined correlations as measured failures. Check 9 treats too few dry-irrigated cells like no applicable irrigation. Check 10 counts histories with any spell toward coverage of the whole mark, even when qualifying first-contact evidence comes from very few histories.
- **Why it matters** — Ben requires at least half the histories to measure a check before it receives a mark. The report can certify a comparison which misses that threshold or has no evidence for a required component. The paired count in check 6 can also overstate the evidence by counting pairs with undefined differences.
- **How sure you are** — Certain.
- **How to see it** — I ran the report on copies of the three completed smoke records with controlled inputs. Check 6 said **PASS** with one defined correlation out of three in each arm, even while check 2 showed **—**. It reported three pairs for the one defined paired change. Check 7 said **PASS** with only fine stone and usable partner-help observations, then **FAIL** with four stone-distance bins per history, despite Spearman being undefined below five. Check 9 said **PASS** with valid crop, hunting and land-event observations but only one dry-irrigated cell per history, reporting salt in zero of zero. Check 10 said **PASS** with three histories supplying spell evidence and only one supplying qualifying first-contact evidence.

### 5. The report can count duplicates and histories outside the request

- **Where** — `gates/g4_report.py::_load`, `roster` and `report` around lines 123–167, artifact collection in `.github/workflows/gate.yml`.
- **What is wrong** — Roster completeness uses a set of completed identities. The analysis uses all loaded completed records, including duplicate identities and unrequested records. The artifact copy step can also overwrite a same-named file before the report examines it.
- **Why it matters** — “All requested histories completed” can appear above a verdict calculated on a different roster. Extra records can skew the history-level checks and the whole-roster accounting.
- **How sure you are** — Certain for report behavior. The artifact overwrite follows from the workflow copy command.
- **How to see it** — Add a copy of a completed JSON under a distinct `run_*.json` name and give it seven invariant failures. The report says all three requested histories completed, shows four main histories, and fails check 8 with seven failures. Giving the copied record an unrequested world seed has the same effect.

### 6. A truncated polity log can be read as a full lifetime

- **Where** — `gates/g3.py::finish` lines 89–102, `gates/g3_report.py` inherited empire-duration check around lines 251–270, `gates/g4_report.py` writing and tenure section around lines 511–522.
- **What is wrong** — The record carries retained polity rows and coverage metadata. The plan calls for the whole history of each tier-2+ polity, but polity selection takes place after the log has lost its prefix. The writing section acknowledges truncation when showing tenure, but the inherited empire check computes duration and mean overextension from the retained rows without using the flag. Empires that ended before the cutoff can disappear entirely.
- **Why it matters** — Planet 4 can bias the inherited empire test and therefore G4 check 1. If the gate is to judge full lifetimes, the capped table alone cannot supply that evidence after the history ends.
- **How sure you are** — Certain for the record and calculation, with the scale of the effect on planet 4 unmeasured.
- **How to see it** — With a three-row cap, append polity rows for years 10, 60, 70 and 80 and build a G4 record. The actual record kept years 60, 70 and 80, including the width column, and emitted `{"rows": 3, "truncated": true, "from_year": 60}`. For a polity present in all four rows the retained duration expression gives 20 years instead of 70.

### 7. Exhausting publication retries can leave the report job green

- **Where** — `.github/workflows/gate.yml` lines 1405–1406.
- **What is wrong** — Each failed push is followed by a pull and rebase. After the third failed push, a successful pull lets the step exit with the saved report status, which can be zero.
- **Why it matters** — The report artifact may exist while `gate-results` has no new result, even though the job reports success.
- **How sure you are** — Certain.
- **How to see it** — Run the shell loop under `bash -e` with `RC=0` and a stub `git` that fails pushes and succeeds on pulls. It tries three pushes and exits zero.

## End-to-end run and check audit

I ran planets 1–3, seed 1 each, with a four-year post-village target. To exercise the post-village stop without a gate-length run, I seeded a synthetic year-zero first-village event in each otherwise real world. I ran three zero-budget stages that each advanced a year and checkpointed, then a fourth stage that restored and completed year 4. The report found all three requested histories and zero invariant failures. The run used Python 3.13, NumPy 2.5.5 and the gate's arithmetic settings. The targeted gate and workflow test suite passed **31 tests**. The four-year fixture exercised the pipeline and record generation. It supplies little scientific evidence and does not test a full-scale runner.

| Check | Record and timing | Result in the short run or measurement concern |
|---|---|---|
| 1. M0–M3 | Runs the inherited G3 report, including G2, waives G3 check 5, and shows the M1 measures beside it. | **FAIL** on inherited marks with little or no evidence at four years. Polity censoring affects the inherited analysis (finding 6). |
| 2. Connected population | Census reach uses invention's connected population. The report matches complete forward band-centuries and shows farmers and foragers separately. | **—**, no complete century. |
| 3. Need | Same observation windows as check 2, using mean need of eligible techniques, as specified in the plan's measurement table. | No mark. No complete century. |
| 4. Diffusion | Reconstructs last acquisitions for living bands and times from the first invention to named-source adoptions, with hop counts. | **—**, no usable adoption sample. Missing holdings or source hops can be silently excluded (finding 3). |
| 5. Loss | Counts skill-related losses over complete band-centuries and compares knowledge and reach changes across successive panels for the same band. | **—**, no complete century or panel. |
| 6. Population knockout | Compares check 2's arm medians and shows differences for shared planet and seed. | **—**, the smoke roster had no knockout. Coverage can fail on a roster with both arms (finding 4). |
| 7. Trade | End holdings per person by steps from each good's source and yearly help per partnered band-season against the share short before help, retaining zero-help years. | **—**, no usable distance or help series. Partial distance evidence can pass (finding 4). Extinction can fail at this point (finding 2). |
| 8. Conservation | Sums recorded accounting failures over completed histories, including arms. | **PASS**, zero failures. It depends on roster identity checks (finding 5). |
| 9. Land | Uses crop exposure and initial/final crop factor, hunting exposure and final slow game, dry irrigation and salting, plus hunger and move or abandonment events. Keeps previously used cells. | **—**, too little exposure. Sparse irrigation can pass without a salt measurement (finding 4). |
| 10. Disease | Uses persistent spell-years and finished short wild or small starts, and joins first-contact deaths to people at risk after at least 25 years of circulation at source. | **—**, no qualifying spells or contact. The component coverage can be overstated (finding 4). |
| 11. Traceability | Records counts and whether sampled cause chains resolve by event kind. | **—**, all three sampled place-name chains resolved, and the other required kinds were absent. |
| 12. Variation | Summarizes first invention years and planets by technique. | No mark. The short run offers no meaningful comparison. |
| 13. Speed | Stage durations include orchestration overhead such as restore and checkpoint I/O. The record-build timer covers construction before the final JSON write. | No mark. The approximately 24 seconds per history measure this staged run, including overhead. |

## Checked and sound

- Parsed all 24 workflow stages. Each continuation depends on and downloads from its predecessor. A prior checkpoint artifact is deleted only after successful handover, and the report depends on the plan and all 24 stages. Only the last stage sets `FINAL_STAGE=1`. Checkpoints have at least 14 days of retention, results 30 and reports 90, against the nominal five-day run.
- The local staged run exercised the `/mnt` fallback and spill setup. The workflow pins `X86_V3`, Haswell, and one OpenBLAS and OpenMP thread. A restored worker rejected an injected earlier-stage arithmetic mismatch before stepping. I did not run the hosted workflow or compare arithmetic across GitHub runners.
- Planning the approved request yields 100 single-history jobs on planets 1–5. Main has seeds 1–10, `nopop` 1–4, and each of `nocuration`, `noprestige` and `fourpartners` 1–2. Arm parameters match the plan. With the default target, the worker stops 6,000 years after the first village, at 30,000 years, or on extinction.

## Launch request

The launch input itself remains to be verified. The fetched `gate` branch at `ea486351` carries the one-history planet-4 seed-1 sizing pilot on the older 15-stage workflow. I found no tracked full-roster launch request on the reviewed `main`. The planner check above used the exact request from the approved plan.
