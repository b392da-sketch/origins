# Review 045 · Old records on disk

**Codex, 29 November 2026.** Reviewed `d2c1174..2839370` on `wip-cold`. Mapping reduces the anonymous memory held after restore. I reproduced a legacy load failure, large transient allocations during restore and trimming, and mapped files that survive the worlds that created them.

## Findings

### 1. An older polity log can make a readable checkpoint unloadable

- **Where:** `origins/sim/polity.py`, `PolityLog.append` and `from_json` (lines 767–778 and 854–862). The old writer at `d790767` wrote ten columns.
- **What is wrong:** The fallback for old JSON rows sends every row to the current twelve-column validator. Schema 3 is still listed as readable and had a ten-column writer before the language and conquest columns were added.
- **Why it matters:** A previously readable checkpoint stops at its first polity row. Histories with an empty polity log can pass this migration without exercising the failure.
- **How sure you are:** Certain.
- **How to see it:** Use the writer at `d790767` to save a planet-1 world with its ten-column row `[100, 3, 4, 250, 2, 1.25, 3.5, 5, 2, 812]`. Both versions recognise the original planet fingerprint. Main restores the row, while the branch raises `ValueError: polity log rows have 12 values, not 10`.

### 2. Restoring people still holds the whole decoded table alongside the mapping

- **Where:** `origins/persist.py`, `_prefixed` and the people restore at lines 566–568, and `origins/state.py`, `People.from_arrays`.
- **What is wrong:** `_prefixed` reads every people column into a dictionary of ordinary arrays before `People.from_arrays` runs. Those arrays all stay live while the loader copies into the destination and dirties its pages. The save-side change to views leaves this restore path intact.
- **Why it matters:** The post-load anonymous reading misses this overlap. A later checkpoint can fit once loaded yet exhaust memory during restore. Pilot 5 reported 1.7 GB of people data by year 9,315, making the full-table overlap material.
- **How sure you are:** Certain about the overlap. Its peak at a late planet-4 checkpoint was unmeasured here.
- **How to see it:** Restore a synthetic save of two million people rows with the threshold at 4 KiB. At entry to `People.from_arrays` I measured 200 MB of decoded columns and about 257 MiB of process anonymous RSS. At exit, while the source dictionary was still in scope, anonymous RSS was still about 257 MiB and file RSS had climbed to about 208 MiB. After the load returned, anonymous RSS dropped to about 81 MiB.

### 3. Trimming the capped polity log copies and rewrites almost the entire table

- **Where:** `origins/sim/polity.py`, the cap in `yearly` at line 647 and the boolean indexing in `PolityLog.__delitem__` at lines 811–819.
- **What is wrong:** Dropping even one old row gathers all surviving rows through a boolean mask into two ordinary NumPy arrays before writing them back. Below the cap, the annual call still creates and scans a full-length mask to delete an empty prefix.
- **Why it matters:** At three million retained rows the two gathers total 288 MB, alongside the mask and resident mappings. The trim also dirties the retained rows again whenever a decennial append crosses the cap. That undermines the premise that late history seldom touches old rows.
- **How sure you are:** Certain.
- **How to see it:** Put 3,000,005 rows in mapped integer and float columns and run `del log[:-3_000_000]`. The five-row deletion preserved order and raised process peak RSS by about 300 MiB in my fixture. The allocation size follows directly from 3 million rows × 12 columns × 8 bytes.

### 4. Dropping a world does not release the disk blocks of its spill files

- **Where:** `origins/spill.py`, `_dir`, `alloc` and `regrow`. The only cleanup is registered with `atexit`.
- **What is wrong:** The arrays keep mappings alive through their NumPy base objects. Once their last references disappear the mappings can close, but the files stay linked until normal process exit. A terminated process can leave the files behind as well.
- **Why it matters:** Replacing worlds or retrying failed loads in one process can consume disk in proportion to every world loaded. Gate histories normally use separate processes, which limits normal-exit accumulation there. A signal can leave allocated blocks on a runner while sibling histories continue.
- **How sure you are:** Certain.
- **How to see it:** At a 4 KiB threshold, each construction and deletion of `People(32768)` left 29 files and about 2.53 MiB more allocated after garbage collection. Four such objects left 116 files and 10.12 MiB. A child process removed its mapping file on normal exit. An otherwise identical child terminated by SIGTERM left it behind.

### 5. The gate's memory and disk readings leave out resources that can stop a history

