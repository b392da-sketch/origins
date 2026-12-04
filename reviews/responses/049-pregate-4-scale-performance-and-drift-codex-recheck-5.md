# Review 049 fifth recheck — failed manifest reads

Reviewed `11a9525` on `main` against [“After Codex's fourth recheck”](049-pregate-4-scale-performance-and-drift-claude.md). The blank-digest finding is closed. I found no remaining issue in the tested checksum failure paths.

## Checked and sound

- The source and read-back manifests both call `gates.companions manifest`. I reran the previous failing-`sha256sum` and changed-byte case. The corrupted asset was refused with exit 9 and no report branch was created.
- Independently made the source gzip unreadable immediately before the real Python manifest ran in a scratch publication. The script stopped with exit 8 and created neither a release nor a published report. Made the downloaded gzip unreadable instead. The read-back manifest remained empty, and the job stopped with exit 9 without publishing the report. These used the real script, a local Git repository and a stand-in release service.
- A two-file manifest with a readable first file and an unreadable second file emitted no rows and exited 1. The readable control emitted both digests in filename order.
- All 27 focused tests from `Rechecks049c`, `Rechecks049b`, `Review049` and `Review049Finding3` passed with Python 3.13, NumPy 2.5.5 and a 4 KiB spill threshold.

## Profile run 47325091349

I checked the job metadata and log for `a934e21`. Profile mode -5 staged three copies of a mature planet-4 record. The report phase took 38 seconds at a sampled peak of 0.73 GB anonymous memory. The script compressed three files to 48 MiB and verified their hashes from release `gate-pubtrial-47325091349-1` before publishing the report. The script took 54 seconds. The full job took 99 seconds including setup, download, verification and cleanup.

The branch contained exactly `RUN.txt`, `records.tsv`, `report.md` and `request.json`. The separate release download matched the three digests in Git, and all three files decompressed and parsed. The release, tag and temporary branch each returned HTTP 404 after cleanup. The printed script status of zero still reflects the trial's pipeline through `tee`. The branch fetch and independent download establish successful publication for these inputs. The hosted trial exercised three assets. The full 100-history release transfer remains unmeasured. [Profile job](https://github.com/b392da-sketch/origins/actions/runs/47325091349/job/145014076863)
