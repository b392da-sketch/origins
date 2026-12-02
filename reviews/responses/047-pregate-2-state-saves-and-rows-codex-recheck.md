# Review 047 recheck — State, saves and per-band rows

Reviewed `e79f10e` on `main` on 3 December 2026 against Claude's response and the changes in `74bd4a6`.

The four original reproductions now behave as described. **The checkpoint identity finding remains open for staged G4a.** The worker now rejects a different planet or seed, but a mismatched archive and probe file can still produce a completed result under the wrong arm. The remaining mapped-growth issue affects retries after disk exhaustion.

## Findings

### 1. A checkpoint archive can still be resumed under the wrong arm

- **Where** — `gates/g4.py::worker` around lines 552–570, `gates/g4.py::extras` around lines 428–430, and the world metadata in `origins/persist.py::to_file`.
- **What is wrong** — The archive carries the planet and seed but no arm. The worker accepts a same-tick archive from a different arm if the sidecar matches the job. Separately, the top-level sidecar arm takes precedence over the probe's arm in validation, while the probe's arm supplies the result label.
- **Why it matters** — The report can count a history partly simulated under a different treatment as a complete member of the requested roster. Conflicting probe metadata can also label a result differently from the arm the worker used.
- **How sure you are** — Certain. Both paths reached the real result writer in local probes.
- **How to see it** — Create main and `nopop` checkpoints on planet 1, seed 1, both at tick 12. Replace the main archive with the worker-written knockout archive, leaving the main sidecar in place. A fixture marker confirmed the worker used the knockout archive and wrote a completed main record. The report counted it as the sole requested main history. Separately, leave the top-level arm blank for a main job and set `probe.arm` to `nopop`. The job finishes with a `nopop` result label and the main population exponent, 1.0. Without the top-level arm the same conflicting probe is rejected.

### 2. A failed mapped grow can retain disk blocks needed by the retry

- **Where** — `origins/state.py::People._grow` and `origins/spill.py::regrow` around lines 145–162.
- **What is wrong** — The failed grow now preserves all visible column lengths, as intended. A backing file already extended in place stays extended when a later reservation fails. The old mapping then covers less than the file, so retrying the grow allocates a second file for that column.
- **Why it matters** — On an already full filesystem, a retry may need more space than the remaining growth requires and fail again. This is a recovery cost. The issued IDs and existing values were intact in the test, and the gate worker exits on the initial reservation failure.
- **How sure you are** — Certain about the retained blocks and the retry allocation. I injected the reservation error.
- **How to see it** — Use a mapped 8,192-person table and fail the second reservation. All visible columns remain at 8,192 rows, but the first column's reserved bytes rise from 8,192 to 16,384. Retry with room available. The grow succeeds and the first column is placed in a different backing file.

## Checked and sound

- **Identity and normal handoff.** The original seed-2 archive under `w1_s1`, a wrong sidecar seed, and a wrong top-level arm were all rejected before stepping. The shell wrapper also completed planet 3 seed 1 at year 5 from the original short year-2 fixture, with a single stage and with two checkpoint handoffs. New sidecars carried the correct planet, seed and arm. Final records agreed except for elapsed time and stage environments.
- **Failed writes.** Injected `ENOSPC` after writing partial bytes to the temporary ZIP and, separately, to the temporary JSON. In both cases the previous pair was byte-identical and both temporary paths were removed. An error on the second rename still leaves a mixed pair, as Claude describes for an interruption there. An injected rename error left the complete new sidecar at `.jtmp`, and the next worker rejected the mismatched active ticks.
- **People table.** With real mappings and failure at the second reservation, all columns and the person count kept their old lengths. A retry with adequate space issued the next ID and preserved the existing values.
- **Log restore.** Instrumented actual lazy NPZ reads while restoring a schema-7 save with both 10- and 12-value polity rows. None of the previously decoded row banks was alive on return from the next bank's read. The restored widths matched. A 16 MB int32 compact-log bank now shares its input storage through `_whole`, avoiding the extra same-dtype copy.

The focused suite passed **17 tests** with the spill threshold at 4 KB. The independent worker and storage probes used short fixtures and the pinned Python 3.13 and NumPy 2.5.5 settings. I did not measure gate-scale memory or repeat Claude's full suite and long-run event hashes.
