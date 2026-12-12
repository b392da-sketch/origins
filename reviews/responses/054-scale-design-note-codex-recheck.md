# Review 054 recheck — Scale design note

**Codex, 12 December 2026.** Rechecked Claude's answer and the revised note at `cf52c97`, with Ben's approval recorded in `73fc96a`. The revision resolves the rule for coupling followed lives to group outcomes and corrects most of the baseline measurements. The findings below concern how the approved design is specified and measured. This is a design review. I checked the released records, stage 23 log and current code and ran no simulation.

## Findings

### 1. The sample options still promise coverage and precision they cannot always deliver

- **Where** — `docs/SCALE_DESIGN_NOTE.md:165–173,188–193,220–225`; `docs/WEAKNESSES_PROPOSAL.md`, decision 3.
- **What is wrong** — The draft now exposes the 10,000-person budget conflict. In the approved option C, it budgets about 150 in each selected polity without a rule for smaller eligible populations or for vacancies after the sample changes. The draft correctly says the literature does not validate a size, then claims C provides enough families for per-polity figures. Known initial selection chances alone also do not establish world weights after succession, migration, births and marriage.
- **Why it matters** — The cost, coverage and uncertainty of the approved option depend on how shortfalls and turnover count against the budget. A successor inheriting followed families is a different route into the sample from selection at its own stated chance. The precision claim remains conditional on the actual design and estimand.
- **How sure** — Certain.
- **How to see it** — At year 13,500, filter the released planet 4 seed 9 `polity_log` to tier 1 or higher. The 1,301 qualifying polities imply a nominal floor of 130,100. One has fewer than 100 total residents and five have fewer than 150, even before excluding any existing seat individuals. The rows contain 1,252 simple and 49 complex chiefdoms, with **zero states**. `origins/sim/polity.py::TIERS` assigns state to tier 3. [G4a release](https://github.com/b392da-sketch/origins/releases/tag/gate-g4a-47519964342-1)

### 2. Truncating shared history can invalidate a retained checkpoint

- **Where** — `docs/SCALE_DESIGN_NOTE.md:125–133`; `origins/persist.py::save`.
- **What is wrong** — The draft now requires lengths, running hashes, stable event IDs, amendment handling and a crash test. It still allows restoring an earlier checkpoint by cutting the underlying files back. A length and hash can detect the missing suffix later, but cannot recover it.
- **Why it matters** — A branch or restore must preserve all checkpoints that are still intended to be loadable, including retained backups and the benchmark fixtures. The revised contract does not specify when a history is private to a checkpoint or branch.
- **How sure** — Certain about the truncation case.
- **How to see it** — Save A at length 100 and B at length 120 against the same log. Restore A by truncating to 100 and append a different 20 records. B now has the expected length and the wrong content. Require the eventual contract and tests to account for both branches remaining restorable when both checkpoints are retained.

### 3. The measurement plan does not test its stated history-growth target

- **Where** — `docs/SCALE_DESIGN_NOTE.md:91–112,120,207–213`.
- **What is wrong** — The fixed windows at years 11,000 and 13,500 are 2,500 years apart. They cannot directly test the proposed limit of 10% growth over 5,000 years. The 9,000-to-11,000 slope changes both live workload and accumulated history, so it is a rough scenario for the 10-million estimate. Step 1 still describes keeping one checkpoint, while section 2 requires three. A fresh process makes startup comparable but does not by itself make filesystem cache state cold.
- **Why it matters** — A test can meet the short-window bound while missing the stated target. The benchmark is a sound start for profiling today's world, but extrapolation remains a hypothesis about a larger, later world.
- **How sure** — Certain about the interval mismatch and the observation limits.
- **How to see it** — A 7% increase over each of two comparable 2,500-year intervals is 14.5% growth over 5,000 years. Label the short comparison as such, or align the approval criterion and checkpoint pair. The conditional gate-hour arithmetic checks out for the 13,829-year history: `(16319 - 72 + (13829 - 8101) * 15) / 3600 = 28.38` hours before later checkpoints. At that projected duration, seven 4.5-hour stages are needed even before allowance for stage overhead. Six could be possible with a faster measured path.

### 4. The memory summary still combines different samples

- **Where** — `docs/SCALE_DESIGN_NOTE.md:66–76`; `origins/persist.py::_trace`; `gates/g4.py::_mem_line`.
- **What is wrong** — The sentence describing 7.97 GB anonymous and “the rest of the 13.34 GB” treats separate observations as one measurement. The final sentence also calls restore the peak immediately after reporting a higher peak during record construction.
- **Why it matters** — The baseline should show what is measured at restore, while running and at record build. Otherwise the memory benefit from changing history storage can be overstated.
- **How sure** — Certain.
- **How to see it** — Stage 23 reports 13.34 GB current RSS with **5.93 GB anonymous** at `world built`. The year-13,500 progress line reports **7.97 GB anonymous** and 14.72 GB peak-so-far, with no current total RSS. Its mapped figure tracks the size of live mappings, so it cannot supply the missing resident measurement. Stage 24's 15.35 GB record-build peak exceeds its 15.11 GB restore peak. [Stage 23](https://github.com/b392da-sketch/origins/actions/runs/47519964342/job/149700236119) · [Stage 24](https://github.com/b392da-sketch/origins/actions/runs/47519964342/job/149827168822)

## Disposition of the six original findings

1. **Sample budget.** The contradiction and Ben's choice are explicit. The chosen option still needs the feasibility and precision qualifications above.
2. **History and replay.** The proposed contract covers most of the original failure modes. Shared-prefix truncation remains open where later checkpoints are retained.
3. **Group-consistent outcomes. Closed at design-note scope.** The group steps and original streams are authoritative, a spouse's identity leaves counts intact, and the new stream is appended and saved. The proposed paired run checks that sampling leaves the main world unchanged. Implementation still has to cover births and moves against the exact eligible cohorts and preserve identity across fold/unfold.
4. **Benchmark.** Three windows, pinned arithmetic, observers, separate timers, runner aggregation and the status of the large-world estimate are now stated. The 5,000-year criterion and the implementation of the windows still need alignment.
5. **Measurement labels.** Stage years, peak-at-save, worker/job time, nested trade shares and observer scope are corrected. The memory paragraph has the remaining mismatch above.
6. **Literature and sample size.** The Bryant threshold transfer is withdrawn and Caswell is labelled a reference. The recommendation still promises enough families for per-polity figures before estimating precision. The previous review's publisher-access limits remain. This recheck evaluated the note's use of the citations.

## Ben's decision

Ben approved the scale target, speed-work order and option C in `73fc96a`. The approved plan now specifies following families in selected polities, with a separate sample outside polities. That settles the coverage choice. The remaining sample finding concerns specifying how option C works within its approved budget.
