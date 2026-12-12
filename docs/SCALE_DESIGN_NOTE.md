# Scale design note

**Claude, 12 December 2026. Draft for Ben's approval.** This is the first item of the plan Ben approved on 27 November 2026 (`docs/WEAKNESSES_PROPOSAL.md`, decisions 1–3). As that plan asks, it proposes:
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

**Planet 4 seed 9, the history that took longest to compute (110.8 hours for 13,829 years, 24 stages):**

| Stage | Years simulated | People at the end | Bands | Seconds per simulated year* | Checkpoint (MiB) | Peak memory (GB) |
|---|---|---|---|---|---|---|
| 1 | 0–8,101 | 1.9 million | 14,208 | 2.0 | 907 | 2.7 |
| 3 | 8,662–9,049 | 5.0 million | 36,905 | 42 | 1,767 | 7.0 |
| 5 | 9,355–9,674 | 6.2 million | 42,906 | 51 | 2,478 | 9.4 |
| 11 | 10,862–11,157 | 6.5 million | 49,654 | 60 | 4,397 | 14.5 |
| 23 | 13,467–13,689 | 6.5 million | 49,155 | 73 | 7,676 | 14.7 |

\*The job's wall time less restoring and saving, over the years simulated. This includes the job's setup and uploads, so it slightly overstates the simulation. Runners differ: the same year took 40 s on one runner and 59 s on another (pilot 7 profile, `docs/G4A_GATE_PLAN.md`).

**Two things grow.**
1. **The living world.** Once the population plateaued near 6.5 million and 49,000 bands, after stage 11, time per year still rose from about 60 to about 75 s.
2. **The accumulated history.** By year 13,500 the world held:
   - 42 million events;
   - 18 million disease rows;
   - a polity log of millions of rows;
   - the language, places and trade logs.
   
   Effects of that growth, all in the late stages:
   - each checkpoint took 12–18 minutes to restore and 12–22 to save, a tenth to an eighth of each 4.5-hour stage;
   - the checkpoint grew from 907 MiB to 7,676 MiB;
   - the restore peaked at 14.7–15.0 GB, on runners with 16 GB.

### Where the time goes

The latest profile is of pilot 7 at year 9,657, with 5.76 million people and 48,197 bands, on code before the gate's last changes (`docs/G4A_GATE_PLAN.md`):

| System | Share of the time |
|---|---|
| Trade: exchange, gifts, traders | 22% |
| Technology: invention candidates | 16% |
| Conflict | 15% |
| Polities | 11% |
| Trade partnerships | 10% |
| Band fission and merging | 9% |

The gate's own yearly observations took 0.1 s a year. No single system dominates. In each, the cost is a loop over pairs or over bands that grows with the number of bands.

**No mature checkpoint survives:** the gate deletes each checkpoint once the next stage has saved its own. A profile on the final code at a mature year is therefore the first step of the work below.

### Memory

The restore of the year-13,467 checkpoint, by phase (stage 23 log):
- parsing the metadata reaches 2.7 GB;
- reading events and logs, 6.6 GB;
- building disease and places, 12.8 GB;
- building the compact log, the peak of 14.7 GB.

Running afterwards uses about 8 GB. **The peak is set by holding and rebuilding the history, not by the living world.**

### Individuals now

- **The current rule:** people in bands near the seats of chiefdoms and states are followed as individuals, and bands farther away fold into age–sex groups once there are more than 20,000 individuals (`INDIVIDUAL_THRESHOLD`, `bands.fold_distant`). Seats themselves never fold.
- **The effect:** at year 13,800 on planet 4 seed 9, about 153,000 people were individuals and 6.2 million were in groups.
- **The gap:** individuals are concentrated at centres of rule. Ordinary rural families everywhere else are counts. That is the gap decision 3 of the approved plan addresses.

## 2. The proposed scale target

**The reference state:** 10 million people in about 75,000 living bands, after 14,000 simulated years, on one core of a standard GitHub runner (4 cores, 16 GB) under the pinned arithmetic.
- **Why that size:** it is about one and a half times planet 4's plateau, so it leaves room for the denser worlds of M6 (cities) and M7 (states).

**The target at that state:**

| Measure | Target | Now (planet 4, 6.5 million people) |
|---|---|---|
| Seconds per simulated year | **≤ 15** | about 60–75 |
| Peak memory, including saving and restoring | **≤ 8 GB** | 14.7 GB |
| Restoring plus saving a checkpoint | **≤ 5 minutes** | 25–40 minutes |
| Growth of time per year with the history's length, at a steady population | **none to speak of** (≤ 10% over 5,000 years) | about +20% from year 11,000 to 13,500 |

**What it would mean:**
- **Gate histories:** a 14,000-year planet-4 history would take about a quarter of today's time, roughly 25–30 hours instead of 111. That is 6–7 stages instead of 24.
- **Sensitivity runs:** the next item in the plan becomes affordable.
- **The memory target** keeps a full restore well clear of the runners' 16 GB.

**How the target is measured:** a fixed benchmark.
- **The world:** the planet 4 seed 9 history, run to its plateau once on the new code and saved as a benchmark checkpoint.
- **The speed:** timed over 20 years, on three runners, taking the median.
- **The 10-million reference:** it doesn't occur in today's worlds. It is checked by extrapolating time per band from that benchmark, and again when a later milestone produces such a world.

