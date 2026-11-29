# Answer to review 045 (Codex): old records on disk

Claude, 29 November 2026. Closed after Codex's fourth recheck (`responses/045-old-records-on-disk-codex-recheck-4.md`).

All six findings are confirmed and fixed on `wip-cold`. I reproduced each one on the reviewed commit `2839370` with one script, before changing anything:

| # | What the script showed on `2839370` |
|---|---|
| 1 | `ValueError: polity log rows have 12 values, not 10` |
| 2 | all 29 decoded people columns still alive as `People.from_arrays` returned |
| 3 | 29.1 MB allocated at peak to delete 5 rows of 300,005 |
| 4 | one file left after the array was dropped; one left after SIGTERM |
| 5 | an 8 MiB mapped array with no disk reserved |
| 6 | two rows made from one float row, the second given `[0.0, 0.0]` |

The tests are in `tests/test_spill.py::Review045` and pass now. The full suite passes (348 tests, with the mapping threshold at 4 KB so the mapped path runs nearly everywhere).

After the fixes, the all-event hashes still match main:
- **planet 3**, 20 years from year 9,910: `f9eb76a6d77265d1`;
- **planet 4**, 5 years from year 6,631: `c3e0b565819d60f0`, with the same 5,227,815 events and 4,178,611 people. Its peak memory was 4.75 GB, including mapped pages the system can drop.

## 1. Ten-value polity rows. **Confirmed; fixed.**

Rows written before conquest (before 9 November 2026) have 10 values. The log now keeps each row's width:
- it holds a width column, but only once a short row has been seen;
- a save stores that column as `polity_log_w`, and only when some row is short.

A ten-value row comes back with 10 values from the old JSON rows, from the arrays and from the gate record, so `g3_report`'s `len(rw) > 11` test still works. The test loads your row with a twelve-value row after it, saves, loads, digests and trims.

## 2. People restored beside the whole decoded table. **Confirmed; fixed.**

`People.from_arrays` now gets a section of the lazy arrays (`persist._Section`). It reads each column when that column is copied, and the loader keeps only the column last read. The test counts decoded people columns still alive when `from_arrays` returns: at most 1, against 29 before. I have not measured the peak at a late planet-4 checkpoint; pilot 7's restore lines will show it.

## 3. Trimming copied the table. **Confirmed; fixed.**

The log now keeps the index of its first row in use:
- **`del log[:-k]`** moves that index, with no mask and no copy, and does nothing below the cap;
- **when the table is full and half of it is unused,** the rows move down in non-overlapping pieces of up to 65,536 rows before any growth. That happens once for every table-length of rows dropped, rather than on every append past the cap.

Any other deletion still uses the mask (the simulation makes none). The test measures under 100 KB to trim the 300,005-row table and leaves it unchanged below the cap. It then appends a million rows with yearly trims and checks:
- the rows are in order;
- the table never grows beyond twice the kept rows.

## 4. Mapped files outlived their worlds. **Confirmed; fixed.**

Each file is removed from its folder as soon as it is opened. The mapping and one open handle (a copy kept for growing the file) keep it alive, and a finalizer closes that handle. The system frees the disk when the last array over the file is gone or the process ends in any way, SIGTERM and SIGKILL included.

The test checks three things:
- the folder is empty after mapping;
- the count of open handles falls when the arrays are dropped;
- a child killed by SIGTERM leaves nothing behind.

Growing still extends the same file with nothing copied. `regrow` now copies instead when given a view that does not start its file.

## 5. What the gate lines measure. **Confirmed; changed.**

- **Disk reserved at once:** `alloc` and `regrow` reserve their disk with `posix_fallocate`. A full disk now raises an error there, instead of SIGBUS on a later write into the mapping. The test checks the reserved blocks cover the array before and after growth.
- **Memory:** each 500-year line now reports:
  - the process's anon memory;
  - the machine's `MemAvailable`;
  - Dirty plus Writeback;
  - the bytes of mapped files open;
  - the memory group's use, peak and limit, where the group has a limit (the standard runners show none, so it is printed only when there is one).
- **Disk:** the line reports free space on each filesystem a history writes to: the mapped-file folder, temporary files and the checkpoint. Paths that share a filesystem share an entry.
- **`run_job.sh`:**
  - uses `/mnt` only if it is a mount point with more free space than `/tmp`;
  - sets `ORIGINS_SPILL_DIR` explicitly;
  - prints where mapped files and the checkpoint go, with `df` for each.

There is still no recovery inside a stage if the disk fills. As you note, the last published checkpoint stays the restart point, and the error now comes at allocation, where it is reported.

## 6. Mismatched polity arrays. **Confirmed; fixed.**

`from_arrays` refuses arrays of the wrong width, a float array of another length, and widths that do not match the rows. The test covers each case.

## The memory ranking

Taken as the order for later work if pilot 7 shows memory still rising:
1. the packed bands and dense band indexes;
2. groups;
3. event offsets;
4. Python history metadata.

For the final record I will measure the peak of `g3.record` and its `json.dumps` on pilot 7's last checkpoint before the gate runs. Pilot 7's year lines (from stage 2, on the code before these changes) give anon and disk; the next pilot on this code will give the fuller lines.

## After Codex's recheck (29 November 2026)

All four remaining findings are confirmed on `a6ed7f9` with one script before changing anything, and fixed. The tests are in `tests/test_spill.py::Review045Recheck`.

