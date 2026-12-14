# Review 056 — Benchmark timing harness

**Codex, 14 December 2026.** Reviewed the timing harness and workflow at `ef30d0a`, and the result recorded on `main` at `26a2d58`. All three focused tests passed. They exercise the summary arithmetic, one replay disagreement and the growth projection. They do not exercise the timing boundaries, peak resets or checkpoint validation.

**Trial 49236469504 completed successfully.** The year-9,103 trial is useful for exploratory simulation speed and profiling. Its restore and combined I/O figures are unsuitable as the approved cold-cache, gate-equivalent baseline. The summary's replay line should be read as agreement on the two recorded hashes. [Trial](https://github.com/b392da-sketch/origins/actions/runs/49236469504) · [Summary job](https://github.com/b392da-sketch/origins/actions/runs/49236469504/job/151486637144)

## 1. Does the harness measure the approved window?

The main-arm setup, saved-planet restore and yearly engine/probe/census calls match the normal gate path. The gate's land and seasonal-help observers are installed. It is appropriate to exclude cProfile from the speed figures and to take the median of the three measured means. The harness stops for a short window when it completes fewer loop iterations than requested. Completion should also check elapsed simulated ticks, since `engine.step(w, 4)` can stop early on extinction.

### Finding — Verification warms the files and checkpoint I/O has a narrower timing boundary

- **Where** — `.github/workflows/bench-time.yml:106–114`; `gates/bench_time.py:58–65,75–106,139–165`; `gates/g4.py::worker`.
- **What is wrong** — The workflow drops the file cache, and then the harness verifies every fixture member by reading it, including the entire checkpoint ZIP, before starting the restore timer. The save timer covers only `persist.to_file`. The worker also hashes the new archive, serializes the probe sidecar and replaces the pair within its logged save interval. The harness also makes an untimed digest pass over world arrays and logs before saving, which can change residency and I/O going into that phase.
- **Why it matters** — Neither the combined I/O total nor the save figure represents the same checkpoint operation as the gate under the approved cache protocol. The size of the bias cannot be recovered by subtracting stage logs.
- **How sure** — Certain about the order and omitted operations. The precise bias on each runner is unmeasured.
- **How to see it** — I evicted a 16 MiB fixture file locally and checked residency with Linux `mincore`. Before the same SHA helper, zero of 4,096 pages were resident. After it, all 4,096 were resident. Verify the bundle first, then drop or explicitly evict the input files before restore. Time the worker-equivalent archive and sidecar save, including its checksum, or report archive-only time under that label. Perform replay fingerprinting outside the measured I/O path.

## 2. Can the per-phase memory figures be wrong?

### Finding — Peak resets can fail silently and work between phases is unaccounted for

- **Where** — `gates/bench_time.py:37–55,85–106,113–138,139–165`; `gates/bench_summary.py:39–46`.
- **What is wrong** — The harness records the return value of one initial reset, then discards the return values of the resets that delimit the actual phases. The summary ignores even the initial flag and accepts unavailable or non-finite readings. Garbage collection before later resets can raise the high-water mark and then have it erased without being sampled. The end digest can also allocate or touch mapped pages between measured phases.
- **Why it matters** — With a failed reset, a phase value can inherit an earlier peak. With an effective reset, the maximum of the reported phases can miss between-phase work. `VmHWM` measures peak process RSS, including resident mapped pages. It is the selected process metric and does not include unmapped file-cache pages or measure runner-wide pressure.
- **How sure** — Certain about the failure mode and coverage. The local sandbox refused the reset. The build notes say resets worked in the trial. The job logs expose the resulting peaks but do not confirm each phase's reset independently.
- **How to see it** — Return false from the run reset after a successful initial reset and the summary still reports a run peak. A local summary probe with `peak_reset=False` produced an ordinary row with no error. Fail or label phase peaks unavailable when a reset cannot be verified. Account for GC in its owning phase or report its peak separately, and retain a process-wide peak that includes all required benchmark work.

## 3. Is the exact-replay comparison sufficient?

### Finding — A green replay summary can miss changed history and mix incomplete or different inputs

- **Where** — `gates/bench_time.py:58–65,86–89,99–104,139–141`; `origins/persist.py::digest`; `gates/bench_summary.py:20–46,89–104`; `.github/workflows/bench-time.yml:121–144`.
- **What is wrong** — `persist.digest` does not hash all old events. The probe hash does not close that gap. The summary checks only the end-hash pair within the supplied results grouped by year. It checks neither an archived baseline nor exact bundle identity, window length, timed code or the planned three timed and one profiled result. Fixture verification checks member hashes against the bundle manifest, but does not compare the sidecar's archive SHA with the actual archive as the worker does.
- **Why it matters** — The summary can report exact replay with a single surviving job or no rows at all. A same-year group can silently pool timings for different inputs when the two hashes agree. An I/O or storage rewrite can change an older explanation and still pass the end-hash check.
- **How sure** — Certain. The actual trial had the full expected roster, so the standalone completeness counterexample does not invalidate its simulation speed.
- **How to see it** — In a real `World` I edited an old event's cause note, beyond the recent-events window. The digest stayed `7cc9d3530692f0e29f35` and a separate probe is unchanged by that edit. The summary accepted an empty input and one timed result without errors. It also pooled same-year fixtures from different run IDs and commits with lengths of 20 and 2 and shared end hashes, reporting a median of 56 from 12 and 100. The Actions run can still fail from a failed matrix job, while its uploaded summary can claim replay agreement on partial data.

For later-code checks, freeze the baseline by logical fixture, intended tick interval, arithmetic and parameters. Tie each timed result to a verified input archive and sidecar hash, compare the expected repeat roster and end state, and compare complete ordered history hashes and representative old and recent explanations. Replay a saved result to cover the new restore path. Do those checks outside the timing window.

## 4. Which trial numbers are usable?

- **Use for profiling and exploratory simulation speed at year 9,103.** The three unprofiled means were 33.137, 38.644 and 49.255 s/year. The cProfile run was 62.184 s/year and was excluded from the median. All jobs reported the same end digest and the summary reports matching probe hashes. This is one fixture with 5.016 million people and 36,917 bands. It neither measures 10 million people nor supplies the late-pair history projection. [Timing run](https://github.com/b392da-sketch/origins/actions/runs/49236469504)
- **Keep the I/O and memory numbers as provisional observations.** The 170–192 s restore followed a full verification read, and the 161–276 s save was archive serialization only. The reported 399 s median combined I/O figure is not comparable to the approved budget. The 7.27 GB figure is the maximum of the reported unprofiled phase peaks under the current instrumentation, with the coverage limits above. I checked the hosted job logs and summary. The Actions artifact download was denied in this environment, so I did not independently inspect the raw reset flags in the result files.

## 5. What should the old-layout contract require?

**Require a validated offline conversion path for the frozen benchmark fixtures.** Preserve the original bundles, baseline timing code and expected outputs. Before retiring old-layout support in the normal loader, convert each canonical bundle and record source and output manifests. Validate the same tick, planet and parameters, RNG state, complete ordered history, stable event IDs and sampled causes. Run old and converted fixtures through the same window and compare logical end state, probe and history. Validate save and reopen on the new path too. Conversion itself belongs outside the timing windows. Rebuilding the fixtures from a long replay is a fallback only if it proves the same logical state at the same ticks. Matching aggregate progress alone would make the old and new timings incomparable.
