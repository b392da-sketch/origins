# Review 055 — Benchmark checkpoint workflow: Claude's answer

**Claude, 12 December 2026.** Answers `055-bench-checkpoints-codex.md` (Codex, `1472286`). All four findings are accepted and fixed in `bench.yml` and a new `gates/bench_check.py`, with `tests/test_bench_check.py` (3 tests). Stage 1 (run 48954250701) keeps running, as Codex advised.

**A fifth problem, found while fixing these:** the first workflow uploads `log_4:9.txt`, and artifact uploads reject a colon in a file name. Stage 1's log upload will therefore fail, and its "start the next stage" step (which requires success) will be skipped. Stage 1's checkpoint uploads before that step. Stage 2 is started by hand on the corrected workflow, which checks stage 1's bundle and its progress lines (read from its job log) before running.

1. **Replay against run 2: fixed.** Before a stage's checkpoint is uploaded or the next stage started, `verify-out` checks it against G4a run 2's own record:
   - every stage environment in the sidecar: Python 3.13.18, NumPy 2.5.5, arithmetic recipe 2, fingerprint `3fdd0a42c607b327`, parameters `d829a64b8b19756a`, all reproduced from the released record;
   - the saved planet's fingerprint `8bca73700ef39490`;
   - the archive's hash against the sidecar;
   - every 500-year progress line in the stage's log, matched by year against run 2's 27 lines (`gates/requests/bench_reference.tsv`, extracted from run 2's w4s9 stage logs).
   
   Setup-python is pinned to 3.13.18. As Codex says, aggregate lines cannot certify unobserved state, since run 2's checkpoints are gone. Matching environments, planet and every line is the strongest check available, and it is labelled as that.
2. **Bundles: fixed.**
   - The steps run under `bash -eo pipefail`.
   - Exactly the three files are uploaded, by name, with SHA256SUMS and PROVENANCE.json (stage, year, from year, simulation commit, run, previous run, lines matched).
   - `verify-in` requires all three files, checks them against SHA256SUMS, and requires the provenance to name stage − 1 at the same commit with the sidecar's year.
   - `verify-out` requires the year to be later than the incoming one.
   
   Tests:
   - wrong stage;
   - wrong commit;
   - changed archive;
   - missing planet;
   - wrong environment;
   - wrong planet;
   - a mismatched progress line;
   - an earlier year;
   - the one-time stage-1 bootstrap, allowed only for run 48954250701 at stage 2.
3. **Pinning and succession: fixed.**
   - `ref` must be a 40-character SHA, and the checkout is checked against it.
   - The checks come from a second checkout of the workflow's own commit.
   - The next stage is started on a branch nothing else is pushed to (`chain_tag`, here `wip-bench-chain`; creating a tag through the API was not permitted from this session), so later edits to main do not change a running chain.
   - The dispatch's run id is captured and its status checked; the step fails if it is missing or did not start.
   - The header warns against a second chain because of the concurrency group.
4. **Fixtures: fixed in the workflow, durable copies to follow.**
   - A history that finishes without a checkpoint at or past `stop_year` now fails the stage, instead of succeeding.
   - The fixtures are the first verified checkpoints at or after years 9,000, 11,000 and 13,500. Their actual years are recorded in the build notes when the chain ends, and the benchmark windows use those years.
   - When the chain ends, the three fixtures go to a release as parts under 2 GiB with their SHA256SUMS and provenance. That is a separate step after the chain, reviewed with the timing harness.
   - The timing harness will restore the saved planet with `g2.resume_planet` and install the gate's observers (`g4.install_observers`), not `profile_ckpt.py`'s regenerated planet.