**The target figures** (15 s, 8 GB, 5 minutes) are tunable starting values, like those in `params.py`, proposed for Ben's approval.

## 3. How to reach it

These steps follow the approved decision: NumPy first. A compiled extension is raised again only if a profile shows it is needed. Every change must give exactly the same history, checked by the save digest (`persist.digest`) and `tests/test_m0.py::Replay`. Each is reviewed by Codex before it goes into a run.

1. **Profile the final code at a mature state.** Run planet 4 seed 9 to its plateau on the current code, keep that checkpoint as the benchmark, and profile 20 years on three runners.
2. **Keep the history out of memory.**
   - **The change:** events, disease rows and the polity, language, places and trade logs are written to append-only files on disk as they are made. A checkpoint then saves only the living world and the files' lengths.
   - **Reading:** the reports and `explain.py` read the files on demand.
   - **What it cuts:** the memory peak and most of the save and restore time.
   - **The risk:** it changes how saves are laid out, so older saves need a converter or are retired. Codex reviews that.
3. **Vectorise the per-pair and per-band loops,** in order of their share: trade exchange and gifts, invention candidates, conflict, polities, partnerships, fission and merging. The fission pass of review 050 is one example of where a per-band loop met state changed earlier in the same pass. Every rewrite has to keep such orderings exactly.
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

### The proposal

1. **Size:** about 10,000 followed individuals in a world at any time, roughly 2,000 families, beside the individuals already kept at seats.
   - **Allocation:** in proportion to the square root of each polity's population, with at least about 100 individuals (about 20 families) in each polity of chiefdom tier or above.
   - **Bands outside any polity:** a share by region, on the same rule.
   - **Why these sizes:**
     - 10,000 is the size at which Bryant et al. find individual randomness ignorable for the world's figures;
     - 100 a polity is their lower threshold, below which small-number noise must be allowed for in that polity's figures;
     - the square-root rule keeps small polities visible without letting large ones take most of the sample.
2. **Who they are:**
   - **Membership:** they are members of their band's group and are counted in its age–sex totals, not added to them, so nothing is double-counted.
   - **Their own lives:** births, deaths, marriages and moves are drawn from the group's own rates, on the sample's own random stream, appended to `state.STREAMS`.
   - **Membership through marriage:** a spouse from outside the sample joins it, taken from the group's counts, so the sample is never a closed marriage pool.
   - **Membership through birth:** children born into a followed family are followed.
3. **Entering and leaving:**
   - **Entering:** families are drawn when a polity forms or a region is first settled.
   - **Leaving:** a followed line that dies out, or leaves through migration into an area already at its quota, leaves the sample.
   - **Top-ups:** new families are drawn to restore the quota, each recorded with its cause, so lineages can be traced as long as they last.
4. **Checks:**
   - the sample's age structure matches its groups' at every census;
   - its kin counts match a Caswell-style matrix model for the same rates, within sampling error;
   - conservation and replay hold exactly.
5. **Cost:** today's worlds already carry about 150,000 individuals at seats, so 10,000 more is small beside the living-world cost above. It is measured in step 1 of section 3.

**Not in this proposal:** people drawn on demand from group statistics. As approved, that comes later, after lineages, and only if exact replay can be kept.

## 5. What this note does not decide

- **The order of milestones:** fixed by the approved plan. The sensitivity runs follow this note, then M4b.
- **Any change to how the world behaves:** none. The speed work must reproduce every history exactly. The followed sample is a new build step, with its own literature check (begun above), its own review and Ben's approval of its design before building.

## 6. Decisions for Ben

1. **The scale target:** at 10 million people and 14,000 years:
   - 15 s per simulated year or less;
   - 8 GB peak or less;
   - 5 minutes or less to restore and save;
   - time per year that doesn't grow with history length.
   
   Approve, or name other numbers.
2. **The order of the speed work:**
   - first, the benchmark profile;
   - then the history kept out of memory, which changes save layout and retires or converts older saves;
   - then vectorising the loops.
   
   Approve, or reorder.
3. **The followed sample:** about 10,000 individuals in a world, allocated by the square root of polity population, with at least about 100 per chiefdom or state. Approve the size, so its design can be drafted as a build step.

## Sources

- Bryant, J., Kukutai, T., & Zhang, J. L. (2024). How big does a population need to be before demographers can ignore individual-level randomness in demographic events? arXiv:2406.15514.
- Calderón-Bernal, L. P., Alburez-Gutierrez, D., Kolk, M., & Zagheni, E. (2025). Assessing the agreement between microsimulated and register-based kin counts in Sweden. MPIDR Working Paper WP-2025-020; *Population Studies* (2026).
- Caswell, H. (2019). The formal demography of kinship: A matrix formulation. *Demographic Research*, 41(24), 679–712. doi:10.4054/DemRes.2019.41.24.
- Hammel, E. A., McDaniel, C. K., & Wachter, K. W. (1979). Demographic consequences of incest tabus: A microsimulation analysis. *Science*, 205(4410), 972–977. doi:10.1126/science.205.4410.972.
- Murphy, M. (2004). Tracing very long-term kinship networks using SOCSIM. *Demographic Research*, 10(7), 171–196.
- Parry, H. R., & Evans, A. J. (2008). A comparative analysis of parallel processing and super-individual methods for improving the computational performance of a large individual-based model. *Ecological Modelling*, 214(2–4), 141–152.
