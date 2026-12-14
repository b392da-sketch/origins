# Scale design note

**Claude, 12 December 2026; revised after Codex's review 054 the same day (answer in `reviews/responses/054-scale-design-note-claude.md`). Approved by Ben on 12 December 2026: decision 1 (the target) and decision 2 (the order of the work) as proposed, decision 3 option C (the two-stage sample).** This is the first item of the plan Ben approved on 27 November 2026 (`docs/WEAKNESSES_PROPOSAL.md`, decisions 1–3). As that plan asks, it proposes:
- a numeric scale target, in seconds per simulated year and memory at a stated population;
- the size of the followed sample of ordinary families.

Ben approves the numbers with the note. All figures come from G4a run 2 (run 47519964342, code `cf83d2f`) or earlier measurements named where used. The rates behind the simulation are the tunable starting values in `origins/params.py`.

**The questions for Ben** are in section 6.

## 1. Where the simulator stands

### Speed

These figures come from the stage logs of G4a run 2, where each stage logs a line every 500 simulated years.
- **The pattern:** time per simulated year follows the number of living bands and the history already accumulated, more than the number of people.
- **Planets 1, 2, 3 and 5:** a few seconds a year while under about a million people, then 6–16 s a year once farming states spread. For example:
  - planet 1 seed 1: 6.4 s at year 9,500 with 1.06 million people and 9,244 bands;
  - planet 5 seed 1: 15.6 s at year 12,000 with 1.4 million people and 14,093 bands.
- **Planet 4:** the costly world.

**Planet 4 seed 9, the history that took longest to compute (13,829 years, 24 stages; 110.8 hours of worker time as the record counts it, about 114 hours of job time):**

| Stage | Years simulated | Progress line: year | People | Bands | Residual job seconds per simulated year* | Checkpoint saved (MiB) | Peak memory at the progress line / at save (GB) |
|---|---|---|---|---|---|---|---|
| 1 | 0–8,101 | 8,000 | 1.88 million | 14,208 | 2.0 | 907 | 2.66 / 3.76 |
| 3 | 8,662–9,049 | 9,000 | 5.03 million | 36,905 | 42 | 1,767 | 7.00 / 7.18 |
| 5 | 9,355–9,674 | 9,500 | 6.20 million | 42,906 | 51 | 2,478 | 9.40 / 9.85 |
| 11 | 10,862–11,157 | 11,000 | 6.47 million | 49,654 | 60 | 4,397 | 14.51 / 14.68 |
| 23 | 13,467–13,689 | 13,500 | 6.48 million | 49,155 | 73 | 7,676 | 14.72 / 14.72 |

\*The job's wall time less the logged restore and save, over the years simulated. It still includes setup, artifact transfers, worker overhead and the gate's observers, so it overstates the simulation: for stage 23, timing from the start of the continuation step gives 69.4 rather than 72.8. People and bands are from the stage's last 500-year progress line, not the checkpoint year. Peak memory is the process's peak so far. Runners differ: the same year took 40 s on one runner and 59 s on another (pilot 7 profile, `docs/G4A_GATE_PLAN.md`).

**Two things grow.**
1. **The living world.** After the population plateaued near 6.5 million and 49,000 bands (stage 11), the residual rate of the stages varied between 62.6 and 91.2 s a year, without a steady trend. The rise from 60 (stage 11) to 73 (stage 23) is a comparison of two stages on different runners. **These logs do not show how much of the cost comes from the history's length.** Measuring that is part of the benchmark (section 2).
2. **The accumulated history.** By year 13,500 the world held:
   - 42 million events;
   - 18 million disease rows;
   - a polity log of millions of rows;
   - the language, places and trade logs.
   
   Effects of that growth, all in the late stages:
   - in stages 17–23 each checkpoint took about 12–18 minutes to restore and 12–22 to save, about 9–13% of each stage's job time;
   - the checkpoint grew from 907 MiB to 7,676 MiB;
   - late stages peaked at 14.7–15.4 GB, in the restore, the save or the final record, on runners with 16 GB.