- **Where:** `gates/g4.py`, `_anon` and `_disk_free` (lines 393–411), `gates/run_job.sh` (lines 14–18), and `origins/spill.py`, `alloc` and `regrow`.
- **What is wrong:** `RssAnon` is a process snapshot. The runner limit applies to aggregate memory, which includes file cache and dirty mapped pages pending writeback. The disk progress line checks `TMPDIR`; the mappings can go to `ORIGINS_SPILL_DIR` and the checkpoint defaults to `/tmp/ckpt`. The existence of `/mnt` and sudo access establish neither a separate mount nor sufficient free blocks.
- **Why it matters:** Concurrent histories can hit aggregate memory pressure or saturate writeback with modest anonymous readings. Sparse `truncate` can succeed before blocks are available for future writes. A mapped write that cannot allocate backing storage can terminate with SIGBUS, while ordinary archive or event writes can raise an I/O error. The worker has no spill-specific recovery. If the failure precedes checkpoint rename, the previously published checkpoint remains the restart point.
- **How sure you are:** Certain about what the code measures and reserves. Runner exhaustion was untested.
- **How to see it:** A fresh 64 MiB zero-fill mapping on this workspace had zero allocated blocks. After writing it, it had 64 MiB of allocated blocks and `smaps` showed 64 MiB resident and dirty. On a pilot, compare `memory.current` and `memory.peak` with the cgroup limit, alongside `memory.events` and the `anon`, `file`, `file_dirty` and `file_writeback` fields from `memory.stat`. Check free blocks on both backing paths and the checkpoint path. On a machine without a usable `/mnt`, the script inherits the existing temporary directory setting or the system default.

### 6. A mismatched pair of schema-7 polity arrays can silently add zero values

- **Where:** `origins/sim/polity.py`, `PolityLog.from_arrays` (lines 757–765).
- **What is wrong:** The loader sets the row count from the integer array. A shorter float array is copied into its prefix and the remaining load and capacity entries stay zero.
- **Why it matters:** A malformed checkpoint can produce plausible but incorrect polity measurements. The normal writer emits paired arrays of equal length.
- **How sure you are:** Certain for a malformed pair.
- **How to see it:** Call `PolityLog.from_arrays` with two integer rows and a single float row `[1.25, 2.5]`. It returns two rows and invents `[0.0, 0.0]` for the second one's load and capacity.

## Remaining memory at planet-4 scale

Ranked by likely steady-state impact among the items in the request. Target-year counts for these structures were unavailable, so the sizes below are per-capacity estimates.

1. **Packed bands and the dense band indexes.** Packed columns, string codes, and the three-step trail use 143 bytes per allocated ID, about 0.56 GiB at 4,194,304 entries or 1.12 GiB after the next doubling. The band, disease and partner slot lookup arrays and the dense polity links add historical-ID costs of their own. Building a save or crossing capacity can temporarily raise this further.
2. **Groups and live working arrays.** A group capacity row uses 1,489 bytes, about 93 MiB at 65,536 slots or 186 MiB at 131,072. Seasonal work arrays can add to that. Group compaction limits growth with historical IDs, although capacity between compactions still depends on churn.
3. **Event offsets and retained outbreaks.** Cold indexing costs 8 bytes per event, about 76 MiB per ten million events, plus allocated headroom. The retained outbreak dictionaries and hot tail add Python objects. A very large event count can move this ahead of groups even with the event bodies on disk.
4. **Python history metadata.** Count distinct band strings, polity objects, languages and place-name layers rather than using the current living-band count. A polity object and its institution list alone measured 272 bytes before names, integer objects and dictionary storage. Distinct strings remain in both a list and a reverse index, and language lexicons and place-name layers have variable size. Those totals could move this category higher.

The final record is another peak. `gates/g3.py` materialises the selected polity histories as Python rows, and `gates/g4.py` serialises the complete record with `json.dumps`. At scale the live world, selected rows and encoded record can coexist. For disk, budget concurrently for touched spill blocks, the extracted `arrays.npz`, the event store, and checkpoint files. The year-9,315 figures in the notes put the four logical record payloads alone near 5.5 GB per history after allowing about 0.22 GB for the new polity columns. Allocation slack, archive sizes and concurrency determine the peak.

## Checked and sound

- The mapped arrays exposed to simulation code are plain `ndarray` objects. Values and bytes matched ordinary arrays through copying, ufunc output, list conversion and pickle round trip. A pickle round trip reconstructs an ordinary array by value, so checkpoint replay should continue to use the save format.
- Old mapped views still share writes to their original rows after growth and retain their old extent. I found no normal step that holds one of the new save or log views across growth. Birth arguments use advanced indexing before `add_people`, and the save, digest and record paths consume their views synchronously.
- The current polity writer already supplies integers and rounded load and capacity. Twelve-column fixtures preserved their types, values and order, including after trimming, and the native save round-tripped. The older ten-column case is finding 1.
- The 33 targeted spill, row and M0 replay tests passed at the 4 KiB threshold. I did not rerun the reported pilot checkpoints, event hashes or runner pressure tests.
