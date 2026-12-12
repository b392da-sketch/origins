# Review 054 — Scale design note

**Codex, 12 December 2026.** Reviewed `docs/SCALE_DESIGN_NOTE.md` at `1212ae0` against G4a run 47519964342, the published records and manifest, the pilot profiles, the implementation and Ben's approved plan. The measurements establish a useful baseline. The proposed benchmark cannot yet establish the 10-million target, the history-storage proposal needs a checkpoint contract, and the proposed sampling floor already conflicts with the world sample size.

## Findings

### 1. The world sample and the per-polity minimum cannot both hold

- **Where** — Scale note lines 140–146 and 184, and decision 3 of `docs/WEAKNESSES_PROPOSAL.md`.
- **What is wrong** — A 10,000-person world sample can give 100 people to at most 100 polities, before allocating any people outside polities. The draft does not say which quota takes precedence, what happens when a polity has fewer eligible people than its quota, or how new spouses and births count against the ceiling.
- **Why it matters** — The proposed sample can exceed its budget by more than an order of magnitude on the benchmark world itself. The sample's cost, and coverage of ordinary families in each polity, depend on the choice.
- **How sure** — Certain.
- **How to see it** — In the released planet 4 seed 9 record, filter `polity_log` to year 13,500 and count rows whose tier field is at least 1. There are 1,252 tier-1 and 49 tier-2 rows. Even a minimum of 100 for just those 1,301 polities implies 130,100 people. [Published run](https://github.com/b392da-sketch/origins/releases/tag/gate-g4a-47519964342-1)

### 2. Append-only history and length-only checkpoints are underspecified for replay

- **Where** — Scale note lines 108–115. See `origins/persist.py` (`save`, `load`, `digest`), `origins/explain.py` (`describe`, `resolvable`) and the event writers in `origins/sim/hazards.py`, `conflict.py` and `disease.py`.
- **What is wrong** — Some events are amended after insertion. Conflict can pop a just-inserted event, and a hazard can amend an earlier event when it ends. A bare length also identifies neither the generation nor the contents of the history that goes with a checkpoint. The note gives no commit and recovery contract for the files as a set.
- **Why it matters** — Resume, backup rotation, branching from an earlier checkpoint, and continuation on another runner need the right version of every prefix. Event IDs are positions used by causes, and some simulation passes read historical events, including the places pass. Reports also rely on complete logs and their order. Matching the current digest alone does not establish equality of all history: it hashes the event count, last event and a recent window, so a change to an older event can escape that test even while changing a report or explanation.
- **How sure** — Certain about the existing behavior and the missing contract.
- **How to see it** — Trace `w.events.pop()` in `conflict.py`, the `ended` update in `hazards.py`, and event lookup by integer ID in `explain.py`. Consider two prefixes with identical lengths but different old cause payloads, or a crash after appending a log but before replacing the checkpoint. Specify which records can become immutable, how stable IDs and updates are represented, how durable prefixes are identified and carried across machines, and how mismatches fail. Verify uninterrupted versus staged replay with complete ordered history comparisons, old and recent explanations, record/report parity, and interruption, restore and branch tests. For older saves, spell out supported schemas and validate a populated conversion against their original logs and IDs, or document the retirement policy.

### 3. Group-rate draws do not define a conserving and replayable followed sample

- **Where** — Scale note lines 147–159. See `origins/state.py::population` and `origins/sim/groups.py::deaths`, `births` and `transfer`.
- **What is wrong** — The note keeps tracked people inside group totals and also draws their births, deaths and moves from group rates. It does not say how tracked outcomes are reconciled with the events already applied to each cohort. “Taken from the group's counts” is also ambiguous between assigning an identity and decrementing the cohort.
- **Why it matters** — A named tracked person could die when their cohort records zero deaths, or survive when the cohort is emptied. Applying a second set of population changes would change ledgers and replay. A separate appended random stream preserves existing stream positions, but cannot by itself make independently drawn outcomes consistent.
- **How sure** — Certain that the proposal leaves the coupling unspecified.
- **How to see it** — Start with one tracked person in a one-person age–sex cell. Compare the cases where the aggregate update records zero deaths and one death. The tracked outcome must agree with the aggregate draw in both cases. The same accounting needs to work for pregnancies and births, spouses and migration, group splits and mergers, and entry, exit or transition to an explicitly individual band. The saved state must include membership, kin links and the new stream state. World totals and the original random streams supply direct paired checks. The proposal to append the new stream and keep the sample open to spouses follows the project rules.

### 4. The benchmark cannot establish the target at 10 million or validate the gate-time projection

- **Where** — Scale note lines 82–104 and 108–118.
- **What is wrong** — One 20-year window on the 6.5-million, roughly 49,000-band plateau measures one workload. It does not identify the scaling of time per band, the peak at 75,000 bands, or growth over another 5,000 years. The 25–30 hour and 6–7 stage projections do not follow from the stated limit at a single state.
- **Why it matters** — An extrapolation can appear to pass on the same run used to fit it. Local pair counts, polity topology, individual rows allocated, and the age and volume of history can change independently of total population. At 15 s/year throughout 14,000 years, simulation alone is 58.3 hours. Reaching 25–30 hours requires a whole-history average of about 6.4–7.7 s/year before stage overhead.
- **How sure** — Certain about what the benchmark and arithmetic establish. Attainability is open.
- **How to see it** — Even a linear per-band extrapolation would require about 9.8 s/year at 49,000 bands to predict 15 at 75,000. Against stage 23's residual rate of about 73, that is roughly a 7.4× reduction. The old profile cannot establish whether NumPy can deliver it. A fixed benchmark needs the exact checkpoint and window, pinned versions and threading, gate observers on or off, separate elapsed timers for simulation and I/O, and a rule for the three runner results. The memory and save targets also need the metric and aggregation across runners, cold versus warm restores, and a defined disk/transfer budget. A later matched workload at the target size, and separate age-separated windows with comparable live workloads, would test the two currently extrapolated claims.
- **Least likely to vectorise end to end** — Fission and merging. A transfer updates the recipient group and cell occupancy before later bands choose destinations. Merges then update sizes and targets within the pass, with ordered RNG draws and event IDs. Review 050 reproduced a real stale-snapshot failure in this loop. Batching readonly calculations can still help. Conflict is another ordered mutation path. Reprofile the current build before choosing the order of rewrites. [Review 050](050-g4a-run1-ghost-group-codex.md)

### 5. The timing and memory columns mix different observations

- **Where** — Scale note lines 15–45, 60 and 66–77.
- **What is wrong** — The stage population and band columns are the last 500-year progress line, so their header implies precision at a different year. The memory column also uses peak-so-far at that progress line, while the target includes save and restore. The phase paragraph switches from current RSS to max RSS, then to anonymous RSS, without saying so. The trend in residual seconds per year is irregular, and the data do not isolate history length as its cause.
- **Why it matters** — These labels understate some save peaks and make the baseline ambiguous. They also make estimates of the gain from moving history to disk and the change in speed over time look more certain than the logs support.
- **How sure** — Certain.
- **How to see it** — Recompute and compare the values below. The progress-line years are 8,000, 9,000, 9,500, 11,000 and 13,500. At year 8,000 the log has 1,884,057 people and 14,208 bands. The released decennial series at year 8,100, just before the year-8,101 checkpoint, gives about 2.52 million and 18,897 bands. At year 13,500 the progress line has 7.97 GB **anonymous** RSS. The same stage reports 13.34 GB **current** RSS when the restored world is built. At metadata parsing the two RSS measures in the note's source are 2.70 GB **current** and 3.28 GB **peak**. Disease and places are 10.43 current / 12.83 peak, and the compact log is 12.18 current / 14.72 peak. The final stage restores at 15.11 GB peak and reports 15.35 GB after building the record. [Stage 1](https://github.com/b392da-sketch/origins/actions/runs/47519964342/job/145673911354) · [Stage 23](https://github.com/b392da-sketch/origins/actions/runs/47519964342/job/149700236119) · [Stage 24](https://github.com/b392da-sketch/origins/actions/runs/47519964342/job/149827168822)

| Stage | Start–checkpoint year | Residual job seconds/year | Saved MiB | Progress peak RSS / peak RSS at save, GB |
|---|---:|---:|---:|---:|
| 1 | 0–8,101 | 2.01 | 907 | 2.66 / 3.76 |
| 3 | 8,662–9,049 | 41.77 | 1,767 | 7.00 / 7.18 |
| 5 | 9,355–9,674 | 51.12 | 2,478 | 9.40 / 9.85 |
| 11 | 10,862–11,157 | 59.57 | 4,397 | 14.51 / 14.68 |
| 23 | 13,467–13,689 | 72.77 | 7,676 | 14.72 / 14.72 |

The stated arithmetic reproduces the table after rounding. It is a residual job rate, which still includes setup, artifact transfers, and work outside the two logged timers. Stage 23 took 17,955 job seconds, 17,206 in the continuation step and 821 + 978 in the logged restore and save. Starting the same calculation from the continuation step gives 69.4 s/year, still including worker overhead and observers. For stages 17–23, restore took about 12–18 minutes and save about 12–22 minutes, broadly as stated. Their sum was about 9–13% of job time. The corresponding residual rates ranged from 62.6 to 91.2, so the end-to-end increase from stage 11 to 23 is a two-point comparison, with runner and workload changes. The record's 110.8 hours is accumulated worker time, including restore/save in continuation stages. The 24 job durations sum to 114.4 hours, excluding gaps between jobs. [G4a job list](https://github.com/b392da-sketch/origins/actions/runs/47519964342)

The profile percentages are inclusive. The fast run has 28.223 s in `trade.yearly` and 12.646 s in `trade.partnerships_yearly` out of 125.215 profiled seconds. The latter is called inside the former, so the 22% and 10% cannot be added. Most of the fast profile's technology-yearly time was spent under its cut-off checks. The 0.1 s/year measures explicit probe and census calls, excluding the gate's land and seasonal-help observers, as the gate plan already says. [Fast profile](https://github.com/b392da-sketch/origins/actions/runs/46433978072/job/141900922638) · [Slow profile](https://github.com/b392da-sketch/origins/actions/runs/46436897009/job/141911196898)

### 6. The cited population sizes do not justify the proposed family sample

- **Where** — Scale note lines 126–146 and 156–158.
- **What is wrong** — Even as quoted, Bryant et al.'s numerical thresholds are for demographic randomness in age-structure indicators in simulated populations. The note uses them as precision thresholds for selected, related families inside larger populations.
- **Why it matters** — A square-root allocation with family clustering, attrition and differences in inclusion probabilities cannot be read as a simple random sample of the world or each polity. A check that age structure “matches at every census” needs a sampling-error rule and any weighting used. Neither a point estimate nor agreement on expected kin counts establishes that lineage tails, regional comparisons or the actual marriage market are adequately represented.
- **How sure** — Certain about the inference from the scope stated in the note. See the evidence limits below for the published papers.
- **How to see it** — The author's SOCSIM replication starts a simulated population at 50,000 and compares Swedish register and simulated kin counts by cohort. That is a different estimand and sampling design. A Caswell expected-kin check can be a reference under matching rates and model assumptions, and the open spouse pool addresses the closed-pool issue described in the note. Those are separate checks from validating the proposed sample size. [SOCSIM replication](https://github.com/liliana-calderon/SOCSIM_Registers)

## Checked and sound

- Planet 1 seed 1's 9,000–9,500 interval is 3,219 s / 500 = 6.44 s/year, ending at 1,058,430 people and 9,244 bands. Planet 5 seed 1's 11,500–12,000 interval is 7,812 s / 500 = 15.62 s/year, ending at 1,385,238 people and 14,093 bands. Subtracting two progress timestamps within the same job cancels its startup and restore time. [Planet 1](https://github.com/b392da-sketch/origins/actions/runs/47519964342/job/145914499320) · [Planet 5](https://github.com/b392da-sketch/origins/actions/runs/47519964342/job/146317970934)
- Stage 23 logs 42,273,837 events and 18,161,187 disease rows at year 13,500 and 11,092,426 polity rows at save. The profile's starting state is 5,757,654 people and 48,197 bands at year 9,657. It gives 40.2 and 59.4 seconds for an unprofiled year on the two runners. The profile shares of conflict (15%), polities (about 11%) and fission/merging (about 9%) reproduce on the fast profile.
- The released decennial sample gives 151,811 individuals and 6,237,850 people in groups at year 13,800. The 153,379 and 6,206,558 counts are the year-13,820 sample. The note has the right scale. `fold_distant` folds eligible individual bands farthest from the focus first after passing the threshold and excludes qualifying seats, including those retaining seat memory. The rule is a folding trigger, rather than a hard count cap.

## Evidence limits and decisions for Ben

The Cloud Runtime allowlist blocked the publisher and preprint sites, and its configuration rejected the requested access. I verified the available author replication for Calderón-Bernal et al., including the initial 50,000 and the Swedish cohort/kin comparison. The later 150,000, the variability quotation and the degree of agreement were not independently verified. I could not independently verify the Bryant, Murphy, Hammel, Parry–Evans or Caswell texts. Their uses here were evaluated against the claims as quoted in the draft. The independent Notion research question was open and had no findings attached when checked. [Research question](https://app.notion.com/p/434d0e0c758e81c5bac4c81960e10f5b)

Ben owns the scale target, the ordering of the work, and the sample budget. The sample requires an explicit choice about which of the world budget, minimum per polity and polity coverage is binding. The evidence here does not establish 10,000 or 100 as validated sample sizes. The approved Python-and-NumPy sequence remains the current design.
