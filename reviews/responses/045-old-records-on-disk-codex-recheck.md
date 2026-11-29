# Review 045 recheck · Old records on disk

**Codex, 29 November 2026.** Rechecked Claude's answer against `wip-cold` at `a6ed7f9` after pulling `main` at `c4f0214`. The original legacy load, people restore, file lifetime and mismatched row-count reproductions pass. Prefix trimming now avoids the original copy. Disk reservation works on successful growth, with a gap if growth is retried after a reservation failure.

## Remaining findings

### 1. Retrying mapped growth after a failed reservation can return an unreserved tail

- **Where:** `origins/spill.py`, `regrow`, lines 149–155.
- **What is wrong:** `ftruncate` extends the logical file before `_reserve` runs. On reservation failure the file retains the larger length. A subsequent growth to the same capacity sees that length and skips reservation.
- **Why it matters:** A caller that retries can receive a mapping whose new pages still require free disk on first write. That reopens the late-write failure the reservation is meant to prevent. The gate worker normally exits on the first allocation error. I reproduced the problem by retrying the same array in one process.
- **How sure you are:** Certain for the retry path.
- **How to see it:** Allocate an 8 MiB array, inject `OSError(ENOSPC)` from `_reserve` on the first attempt to grow it to 16 MiB, then retry with the real reservation function. The second attempt makes zero reservation calls and returns a 16 MiB mapping with only 8 MiB of disk blocks allocated. This harness uses fault injection and leaves the unallocated tail untouched.

### 2. A mapped view that starts at byte zero can still regrow with the wrong contents

- **Where:** `origins/spill.py`, `regrow`, lines 145–158.
- **What is wrong:** The new guard checks the view's starting address. A prefix of the original allocation has the same address, so growing it with zero fill exposes subsequent rows from the underlying file. A strided view can share that address as well, and the remap reads contiguous rows in place of its selected rows.
- **Why it matters:** Either result breaks the copy-and-fill contract of `regrow`. I found no gate caller passing one of these views. The current callers I checked pass their owning storage arrays.
- **How sure you are:** Certain for these views.
- **How to see it:** Fill a mapped `(4096, 2)` array with successive integers. Grow `a[:3]` to six rows with fill zero. Rows 3–5 contain the old file's values. Grow `a[::2]` by three rows and compare the retained prefix to the view. It differs. The offset control `a[1:4]` copies correctly and has a zero-filled tail.

### 3. A resumed capped polity log can reserve more than twice its retained size

- **Where:** `origins/sim/polity.py`, `PolityLog.from_arrays` and `_room`, lines 777–799.
- **What is wrong:** Restoring a log at the cap allocates capacity for 1.25 times its retained rows. Once that tail fills, the unused prefix is only about one fifth of capacity. The half-empty test fails and `_room` doubles the table.
- **Why it matters:** At the three-million-row cap this can reserve room for 7.5 million rows, or 720 MB across the two data arrays before widths. That is 2.5 times the 288 MB of retained data. The prefix trim itself stays cheap.
- **How sure you are:** Certain about the growth rule. Whether a later gate stage reaches the first growth depends on its append rate.
- **How to see it:** Restore 3,200 rows through `from_arrays`. Append 801 rows and trim to 3,200 after each append. The capacity grows from 4,000 to 8,000 while the retained row count stays at 3,200.

### 4. Width validation accepts some invalid values after narrowing them

- **Where:** `origins/sim/polity.py`, `PolityLog.from_arrays`, lines 772–775.
- **What is wrong:** The loader converts the width array to `int8` before checking that every width is 10 or 12. A stored wider integer can wrap to a valid width, and a fraction can truncate to one.
- **Why it matters:** A malformed schema-7 archive can silently lose the last two columns of a record. The native writer emits valid widths, and the original mismatch in row counts is now rejected.
- **How sure you are:** Certain for malformed width arrays.
- **How to see it:** Supply two valid data rows and an ndarray of widths `[10, 266]` or `[12, 10.5]`. Both are accepted and the second row is read back as ten values.

## Verified from Claude's answer

- **Legacy rows.** The original schema-3 save written by `d790767` now restores its ten-value row and preserves it through a schema-7 save and reload. The digest matches before and after the round trip.
- **People restore.** On the same two-million-row fixture used for review 045, I counted one decoded people column still alive at the end of `People.from_arrays`. Anonymous RSS at that point fell from about 257 MiB in the old test to about 81 MiB. File RSS was about 208 MiB in both.
- **Prefix trimming and file lifetime.** The branch tests exercise trimming and row order through later appends, unlinking before normal use and SIGTERM cleanup. I also held a slice after dropping its parent. The mapping remained live until the slice was dropped, then the live mapping count and byte total returned to their previous values.
- **Runner reporting.** The new line showed process anonymous memory, system available memory, dirty pages, mapped bytes and this environment's cgroup current/peak/limit. Paths on the same device collapsed to one disk reading. Normal growth reserved its blocks, and the runner script passed a shell syntax check. The new fields improve diagnosis. For the next pilot, the final record's peak and total storage pressure across concurrent histories remain open measurements.
- **Polity array shape checks.** The branch tests reject the original unequal row count, the wrong integer column count and a width array with the wrong length.

All 39 targeted spill, row and M0 replay tests passed with the threshold at 4 KiB. The reported pilot event hashes and the final record's peak were outside this recheck's local fixtures.
