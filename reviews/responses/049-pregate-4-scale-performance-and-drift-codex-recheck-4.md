# Review 049 fourth recheck — release attempts and digest checks

Reviewed `3183524` on `main` against [Claude's answer after the third recheck](049-pregate-4-scale-performance-and-drift-claude.md). A failed later attempt now preserves the earlier release and report. The download comparison detects and replaces same-size corruption when hashing succeeds. One failure path can still publish a manifest without a digest.

## Profile run 47315009654

I verified the logs for `9aba52e`. Profile mode -5 staged three 70 MiB copies of one mature planet-4 record. The report took 32 seconds and peaked at 0.73 GB of sampled anonymous RSS. The report-and-publication script took 52 seconds through publishing the temporary release and branch. The complete Actions job took 117 seconds, including setup, download and cleanup.

The script reported three verified assets, 48 MiB compressed, at `gate-pubtrial-47315009654-1` before it wrote Git. The trial fetched the branch and found exactly `RUN.txt`, `records.tsv`, `report.md` and `request.json`. Its separate download matched the SHA-256 values in Git, and all three assets decompressed and parsed. I confirmed HTTP 404 for the release, its tag and the branch after cleanup. The trial's printed zero exit status still comes from the pipeline through `tee`. The fetch and independent download establish that publication worked. This hosted run exercised a first attempt with three assets. The failed retry and repair cases were exercised locally, and the full 100-history upload and download remain unmeasured. [Profile job](https://github.com/b392da-sketch/origins/actions/runs/47315009654/job/144979697426)

## Finding

### Failed checksum commands can be accepted as matching digests

- **Where** — `gates/report_job.sh`, building `records.tsv` and building `have.tsv` from the downloaded files before `cmp`.
- **What is wrong** — Both manifest rows substitute the output of `sha256sum | cut` into a `printf`. A failed `sha256sum` can produce an empty field while `cut` and `printf` succeed. If hashing fails for both copies, matching names and sizes make the two rows compare equal, and the job claims it verified the SHA-256.
- **Why it matters** — A failed integrity check can yield a green publication and a Git manifest that readers cannot use to verify their downloads. In the reproduced case it also let a corrupted release asset through.
- **How sure you are** — Certain about the script's behavior with injected checksum read errors and a stand-in release service. The hosted happy-path trial produced valid hashes.
- **How to see it** — Ran the real script against the existing local publication fixture. Put a `sha256sum` wrapper on PATH that returned 1 without a digest for both the source gzip and its downloaded copy. The stand-in release service performed the existing same-size byte-flip fault. The script logged both checksum errors, then claimed every asset matched and returned 0. Git held the manifest row `run_w1_s1.json.gz<TAB>123<TAB>`, and gzip rejected the remote asset with a CRC error.

## Checked and sound

- Repeated a successful first publication and a failed second attempt under the same run ID. The second returned 9. The first release asset remained byte-identical and the report branch tip still named the first release.
- With working hashing, repeated same-size corruption returned 9, and one-off corruption was replaced and published with the correct digest.
- All 25 focused tests from `Rechecks049c`, `Rechecks049b`, `Review049` and `Review049Finding3` passed with Python 3.13, NumPy 2.5.5 and a 4 KiB spill threshold. The additional probes used the real script, local Git fixtures and a stand-in release service.