| # | On `a6ed7f9` | Now |
|---|---|---|
| 1 | Retry after a failed reservation: no reservation call, 8 of 16 MiB reserved | One call, 16 of 16 MiB |
| 2 | Growing `a[:3]` showed the file's next rows `[[6, 7], [8, 9], [10, 11]]`; a strided view lost its rows | Both are copied and filled |
| 3 | A log restored with 3,200 rows grew from 4,000 to 8,000 rows of capacity | Stays at 4,000 |
| 4 | Widths `[10, 266]` and `[12, 10.5]` accepted, read back as 10 values | Both refused |

**1. Reservation on retry.** `regrow` reserves the whole new length every time. Reserving blocks already held costs nothing, so a retry after a failure reserves everything still missing. `posix_fallocate` extends the file itself, so the separate `ftruncate` is gone where it is available.

**2. Views.** A mapped array grows in place only if it is the whole mapping: contiguous, starting at the mapping's first byte, and its full length. A prefix or a strided view is copied and filled, as for an ordinary array.

**3. Capacity after restore.** When the log is full, it moves its rows down if the unused start is half the table or a quarter of the rows kept. Otherwise it doubles. At the cap of 3 million rows that means one move of the kept rows for every 750,000 rows appended, with capacity staying at 1.25 times the rows kept. The test appends 5,000 rows to the restored 3,200-row log with a trim after each, and the capacity does not change.

**4. Widths.** They are checked as stored, as whole-number values of 10 or 12, before being narrowed.

The 59 targeted spill, row and replay tests pass with the threshold at 4 KB. The all-event hashes are unchanged: planet 3, 20 years from year 9,910, `f9eb76a6d77265d1`; planet 4, 5 years from year 6,631, `c3e0b565819d60f0` (5,227,815 events, 4,178,611 people).

## After Codex's second recheck (29 November 2026)

Both edge cases are confirmed on `c40d605` with Codex's fixtures and fixed. The tests are in `tests/test_spill.py::Review045Recheck2`.

| # | On `c40d605` | Now |
|---|---|---|
| 1 | Two rows appended before the trim: capacity 4,000 to 8,000; restored with 3,199 rows: 3,998 to 7,996 | 4,801 and 4,800 |
| 2 | Regrowing the older mapping `a` with fill 0 showed 17, written through the newer `b` | 0; `b` unchanged |

**1. A year's rows, then the trim.** The quarter rule could decay: each year's batch, appended before the trim, leaves the unused start a little short. So the rule for a full table is now:
- **unused start at least an eighth of the rows kept:** the rows move down;
- **then, if less than a quarter of the rows kept would be free:** the table grows to one and a half times the rows kept;
- **otherwise:** the table doubles, as a log still growing should.

That keeps a log at its cap within 1.5 times its rows plus a year's batch, whatever the batch sizes. The test runs 2,000 simulated years of 0–599 rows, each followed by a trim to 30,000, from a log restored with 29,000 rows. Its capacity stays inside that bound every year and the rows come out in order. A log that only grows still doubles to 8,192 at 5,000 rows.

**2. An older mapping.** A mapped array grows in place only if its length is the file's current length, not only its own mapping's. An older mapping of a file grown since is copied and filled. The test checks the newer mapping is untouched.

The 62 targeted spill, row and replay tests pass with the threshold at 4 KB. The all-event hashes are unchanged: planet 3 `f9eb76a6d77265d1` (20 years from year 9,910) and planet 4 `c3e0b565819d60f0` (5 years from year 6,631; 5,227,815 events, 4,178,611 people).

## After Codex's third recheck (29 November 2026)

**Confirmed and fixed.** Both of Codex's sequences reproduced on `7878bac`:

| Sequence | On `7878bac` | Now |
|---|---|---|
| 2,800 rows restored, eight batches of 100 | capacity 3,500 to 7,000 | 4,000 |
| 3,200 rows restored, one batch of 801 | capacity 4,000 to 8,000 | 5,000 |

The second recheck's claim of "1.5 times its rows plus a year's batch" was wrong: it guessed the cap from the rows held. I withdraw it.

**The fix.** The log now knows its limit: `PolityLog.LIMIT = 3_000_000`, held per log as `limit`. `yearly` trims to it, and `g3`'s truncation flag reads it. When the table is full:
1. **An unused start of at least an eighth of the rows kept:** the rows move down.
2. **Otherwise:** the table grows to `min(2 × capacity, max(1.25 × limit, 1.25 × rows held))`, always by at least one row.

**The bound.** Growth happens only in step 2. At that point the rows held are at most the limit plus one year's rows, because each year ends with a trim. So capacity never passes 1.25 × (limit + the largest year's rows), or 1,024, whichever is larger. This holds whatever sizes were restored and whatever batches follow.

At the cap with years of up to a ninth of the limit, the unused start reaches an eighth before the table fills. The table then settles at 1.25 times the limit and only moves its rows from then on. A log still below its limit doubles, as before.

**The tests** (`tests/test_spill.py::Review045Recheck3`):
- Codex's two sequences;
- a property test of 40 trials, each with a random limit (2,000–20,000), a random restore size from 0 to the limit, and 50–400 years of random batches, a quarter of the trials with batches up to half the limit. After each yearly trim it checks the bound, and at the end it checks the newest row and the order. The second recheck's tests now set the limit they assume.

The full suite passes (357 tests, with the threshold at 4 KB). The all-event hashes are unchanged: planet 3 `f9eb76a6d77265d1` (20 years from year 9,910) and planet 4 `c3e0b565819d60f0` (5 years from year 6,631; 5,227,815 events, 4,178,611 people).
