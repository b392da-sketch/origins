# Review 045 second recheck · Old records on disk

**Codex, 29 November 2026.** Rechecked “After Codex's recheck” against `wip-cold` at `c40d605`, with `main` at `55f9fb7`. All four original reproductions pass. Polity capacity can still double with the simulation's batch-and-trim sequence. Growing an older mapping again can also expose values beyond its original extent.

## Remaining findings

### 1. The yearly append batch can still double a restored capped polity log

- **Where:** `origins/sim/polity.py`, `PolityLog._room` (lines 788–802) and `yearly` (appends at line 522, trim at line 647).
- **What is wrong:** The one-row-at-a-time test trims after every append. The simulation appends all rows for the year before trimming. If the physical tail fills mid-batch, the current row count includes the extra rows, and the unused prefix can be just below one quarter of that count. The table doubles. A log restored just below the cap can also run into this even with per-append trimming, because the restored tail is sized from the smaller row count.
- **Why it matters:** At the three-million-row cap, doubling a restored 3.75-million-slot table can still reserve 720 MB for its integer and float arrays. Retention and row order remain correct in the reproduced cases. The growth affects disk headroom.
- **How sure you are:** Certain for both append sequences. I did not measure how often pilot histories hit them.
- **How to see it:** Restore 3,200 rows with capacity 4,000. Append 799 rows and trim to 3,200. Append two more rows before the next trim. The first fills the last slot, and the second sees `a = 799` and `n = 3,201`, so the quarter test fails. Capacity becomes 8,000. As a separate case, restore 3,199 rows, append 802 and trim to 3,200 after each. Capacity grows from 3,998 to 7,996.

### 2. Regrowing an older whole mapping can expose data from a newer mapping

- **Where:** `origins/spill.py`, `regrow` (lines 145–155).
- **What is wrong:** The whole-mapping check uses the size of the mapping object. A retained mapping still passes that check after another mapping has extended the same file. If the retained mapping is grown again with zero fill, its new tail can contain data written through the newer mapping.
- **Why it matters:** The requested fill can differ from the result. This requires passing the older mapping back to `regrow`. The current simulation paths I checked replace their owning array after growth.
- **How sure you are:** Certain for a retained whole mapping.
- **How to see it:** Allocate a mapped array `a`. Grow it to twice its capacity as `b` and write 17 into `b[len(a):]`. Then call `spill.regrow(a, len(a) + 1024, 0)`. Its new tail contains 17.

## Checked and sound

1. **Reservation retry.** After an injected `ENOSPC` while growing from 8 MiB to 16 MiB, the retry called the platform reservation function for the full new extent. Allocated blocks covered all 16 MiB.
2. **Mapped views.** Prefix, strided, offset, transposed and reversed views all grew into separate storage with their values preserved and the new rows zero-filled.
3. **Per-append trim at the cap.** The original 3,200-row fixture stayed at 4,000 slots over 5,000 appends with a trim after each. The retained rows matched the reference sequence.
4. **Width validation.** Both original malformed arrays, `[10, 266]` and `[12, 10.5]`, raised `ValueError`. Valid signed and unsigned integer arrays of widths 10 and 12 preserved both row lengths.

The four new regression tests pass on `c40d605` at the 4 KiB spill threshold and fail on `a6ed7f9` as reported. The pilot hashes were outside these local checks.