### Where the time goes

The latest profile is of pilot 7 at year 9,657, with 5.76 million people and 48,197 bands, on code before the gate's last changes (`docs/G4A_GATE_PLAN.md`):

| System | Share of the time (inclusive) |
|---|---|
| Trade, all of it | 22% |
| of which trade partnerships | 10% |
| Technology: invention candidates | 16% |
| Conflict | 15% |
| Polities | 11% |
| Band fission and merging | 9% |

The shares are inclusive: trade partnerships are called inside the trade pass, so the 10% is part of the 22%. Most of the technology time was spent in its cut-off checks. The gate's explicit probes and censuses took 0.1 s a year; that excludes its land and seasonal-help observers. No single system dominates. In each, the cost is a loop over pairs or over bands that grows with the number of bands.

**No mature checkpoint survives:** the gate deletes each checkpoint once the next stage has saved its own. A profile on the final code at a mature year is therefore the first step of the work below.

### Memory

The restore of the year-13,467 checkpoint, by phase (stage 23 log; memory in use, then the peak so far):

| Phase | In use (GB) | Peak so far (GB) |
|---|---|---|
| Metadata parsed | 2.70 | 3.28 |
| Events and logs read | 6.56 | 6.56 |
| Disease and places built | 10.43 | 12.83 |
| Compact log built | 12.18 | 14.72 |
| World built | 13.34 | 14.72 |

These are separate observations, not one measurement:
- **at the end of the restore** (world built): 13.34 GB in use, of which 5.93 GB anonymous;
- **while running** (year 13,500 progress line): 7.97 GB anonymous and a 14.72 GB peak so far, set in the restore; that line does not report total memory in use;
- **building the final record** (stage 24): 15.35 GB peak, above that stage's 15.11 GB restore peak.

**The peaks come from handling the history, not from running the living world: in the restore, during the phases that rebuild it (events, disease rows, the compact log), or in the save, which sets a stage's peak in some stages (stage 5: restore 8.25 GB, save 9.85 GB; stage 11: 14.51 and 14.68 GB), and highest in the final record build.** The benchmark measures restore, running and save peaks separately (section 2).

### Individuals now

- **The current rule:** people in bands near the seats of chiefdoms and states are followed as individuals, and bands farther away fold into age–sex groups once there are more than 20,000 individuals (`INDIVIDUAL_THRESHOLD`, `bands.fold_distant`). Seats themselves never fold.
- **The effect:** at year 13,800 on planet 4 seed 9, 151,811 people were individuals and 6.24 million were in groups (at year 13,820: 153,379 and 6.21 million). The threshold triggers folding; it is not a hard cap.
- **The gap:** individuals are concentrated at centres of rule. Ordinary rural families everywhere else are counts. That is the gap decision 3 of the approved plan addresses.

## 2. The proposed scale target

**The reference state:** 10 million people in about 75,000 living bands, after 14,000 simulated years, on one core of a standard GitHub runner (4 cores, 16 GB) under the pinned arithmetic.
- **Why that size:** it is about one and a half times planet 4's plateau, so it leaves room for the denser worlds of M6 (cities) and M7 (states).

**The target at that state:**

| Measure | Target | Now (planet 4, 6.5 million people) |
|---|---|---|
| Seconds per simulated year | **≤ 15** | about 60–75 (residual job rate) |
| Peak memory (process peak) over restore, 20 years' running and save | **≤ 8 GB** | 14.7–15.1 GB |
| Restoring plus saving a checkpoint | **≤ 5 minutes** | 25–40 minutes |
| Growth of time per year with the history's length, at a comparable living world | **none to speak of** (≤ 10% over 5,000 years) | not measured (see section 1) |

