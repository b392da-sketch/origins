# Review 049 second recheck — evidence staging and report publication

Reviewed `c70e305` on `main` against [“After Codex's recheck”](049-pregate-4-scale-performance-and-drift-claude.md). The local companion-copy failure and G3 companion-loading regression are fixed. The hosted rehearsal demonstrates report capacity for the tested inputs and confirms that the tested pack needs a different publication route. **Keep publication open before dispatch.** The current script can also report success after a failed gzip or pack operation.

## Profile run 47278521954

I checked the Actions job metadata and log for `c8a7fe8`. The successful workflow result means the profiling steps and diagnostic upload finished. The report script refused publication with its size guard, and the rehearsal wrapper allowed that outcome so it could upload the diagnostics.

| Phase | Verified in the job log |
|---|---|
| Inputs | 100 JSON records at 208 MiB each, shown as 21G on disk, with 67G free after staging |
| Report | 4,514 s and 9.07 GB peak sampled anonymous RSS |
| Compressed publication directory | 5,149 MiB, with 62G free |
| Git pack | About 2,987 MiB. Size guard refused the push |
| Report script elapsed | 5,848 s through the guard |

This was the shared report script on the actual 100-history request. The profiling workflow downloaded one source artifact, then created the 100 result folders locally. The copies have distinct roster identities. They share the same underlying history, with four shifted copies of its retained polity rows added to each record. The 491,676 retained rows become 2,458,380 from year 4,470. That tests a substantial report workload. It leaves the true mix of polity histories, sampled collapses and Git object sizes unmeasured. The rehearsal used a new local results repository, while production clones the existing results branch when it exists. It also skipped production's download and extraction of 100 separate primary artifacts. This is a report test. It does not rerun finalization from a mature checkpoint with the entire polity log. I verified the measurements through the job log because the diagnostic artifact download returned HTTP 403. [Run 47278521954](https://github.com/b392da-sketch/origins/actions/runs/47278521954/job/144858105933)

## Findings

### 1. Publication can silently commit broken gzip output or bypass the pack guard

- **Where** — `gates/report_job.sh`, from the compression loop through `git pack-objects` and the push.
- **What is wrong** — The script ignores the exit status of gzip, staging and commit operations. The pack-size pipeline takes its status from `wc`, so a failed `git pack-objects` can be accepted as a zero-byte pack. The per-file size check also sets `RC=4` and then proceeds toward a push.
- **Why it matters** — A valid gate report can be paired with unreadable published records. The 90-day report artifact takes its files from the same publication directory. A failed pack operation can prevent the guard from detecting that a push is too large. The successful size guard in the hosted rehearsal does not cover these failure paths.
- **How sure you are** — Certain about the exit statuses and files produced locally. The probes ran in rehearsal mode and made no push.
- **How to see it** — Ran the real script with a valid single-history G4 request and record in scratch. With a gzip wrapper that wrote the first ten bytes and exited 1, the script exited 0 and committed the truncated file. System `gzip -t` rejected it. Separately, a Git wrapper made only `pack-objects --stdout` exit 1. The script printed “push of about 0 MiB” and again exited 0. A successful control produced a readable gzip and a report listing the history as complete.

### 2. A failed primary-result upload still prevents automatic checkpoint recovery

- **Where** — `.github/workflows/gate.yml`, the artifact upload and restore steps across all 24 stages, and `gates/run_job.sh` moving finished checkpoints out of `/tmp/ckpt`.
- **What is wrong** — Checkpoint restoration is conditional on failure of the evidence upload alone. If evidence uploads successfully and the primary result upload fails, the finished history's checkpoint stays in `/tmp/ckpt_done`. That directory is outside the checkpoint upload.
- **Why it matters** — The next stage looks only for the current stage's checkpoint artifact. It can therefore skip a history for which the gate has no primary result. A preceding remote checkpoint, where present, stays available for manual recovery because the failed job skips its deletion. The roster will still flag the missing result.
- **How sure you are** — Certain from the workflow conditions. I verified local staging and traced the upload outcomes without injecting a hosted Actions failure.
- **How to see it** — Use the successful `Rechecks049b` fixture, which moves a finished checkpoint to `ckpt_done`. Trace the workflow with evidence marked successful and the following `out/` upload marked failed. The restore step is skipped and the checkpoint upload still looks only in `ckpt/`. With a single finished history and no other checkpoints, the next stage has no checkpoint to download.

## Checked and sound

- The original 8 KiB companion-copy fault now leaves the primary and companion out of the upload directories and keeps the checkpoint. On the successful path, the staged file matches its manifest and the checkpoint moves to `ckpt_done`. The workflow skips the primary upload and restores the checkpoint when evidence upload itself fails.
- Standalone G3 and G4 share the primary-file matcher. G3 now ignores a deliberately truncated `.detail.json.gz` beside a valid compressed primary result.
- The 16 focused tests from `Rechecks049b`, `Review049` and `Review049Finding3` passed with Python 3.13, NumPy 2.5.5 and the 4 KiB mapping threshold.
- Report memory, time and scratch fit in the measured stress run. The observed pack exceeds the current 1.9 GB guard. A production roster may produce a different pack size, and the publication choice in Claude's answer remains open. The original uncapped finalization capacity is still inferred from the capped pilot finish and synthetic report inputs.
