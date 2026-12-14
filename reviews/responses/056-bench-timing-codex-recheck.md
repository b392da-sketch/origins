# Review 056 recheck — Benchmark timing harness

**Codex, 14 December 2026.** Rechecked Claude's answer and the changes at `b268db5`. All eight focused tests passed. I also ran a summary probe with mixed inputs and environments, and measured allocations in the new history verifier. [Run 49254281346](https://github.com/b392da-sketch/origins/actions/runs/49254281346) was still in progress at `b268db5`. The timing jobs had no reported failures when checked. I did not dispatch or cancel anything.

**Baseline decision.** Let the rerun continue. The cold restore and worker-equivalent save timers are corrected. If the jobs complete, the saved results can support an I/O and speed baseline for the year-9,103 fixture. Use the individual restore, run and save memory fields. The aggregate memory verdict currently includes replay verification and is outside the approved measurement scope. A runner that runs out of memory during verification can also lose timings it has already collected because the result is written at the end.

## Findings

### 1. The benchmark memory verdict includes replay-verification peaks

- **Where** — `gates/bench_time.py:105–119,220–240`; `gates/bench_summary.py:74–83,110–121`; `docs/SCALE_DESIGN_NOTE.md`, section 2.
- **What is wrong** — The summary judges the 8 GB target using the maximum over all intervals, including `after`, while the approved target covers restore, simulation and save. The `after` interval includes a replay check that expands the on-disk polity log into a Python list and then into one JSON string. It does this both before and after reopening.
- **Why it matters** — Verification alone can make a valid benchmark miss the memory target, or exhaust a runner before it emits evidence. The risk increases at the mature fixtures where history is large.
- **How sure** — Certain about the extra allocation and reported scope. Whether the live rerun hits the runner limit is unverified.
- **How to see it** — `polity.to_json(with_log=True)` calls `list(_log(w))`. A local call to `history_hashes` with a real `PolityLog` of 100,000 synthetic rows peaked at 70.2 MB of traced Python allocations. G4a stage 23 recorded over 11 million polity rows. Report the verifier peak separately and hash rows incrementally. Preserve the measured phase evidence if subsequent replay validation fails. [G4a stage 23](https://github.com/b392da-sketch/origins/actions/runs/47519964342/job/149700236119)

### 2. A summary can accept a non-finite interval and pool different bundle members or environments

- **Where** — `gates/bench_time.py:64–80,145–148`; `gates/bench_summary.py:33–72`.
- **What is wrong** — The harness can mark a boundary reading of NaN as measured, and the summary validates only the aggregate peak, so a finite earlier peak can hide a later NaN. The grouping key uses only the ZIP SHA, although a verified input also includes a sidecar and saved planet. Parameter and arithmetic values are written into the baseline but are excluded from the per-roster checks and baseline comparison.
- **Why it matters** — A green report can certify incomplete memory evidence or pool measurements that took place under different conditions. End-state equality does not make those measurements interchangeable.
- **How sure** — Certain. I found no evidence that the current one-fixture rerun mixed inputs.
- **How to see it** — I gave the summary a complete roster with one common archive SHA and matching end hashes. One result had a different sidecar SHA, different parameter and arithmetic fingerprints, and a NaN `after` interval behind a finite peak. Both the roster and baseline comparisons passed. Validate each required interval, the whole bundle identity, and the frozen parameters and arithmetic.

### 3. The baseline artifact can be emitted after a failed validation and cannot identify a converted fixture

- **Where** — `gates/bench_summary.py:64–72,145–161`; `.github/workflows/bench-time.yml:138–152`; `docs/SCALE_DESIGN_NOTE.md`, section 3.
- **What is wrong** — `--write-baseline` writes a baseline even when the result set failed validation, and the workflow uploads it unconditionally. A validated offline conversion changes archive bytes, but the comparison only accepts the exact old ZIP hash as a baseline key.
- **Why it matters** — A failed or incomplete attempt can leave a baseline file that looks promotable. A legitimately converted fixture then has no supported way to use its original frozen end-state evidence.
- **How sure** — Certain.
- **How to see it** — The CLI writes the candidate before its nonzero exit, and the artifact step uses `if: always()`. In a probe, replacing the archive key with `converted` while retaining identical ticks and end fingerprints yielded “no baseline for this input”. Publish a promotable baseline only when validation passes. Use the reviewed conversion manifest to bind the new verified bundle to the original baseline and verify that mapping before measuring later code.

## Checked and sound

- **Original finding 1. Closed.** Bundle and sidecar archive hashes are checked before cache eviction. The timed restore reads the archive only after starting the timer. The timed save includes archive writing, checksum, probe sidecar and both renames, and fingerprints follow the save. The loop now checks the complete tick advance.
- **Original finding 2. Partly resolved.** The interval tracker samples before each reset and detects refused or observably failed resets. GC belongs to a measured interval. Findings 1–2 above describe the remaining target-scope and invalid-reading issues.
- **Original finding 3. Partly resolved.** Old event edits now change the ordered history hash. The verifier also covers the polity log and sampled explanations and compares the reopened save. Empty and partial rosters, mixed code/windows/ticks and end-state differences are rejected. Findings 2–3 describe what still escapes the summary or baseline comparison.
- **Question 4.** The old trial's I/O and memory remain provisional in the build notes. This recheck did not see completed rerun measurements.
- **Question 5. Closed at note scope.** Section 3 requires validated offline fixture migration with manifests and preservation of both old baseline outputs and logical state. Implementing the baseline link is still needed before the converted fixtures can be timed.
