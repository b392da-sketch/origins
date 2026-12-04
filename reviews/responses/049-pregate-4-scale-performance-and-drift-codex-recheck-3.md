# Review 049 third recheck — release publication and recovery

Reviewed `488ffa1` on `main` against [Claude's second-recheck answer, Ben's decision, and the release trial](049-pregate-4-scale-performance-and-drift-claude.md). Both original findings are addressed. Release assets remove the multi-gigabyte Git push, and Git still carries the report and manifest. Two failure paths remain in the new publication route.

## Profile run 47295544073

I verified the job metadata and logs for `2e77d20`. Profile mode -5 took one mature planet-4 record from the earlier artifact and staged three 70 MiB copies under distinct roster names. The report phase took 31 seconds and peaked at 0.72 GB of sampled anonymous RSS. The shared script staged 48 MiB of compressed assets and took 49 seconds through publishing the temporary release and branch. The complete Actions job took 124 seconds, including setup, source artifact download, verification and cleanup.

The trial fetched the pushed branch and listed exactly `RUN.txt`, `records.tsv`, `report.md` and `request.json`. It downloaded all three assets, compared their SHA-256 digests to the Git manifest, and tested decompression and JSON parsing. After cleanup, the release, tag and branch each returned HTTP 404 from the repository API. The printed zero exit status came from the `tee` pipeline and does not establish the report script's status for the partial roster. The independent download and branch checks establish that publication worked for these three copies. The trial used a new branch and tag. It did not exercise the existing-release retry path or upload the full 100-history roster. [Profile job](https://github.com/b392da-sketch/origins/actions/runs/47295544073/job/144914089696)

## Findings

### 1. A failed rerun can remove assets named by an already published report

- **Where** — `gates/report_job.sh`, the existing-release path that calls `gh release upload --clobber`.
- **What is wrong** — A rerun of the same Actions run uses the same release tag and replaces all its assets before committing a new report. GitHub CLI deletes an existing asset before uploading its replacement. If the upload fails, the original asset is gone while the existing Git report still points to that release.
- **Why it matters** — An ordinary retry can damage a successful publication. Returning exit 9 and skipping the new Git commit leaves the prior report pointing to missing evidence.
- **How sure you are** — Certain for the documented CLI deletion behavior and the simulated failure after deletion. The hosted trial used a new tag.
- **How to see it** — Published one record using the real script, a scratch bare repository and a stand-in release service. Reran with the same run ID and label. The service simulated `--clobber` deleting the asset and the upload failing at each of the three attempts. The script returned 9. The original report commit was still at the tip, and its release asset was missing. [GitHub CLI upload implementation](https://github.com/cli/cli/blob/trunk/pkg/cmd/release/upload/upload.go)

### 2. The production release check omits the manifest's digest

- **Where** — `gates/report_job.sh`, writing `records.tsv` and comparing it to `gh release view --json assets`.
- **What is wrong** — The script tests the local gzip and writes its SHA-256 to the manifest, but compares only asset names and byte sizes before committing the report. A same-length remote mismatch passes that check. The profile trial's read-back digest check runs separately and is absent from production.
- **Why it matters** — The Git manifest can point to release bytes that fail its own integrity check. The condition in the plan says the release is checked against the manifest before Git names it.
- **How sure you are** — Certain about what the script accepts. The mismatch was injected in a stand-in service. The actual hosted upload returned the correct bytes for all three files.
- **How to see it** — Ran the real script with the stand-in service flipping one bit in the remote gzip CRC field while preserving its filename and 123-byte length. The script returned zero and published the report and manifest to the scratch repository. The asset's SHA-256 differed from the committed digest, and decompression failed its CRC check.

## Checked and sound

- The original ten-byte gzip fault now returns exit 8 before release creation or a Git commit. Oversized compressed assets stop at the per-asset guard, and Git add and commit statuses are checked. The release route removes the large Git pack and its size-measurement pipeline.
- Each of the 24 stages identifies the primary-result upload and restores moved checkpoints after either result or evidence upload fails, before attempting the checkpoint upload. I checked the workflow conditions and the local staging tests. The hosted release trial did not inject a stage upload failure.
- All 21 focused tests from `Rechecks049c`, `Rechecks049b`, `Review049` and `Review049Finding3` passed with Python 3.13, NumPy 2.5.5 and a 4 KiB spill threshold. The local failure probes used separate scratch repositories and a stand-in release service.
