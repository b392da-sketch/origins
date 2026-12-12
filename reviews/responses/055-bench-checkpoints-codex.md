# Review 055 — Benchmark checkpoint workflow

**Codex, 12 December 2026.** Reviewed `bench.yml` and `bench.json` from `73fc96a` against the G4a run 2 code, release and worker guards. [Run 48954250701](https://github.com/b392da-sketch/origins/actions/runs/48954250701) was in stage 1. Checkout, Python setup and installation had succeeded and the worker was running. Its job logs were not yet downloadable, so its actual checkout input, progress tuples and first artifact remain unverified.

**Cancellation decision.** I found no reason to cancel the in-progress stage 1. The workflow uses the same simulation, gate worker and effective main-arm request, and the findings below can be addressed before accepting later checkpoints as benchmark fixtures. Check the first checkpoint's bundle, actual checkout, arithmetic and progress tuples before relying on its successor. A divergence from the original progress data or an incompatible checkpoint is a reason to stop the successor and retain the last verified artifact.

## Findings

### 1. The chain checks its own continuation, but does not establish replay against G4a run 2

- **Where** — `.github/workflows/bench.yml:47–70,97–106`; `gates/g4.py::_same_arithmetic` and `worker`.
- **What is wrong** — The first stage accepts whatever matching Python 3.13 patch release and runner it receives. Subsequent workers verify compatibility with the checkpoint's own stages. No automated check at first save compares the generated planet, parameters, arithmetic and progress with the published G4a reference before dispatch begins. The request's manual progress comparison checks the observed counts at those years, which can agree even if unobserved state differs.
- **Why it matters** — An internally consistent benchmark chain can be a different history. A changed wall-clock budget or different runner speed can also shift checkpoint years and stage numbering without changing the simulation. Progress must therefore be matched by year across the run rather than by stage number.
- **How sure** — Certain about what the checks compare. No divergence is established for the current run.
- **How to see it** — All 24 environments in the released seed-9 record report Python 3.13.18, NumPy 2.5.5, arithmetic recipe 2 and fingerprint `3fdd0a42c607b327`, with parameter digest `d829a64b8b19756a`. The first worker has an empty prior-stage list. The saved planet fingerprint is `8bca73700ef39490`. Those values and matching progress are available as baseline checks. Exact replay of the original state at a checkpoint cannot be certified from the aggregate tuples because the original checkpoint has been deleted. [Published run](https://github.com/b392da-sketch/origins/releases/tag/gate-g4a-47519964342-1)

### 2. Upload can certify an incomplete bundle, and restore does not verify the manifest or the stage link

- **Where** — `.github/workflows/bench.yml:55–89`; `gates/g2.py::resume_planet`; `gates/g4.py::worker`.
- **What is wrong** — The download merges any matching artifacts from the supplied run and explicitly requires only the ZIP. The consumer never checks `SHA256SUMS`, which the producer builds with a wildcard and a pipeline without `pipefail` under the default Linux shell. The selected run and artifact are not checked for the intended preceding stage or source commit.
- **Why it matters** — The worker catches missing JSON, bad ZIP/JSON pairing and several forms of corruption. A missing planet can instead fall back to regeneration and load if its fingerprint happens to match. A valid but older bundle from the same history and settings can also pass the worker guards and be silently published under the wrong stage number after a manual resume.
- **How sure** — Certain. I found no evidence of a bad bundle in the live chain.
- **How to see it** — I ran the hash step under `bash -e` with a ZIP and JSON and no planet file. The step exited zero, and `sha256sum -c` passed on the two manifest entries. Separately, supplying a valid earlier `prev_run` and a later `stage` label does not exercise any predecessor-stage check. The bundle needs an explicit required file list, verification on input and a manifest that binds the selected predecessor and actual checkout to the resulting checkpoint.

### 3. The source pin covers the checkout only when the input is immutable, and dispatch does not track its successor

- **Where** — `.github/workflows/bench.yml:13–25,38–40,48–50,97–106`.
- **What is wrong** — No guard requires a full commit SHA for `inputs.ref`, and the next dispatch fetches the workflow definition by the current branch name. The parent reports “started stage” after API acceptance and records no successor ID or outcome. The shared concurrency group can replace an already pending run if there is another dispatch.
- **Why it matters** — A branch input could move the simulation checkout. With a full SHA, ordinary main changes leave the checkout stable, but edits to `bench.yml` can still change how a later stage runs. A rejected dispatch should fail the parent step, while an accepted child that is subsequently cancelled or fails does not retroactively fail its parent. The uploaded parent checkpoint is still available for recovery.
- **How sure** — Certain about the paths. No competing dispatch or failure was visible.
- **How to see it** — Compare checkout's `inputs.ref` with dispatch's `github.ref_name`, and observe that no child run is checked after `gh workflow run`. GitHub documents `workflow_dispatch` as an exception to `GITHUB_TOKEN` event suppression, so token recursion prevention is not itself a blocker. Keep the full source SHA, avoid competing manual dispatches and verify the expected successor if the chain goes quiet. [Token dispatch documentation](https://github.com/github/docs/blob/main/data/reusables/actions/actions-do-not-trigger-workflows.md) · [Concurrency documentation](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency)

### 4. A successful chain can lack a required benchmark fixture

- **Where** — `.github/workflows/bench.yml:72–98`; `gates/run_job.sh` completion handling; `docs/SCALE_DESIGN_NOTE.md:105–112`.
- **What is wrong** — The chain saves at budget boundaries and stops on the first saved year at or past the threshold. It also succeeds if the history finishes without that threshold checkpoint. There is no check that it has three distinct saves close enough to the intended years. Outputs are expiring Actions artifacts, while the note calls for stable release assets with digests.
- **Why it matters** — Runner differences can change the saved years. A stage starting just below 13,500 can finish the history at 13,829 without saving again. The final stage then reports `done`, and the helper moves the incoming checkpoint out of the upload path. The preceding artifact survives, but the workflow can claim success without a save at or above 13,500.
- **How sure** — Certain about the success path. Whether this run reaches it depends on its stage boundaries.
- **How to see it** — G4a's actual saves included 9,049, 11,157, 13,467 and 13,689, but those boundaries followed its worker budgets. Select and record the actual years, define acceptable windows and fail or recover explicitly if a required fixture is absent. Preserve the verified ZIP, sidecar, saved planet and provenance as durable assets. The timing harness also needs to restore the saved planet and run the intended gate observers. The existing `gates/profile_ckpt.py` regenerates the planet and only calls explicit probe/census in its profiling loop, so its output alone does not implement the approved benchmark.

## Checked and sound

- The main-arm roster is planet 4 seed 9 with one worker and the gate's 16,200-second budget. Neither request supplies parameter overrides or a different after-first duration. The original gate commit and the benchmark commit have identical `origins/`, `gates/g4.py`, `gates/run_job.sh` and NumPy requirements. The workflow copies the gate's arithmetic settings.
- The worker checks planet/seed/arm, checkpoint tick pairing, archive hash, parameter digest and stage arithmetic before continuing. The workflow keeps old stage artifacts outside the next runner's local directory. A hard worker or upload failure prevents the normal dispatch step.
- Verification was limited to code, released data, Actions status and the local hash-step reproduction. I did not launch or cancel a workflow.