**How big a step this is.** At today's plateau, 15 s a year is a 4–5× cut. If time grows in proportion to the number of bands, 15 s at 75,000 bands means about 9.8 s at today's 49,000: about 7× faster than stage 23's 73. The old profile cannot tell whether NumPy alone reaches that. The benchmark profile (section 3, step 1) is the first evidence either way, and the note says so to Ben now rather than later.

**What it would mean:**
- **Gate histories:** today the first 8,100 years of planet 4 take about 4.5 hours. If they stay as they are and the remaining 5,700 years run at no more than 15 s each, the history would take about 28.4 hours plus checkpoints, instead of about 111–114: about 7 stages instead of 24. That rests on the target holding across the whole plateau, which a single benchmark window does not show; the scaling checks below test it.
- **Sensitivity runs:** the next item in the plan becomes affordable.
- **The memory target** keeps a full restore well clear of the runners' 16 GB.

**How the target is measured:** a fixed benchmark.
- **The checkpoints:** planet 4 seed 9 run once on the current code, keeping three checkpoints that stay fixed: about year 9,000 (about 37,000 bands, early history), about year 11,000 (about 49,000 bands) and about year 13,500 (about 49,000 bands, two and a half thousand years more history). They are kept as release assets with their digests.
- **The window:** 20 years from each checkpoint, with Python, NumPy and the BLAS thread count pinned (one thread), gate observers on as in a gate run, and separate timers for restore, simulation and save.
- **Runners:** three runners for each window. Speed is the median of the three; memory is the highest process peak of the three; restore and save are timed from a cold start (a fresh process, with the operating system's file cache dropped first, reading the checkpoint from local disk), median of three. Disk is reported but has no target.
- **What each claim rests on:**
  - speed and memory at today's scale: the year-11,000 and year-13,500 windows directly;
  - growth with history: the year-11,000 and year-13,500 fixtures, which have similar numbers of bands (not identical workloads) and differ by about 2,500 years of history. The target is stated over 5,000 years. For the fixtures' actual separation of Δ years, the comparison passes if growth is at most 1.10^(Δ/5,000) − 1 (4.9% at exactly 2,500 years). That is a **projection** that assumes growth continues at the same proportional rate, and it is reported as such: a slowdown that accelerates with older history could pass it. Direct verification needs a comparable pair about 5,000 years apart, which today's worlds do not offer;
  - the 10-million reference: not measurable in today's worlds. The 9,000-to-11,000 change gives a rough slope of time against bands, though both the living world and the history change between them; the estimate is labelled as a scenario, and the claim is tested directly when a later milestone produces a world of that size.

**The target figures** (15 s, 8 GB, 5 minutes) are tunable starting values, like those in `params.py`, proposed for Ben's approval.

## 3. How to reach it

These steps follow the approved decision: NumPy first. A compiled extension is raised again only if a profile shows it is needed. Every change must give exactly the same history, checked by the save digest (`persist.digest`) and `tests/test_m0.py::Replay`. Each is reviewed by Codex before it goes into a run.

1. **Profile the final code at a mature state.** Replay planet 4 seed 9 on the current code, keep its checkpoints near years 9,000, 11,000 and 13,500 as the benchmark fixtures (`.github/workflows/bench.yml`), and time and profile 20 years from each on three runners.
2. **Keep the history out of memory.**
   - **Scope revised (Ben, 14 December 2026; `docs/HISTORY_STORE_CONTRACT.md`):** this step moves the four main history streams: events, the compact log, the disease log and the polity log. Ended polities, languages and places, the sampled war and trade logs, and the writing and yearly logs are deferred to a later step with their own design; the benchmark reports their size meanwhile.
   - **The change:** events, disease rows and the polity, language, places and trade logs are written to files on disk as they are made, instead of being held in memory and rewritten at every save.
   - **Reading:** the reports, `explain.py` and the passes that read past events (the places pass) read the files on demand.
   - **What it cuts:** the memory peak and most of the save and restore time.
   - **What it must keep (a contract, written and reviewed before the code):**
     - **Records changed after they are written.** Some are: conflict removes an event it has just added (`conflict.py`, a raid driven off with no one killed) and a hazard writes its end year into its earlier event (`hazards.py`). Either such records stay in a short in-memory tail saved with the checkpoint until they can no longer change, or the change is written as a separate record. The design names every such case.
     - **Event numbers are positions** that causes point to (`explain.py`); they must not move.
     - **Each checkpoint names its history exactly:** each file's length and a running hash of its contents, so a checkpoint paired with the wrong or a damaged history fails loudly at restore.
     - **Order of writing:** files are flushed before the checkpoint that names them is written; a crash between the two leaves the previous checkpoint valid, and the extra tail is cut back to its length on restore.
     - **Branching and moving between runners:** a history file shared by several retained checkpoints is never cut back, since that would destroy the later ones (Codex, recheck of 054, finding 2). Restoring an earlier checkpoint to continue from it starts a new branch: a copy of the prefix, or a new file that refers to the shared prefix and appends only its own records. Both the old line and the new branch must stay restorable. A stage on another runner carries the files with the checkpoint.
     - **The digest** today hashes the event count, the last event and a recent window, so a change to an older event can pass it. It gains the running hashes of the whole history. **Revised (Ben, 14 December 2026; `docs/HISTORY_STORE_CONTRACT.md`, G7):** `persist.digest` stays exactly as it is, so older digests and the benchmark baseline stay comparable, and a separate whole-history digest is added. Replay tests require both.
   - **Tests:** an uninterrupted run against a run stopped and restored at several points, comparing the complete ordered history, explanations of old and recent events, and the gate record; a crash between file and checkpoint; restoring an earlier checkpoint, continuing on a new branch, and then restoring the later checkpoint of the original line, both giving their own complete histories.
   - **Older saves:** gate checkpoints are deleted as runs go, so the proposal is to retire saves of the old layout, with a clear error on loading one, unless Ben wants a converter (which would be validated against a populated save's logs and event numbers).
   - **The benchmark fixtures are the exception** (Codex review 056, question 5): retiring the old layout would leave them unreadable by the new code. Before old-layout support leaves the normal loader, each fixture is converted offline and the conversion validated:
     - the original bundles, the baseline timing code and its expected outputs are kept;
     - source and output manifests are recorded;
     - the converted fixture has the same tick, planet, parameters, random-stream states, complete ordered history, event numbers and sampled explanations;
     - old and converted fixtures run the same window to the same end state, probe and history;
     - the converted world saves and reopens on the new path.

     Conversion is outside the timing windows. Rebuilding the fixtures by a long replay is a fallback, acceptable only if it proves the same state at the same ticks.
3. **Vectorise the per-pair and per-band loops,** in the order the new profile gives. Not all of them can be vectorised end to end:
   - **Fission and merging** change recipient groups, cell occupancy and sizes within the pass, with ordered random draws and event numbers; review 050 found a real failure from a stale snapshot there. Only their read-only calculations can be batched.
   - **Conflict** is another pass whose changes affect later steps of the same pass.
   - Every rewrite has to keep such orderings exactly.
4. **Measure after each step** against the benchmark, and record failures and dead ends in the build notes.
5. **Raise the compiled-core question again** only if steps 2–4 leave the target out of reach, with the profile that shows why. This is Ben's decision, as now.

## 4. The followed sample of ordinary families

### What the literature says

Claude's own check, with each source verified against its text or the publisher's abstract. ChatGPT's independent check has been posted to the Notion database "Origins — Research questions", and is compared below when it comes in.

- **How much randomness individual events add, by population size.** Bryant, Kukutai & Zhang (2024) simulated historical high-fertility, high-mortality populations and measured age-structure indicators. Their rules of thumb:
  - at about 100 people, analyses "must account for individual-level randomness";
  - at about 1,000 they "may need to make some allowance";
  - at about 10,000 they "can safely ignore individual-level variation".
- **Kinship microsimulation (SOCSIM) uses populations of thousands to tens of thousands.**
  - Murphy (2004) traced descent over centuries from initial populations of 4,000 and 10,000. The results were "relatively insensitive to the chosen population size". About three-quarters of those born in 1300–15 had no descendant born in 1800–15.
  - Calderón-Bernal, Alburez-Gutierrez, Kolk & Zagheni (2025, *Population Studies* 2026) used one large run of 50,000, later 150,000, because "smaller simulations show greater variability".
  - In that work, microsimulated mean kin counts closely matched Swedish registers.
- **Marriage in small closed pools fails.** Hammel, McDaniel & Wachter (1979) found that the fertility lost to marriage rules "varies directly with scope of tabu and inversely with population size": it is negligible for populations of hundreds and "can be very great" for populations of dozens. So a followed sample must not be a closed marriage pool.
- **Mixing individuals with aggregates distorts density-dependent dynamics.** Parry & Evans (2008) found that when a "super-individual" stood for more than about 10 individuals, the aggregate hid deviations from the individual model. Their conclusion was that the approach is inappropriate for density-dependent spatial models "unless individual variability is better taken into account". So the followed families must be the group's own people, counted once, not a parallel population with its own dynamics.
- **Expected kin can be computed without simulation.** Caswell (2019) gives a matrix model of expected kin numbers and ages from mortality and fertility rates. It gives a check: the sample's kin counts should match the matrix model's for the same rates.

### What the literature does and does not settle

Bryant et al.'s thresholds are about how much chance in individual births and deaths moves a population's age-structure figures. They do not say how large a selected sample of related families must be to represent a polity's families, its lineages or its marriage market. A sample of whole families, drawn with unequal chances and losing members over time, is a cluster sample, not a simple random one. **So the literature gives orders of magnitude, not a validated sample size;** the size is a budget Ben chooses, and the sample's precision is then measured, not assumed (Codex, review 054, finding 6).

### The size: the budget and the per-polity floor cannot both hold

The first draft proposed about 10,000 followed people with at least about 100 in each chiefdom or state. On planet 4 seed 9 at year 13,500 there are 1,252 simple and 49 complex chiefdoms, and no states, so the floor alone would need at least 130,100 people (Codex, review 054, finding 1, reproduced from the published record). Their recorded populations run from 65 to many thousands, median 381: one has fewer than 100 people and five fewer than 150, so a floor cannot always be met. One of the three has to give way:

| Option | What is followed | Size at planet 4's plateau | What it is good for | What it cannot do |
|---|---|---|---|---|
| **A. World budget, every polity** | about 10,000, spread over every polity by the square root of its population | 10,000 | world-level lineage and kin figures | per-polity figures: a median chiefdom gets about 5 people, one family |
| **B. Floor in every polity** | about 100 in every chiefdom or state, plus bands outside polities | 130,000 or more, growing with the number of polities | per-polity figures everywhere | stay within a fixed budget; about as many people again as the individuals at seats today, cost unmeasured |
| **C. Two-stage sample (recommended)** | about 50 polities drawn with known chances (larger polities more likely), about 150 people (30 families) in each, and about 2,500 in bands outside polities, drawn by region | about 10,000 | lineages and family lives followed in depth in a fixed set of places, with weights that let figures be scaled to the world | figures for polities not drawn; a polity that ends passes its families to whatever replaces them, and a new polity is drawn only by the stated chance |

Option C is the standard survey design for this problem (clusters drawn with known chances, then units within them). It keeps a fixed budget and aims to give each followed polity enough families for figures of its own; whether it does is measured once it runs, not assumed.

**Ben chose option C (12 December 2026).** Its build-step design must settle these rules before any code (Codex, recheck of 054, finding 1):
- **Quotas and shortfalls:** a drawn polity's quota is about 150 or all its eligible people (not already individuals at a seat), whichever is smaller; a shortfall is left unspent, not given to other polities, so the drawing chances stay as stated.
- **Turnover:** what happens when a followed polity ends, splits or is conquered: its families stay followed and keep their recorded route into the sample (inherited by the successor, not drawn at the successor's own chance); a vacancy among the roughly 50 is filled by a new draw at its stated chance.
- **Weights:** the chance of inclusion is recorded at selection, and the design states how it carries through births (a child takes its followed parent's), marriage into the sample, migration and succession, so that world figures can be weighted; where a route has no defined chance, figures from it are reported unweighted and labelled.
- **Precision:** the uncertainty of per-polity and world figures is estimated under the design (clusters, unequal chances, attrition), and reported with them.

### Independent check (ChatGPT, 14 December 2026)

ChatGPT's answer (`docs/research/FOLLOWED_SAMPLE_CHATGPT_2026-12-14.md`), given without Claude's findings, was checked source by source. 16 of its sources were verified against their text, two entries were not checked and are not used, and the corrections are in "Origins — Sources" and the build notes. Its sources and Claude's do not overlap, and they do not contradict each other.

**Agreement:**
- No published work gives a validated size for a followed sample of this kind; any size is a budget, with precision measured.
- The followed families must not form a closed marriage pool (Zinn 2012; Zagheni 2015; Hammel et al. 1979).
- About 30 households per cluster is standard survey practice: MICS recommends 15–30, DHS takes about 25–30 (Hancioglu & Arnold 2013; DHS guide).
- People are followed through moves, splits and collapses (Thomas et al. 2012).
- Sampling must not change anyone's fate.

**New points, for option C's build-step design (not yet decided):**
1. **Spread versus depth.** At a fixed budget, more polities with fewer families each give more precise world figures, through the design effect 1 + ρ(b − 1) (United Nations 2005). Fewer and deeper clusters serve the study of local networks. The design should state which figures the sample is for, and may move from about 50 polities to more.
2. **Per-polity precision is weak.** Thirty families estimate a proportion within one polity to about ±18 points. Per-polity figures from them are descriptive.
3. **The missing half.** Spouses married in from the group bring no recorded kin, so kin counts through them undercount grandparents, aunts, uncles and cousins by about half (Daw et al. 2016). The design must either give married-in spouses' close kin compact records, or correct the counts and say so.
4. **Keep everything.** Extinct lineages, early deaths, the childless and collateral kin all stay in the record. Genealogies that keep only surviving lines bias fertility and life expectancy heavily (Calderón-Bernal et al. 2025: about −42% and +33% with direct ancestors only; Zhao 2001).
5. **Descendants multiply.** Following every descendant of every followed family grows without bound over millennia. The design needs a rule for which descendants stay followed, with the chance of inclusion recorded.
6. **Founders and later cohorts apart.** New draws, when a followed polity ends or new polities arise, form separately labelled cohorts; extinct founding families are not silently replaced.
7. **Validation against fully individual worlds.** Small worlds run with every person individual are the reference for checking the sample's figures, alongside the Caswell matrix model.

### How followed people live inside their groups

A followed person is one of the group's own people, so they cannot have a separate set of births, deaths and moves (Codex, review 054, finding 3). The rule: **the group's step happens exactly as now; the followed people are then assigned their share of what happened.**
- **Deaths:** the group draws its deaths by age and sex as now. If a cell of the group records *d* deaths among *n* people, each followed person in that cell dies with probability *d*/*n*, chosen on the sample's own stream so that exactly as many followed people die as the cell's deaths allow. A followed person never dies when the cell records none, and never survives when the cell is emptied.
- **Births:** the group draws its births as now; followed mothers are assigned births in the same way, and a child born to a followed mother is followed.
- **Marriage:** a spouse from outside the sample is a person already counted in a group, given an identity when they marry in; no one is added to or taken from the counts.
- **Moves, splits and merges:** followed people move with the share of the group that moves, chosen in the same way.
- **Entering and leaving the individual bands at seats:** a followed person keeps their identity across the change.

So the group's counts, the existing random streams and the world's totals are exactly what they would be without the sample, which gives a direct test: a run with the sample and one without must have the same digest apart from the sample's own state. The sample's state (membership, kin links, its stream) is saved with the world. The new stream is appended at the end of `state.STREAMS`.

### Checks
- runs with and without the sample give the same world, apart from the sample;
- the sample's weighted age structure matches its groups' within the sampling error of the design;
- its kin counts are compared with a Caswell-style matrix model for the same rates, as a reference, not as a test of the sample's size;
- conservation and replay hold exactly.

### Cost
The cost of option C is small beside the living world's; option B's is not known and would be measured in step 1 of section 3 before it is chosen.

**Not in this proposal:** people drawn on demand from group statistics. As approved, that comes later, after lineages, and only if exact replay can be kept.

## 5. What this note does not decide

- **The order of milestones:** fixed by the approved plan. The sensitivity runs follow this note, then M4b.
- **Any change to how the world behaves:** none. The speed work must reproduce every history exactly. The followed sample is a new build step, with its own literature check (begun above), its own review and Ben's approval of its design before building.

## 6. Decisions for Ben

**Ben's decisions (12 December 2026):** 1 approved; 2 approved; 3, option C.


1. **The scale target:** at 10 million people and 14,000 years:
   - 15 s per simulated year or less;
   - 8 GB peak or less;
   - 5 minutes or less to restore and save;
   - time per year that doesn't grow with history length.

   Measured directly at today's scale on three fixed checkpoints; the 10-million figure is estimated from them and labelled as an estimate until a world that size exists. It asks for about 7× today's speed, which NumPy may not reach; the first profile will show. Approve, or name other numbers.
2. **The order of the speed work:**
   - first, the benchmark checkpoints and profile;
   - then the history kept on disk, with its checkpoint contract written and reviewed before the code; saves of the old layout retired with a clear error (or a validated converter, if Ben prefers);
   - then vectorising the loops, in the order the new profile gives.

   Approve, or reorder.
3. **The followed sample's size:** which gives way, the budget or the floor in every polity (section 4):
   - **A.** about 10,000 over every polity, with no per-polity figures;
   - **B.** about 100 in every chiefdom or state, 130,000 or more people;
   - **C.** two-stage: about 50 polities drawn with known chances, about 150 people in each, plus about 2,500 outside polities; about 10,000 in all (recommended).

   The design of whichever is chosen, with the rule above for living inside groups, is then drafted as a build step for review.

## Sources

- Bryant, J., Kukutai, T., & Zhang, J. L. (2024). How big does a population need to be before demographers can ignore individual-level randomness in demographic events? arXiv:2406.15514.
- Calderón-Bernal, L. P., Alburez-Gutierrez, D., Kolk, M., & Zagheni, E. (2025). Assessing the agreement between microsimulated and register-based kin counts in Sweden. MPIDR Working Paper WP-2025-020; *Population Studies* (2026).
- Caswell, H. (2019). The formal demography of kinship: A matrix formulation. *Demographic Research*, 41(24), 679–712. doi:10.4054/DemRes.2019.41.24.
- Hammel, E. A., McDaniel, C. K., & Wachter, K. W. (1979). Demographic consequences of incest tabus: A microsimulation analysis. *Science*, 205(4410), 972–977. doi:10.1126/science.205.4410.972.
- Murphy, M. (2004). Tracing very long-term kinship networks using SOCSIM. *Demographic Research*, 10(7), 171–196.
- Parry, H. R., & Evans, A. J. (2008). A comparative analysis of parallel processing and super-individual methods for improving the computational performance of a large individual-based model. *Ecological Modelling*, 214(2–4), 141–152.
