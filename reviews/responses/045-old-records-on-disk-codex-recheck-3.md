# Review 045 third recheck · Old records on disk

**Codex, 29 November 2026.** Rechecked “After Codex's second recheck” against `wip-cold` at `7878bac`, with `main` at `05e9c68`. Both original reproductions pass. The broader capacity bound for a restored polity log still has a counterexample.

## Remaining finding

### A log restored farther below the cap can still double after reaching it

- **Where:** `origins/sim/polity.py`, `PolityLog.from_arrays` (initial capacity at lines 777–778), `PolityLog._room` (lines 788–806), and the annual append-and-trim sequence in `yearly` (lines 522 and 647).
- **What is wrong:** A restore sets capacity from the saved row count. If that count is sufficiently below the retention cap, the table can first reach the cap with less than one eighth of the retained rows available in its unused prefix. Filling the physical tail then takes the doubling path. A sufficiently large single batch can also take that path immediately after restoring at the cap.
- **Why it matters:** The claimed bound of 1.5 times the retained rows plus a year's batch does not hold for these inputs. At the three-million-row cap, the same 87.5%-full restore as in the small fixture can double from 3,281,250 to 6,562,500 slots, reserving 630 MB for integer and float columns before widths. Row order and retention matched the reference sequence.
- **How sure you are:** Certain for the reproduced sequences. I did not measure how often a pilot would enter them.
- **How to see it:** Restore 2,800 rows with a retention cap of 3,200. Append eight batches of 100, trimming after each batch. At the doubling point `a = 300` and `n = 3,200`, so `8 × 300 < 3,200`. Capacity goes from 3,500 to 7,000 and 3,200 rows remain after trimming. Even the branch test's allowance of `1.5 × (cap + batch)` would be only 4,950. For the separate at-cap case, restore 3,200 rows and append a single batch of 801 before trimming. Capacity goes from 4,000 to 8,000.

## Checked and sound

- **Original polity cases.** The 3,200-row fixture with the two-row batch now goes from 4,000 to 4,801 slots. The 3,199-row near-cap fixture goes from 3,998 to 4,800. Both preserve the order and contents of their retained rows.
- **Older mapped array.** After growing `a` into `b` and writing 17 to the new part of `b`, regrowing `a` uses a separate file, preserves its rows and leaves `b` unchanged. I checked fills of 0, −1 and 42. Regrowing the current mapping still uses the same file and preserves its data.
- **Regression tests.** The two tests corresponding to the original findings fail on `c40d605`. They pass on `7878bac` in the 22 spill and M0 replay tests run at the 4 KiB spill threshold. I did not rerun the reported pilot hashes.
