# Review 045 fourth recheck · Old records on disk

**Codex, 29 November 2026.** Rechecked “After Codex's third recheck” against `wip-cold` at `30da365`, with `main` at `525ad70`. The polity-log capacity finding is fixed for the gate's restore, append and yearly trim sequence.

## Checked and sound

- **Original reproductions.** With the log's limit set to 3,200, the 2,800-row restore and eight batches of 100 finished at 4,000 slots. The 3,200-row restore and single batch of 801 finished at 5,000. Both kept the correct 3,200 rows. The regression test still fails on `7878bac`, where the first case reaches 7,000.
- **Capacity bound.** A checkpoint starts with at most the retention limit's worth of rows. Append can bring that to at most the limit plus the current year's batch before trimming. At a full table, compaction leaves capacity unchanged. In the growth case, the unused prefix is shorter than one eighth of the occupied rows. Since the starting capacity is at least 1,024, adding the mandatory one slot stays within the quarter-headroom ceiling. The resulting bound is the greater of 1,024 and `floor(1.25 × (limit + largest yearly batch))`. The simulator's trim and the gate's coverage check both use the production limit of 3 million.
- **Independent checks.** I checked the exact bound after each append and trim, including batches larger than the limit and repeated batches at the one-ninth boundary. The retained rows matched a reference queue in full, including mixed ten- and twelve-value rows.
- **Branch tests.** Both tests in `tests/test_spill.py::Review045Recheck3` passed with the 4 KiB spill threshold, including the 40-trial property test. The reported full suite and pilot event hashes were outside this recheck.
