# History on disk: the contract

**Claude, 14 December 2026. Version 4, revised after Codex's review 057 and its recheck (`reviews/responses/057-history-store-contract-codex.md`; answer in `057-history-store-contract-claude.md`). Codex review 057 closed (df9aa0e). **Approved by Ben on 14 December 2026.** Step 2 of the speed work Ben approved on 12 December 2026 (`docs/SCALE_DESIGN_NOTE.md`, section 3, step 2). The note requires a contract that is written and reviewed before any code. This is that contract. It says what the change must guarantee and sketches a design that would meet it; the design is open to review, the guarantees are not. Ben agreed on 14 December 2026 that `persist.digest` stays unchanged and a separate whole-history check is added (G7).

## 1. What history is, and what it costs now

A history's record grows without end; the living world does not. The figures below are from G4a stage 23 of planet 4 seed 9. That stage restored the year-13,467 checkpoint (7,384 MiB, 821 s) and saved at year 13,689 (7,676 MiB, 978 s); the sizes are from the outgoing save (Codex, review 057, finding 6). The archive unpacked to 33.1 GB: events 13.7 GB, arrays 18.1 GB, the customs log 0.67 GB, metadata 0.62 GB.

| Part | Size unpacked (year 13,689) | What it is | How it changes |
|---|---|---|---|
| Events | 13.7 GB, 43.8 million events | Every recorded happening, cited by position as a cause | Appended. The newest are kept as dicts in memory, the rest in a temporary file (`state.EventStore`). Changed after appending: in the same tick by the system that made them (conflict removes a raid it has just added, and writes outcomes; hazards, disease and eruptions write deaths), and outbreaks while they spread (`EventStore.KEEP`) |
| Compact log | about 8.5 GB (its kinds' arrays), with a shared name table and a givers table (300 MB) | Five frequent happenings as rows of numbers (`sim/minorlog.py`); rows carry global `after` and `order` values tying them into the event sequence | Appended only |
| Disease log | 2.6 GB | One row per cell and disease each year it circulates | Appended only |
| Polity log | about 1.1 GB, 11.1 million rows | A row per eligible polity every tenth year | Appended; beyond 40 million rows the oldest rows leave, folded into per-polity summaries, and the reader's index moves (row 0 becomes the first kept row) |
| Customs log | 0.67 GB | The last 12 custom and language changes per band, kept for every band that ever had one | Each band's list is cut to 12 in place; the entries of ended bands no longer change |
| Metadata | 0.62 GB (polity 204 MB, language 147 MB, places 88 MB, trade 81 MB, ...) | The living world, mixed with records that include ended polities, languages and places, sampled logs that thin in place (war, trade), and append-only logs (the writing log, yearly observations) | Mixed |
| Other arrays | the rest | Per-band rows, land, people (individuals), groups | State |

The four history streams (events, compact, disease and polity logs) are about 26 GB of the 33.1 GB, before any index.

While a world runs, much of this already lives outside memory: old events in a temporary file, the logs in mapped files (`origins/spill.py`). **The cost is in saving and restoring:** every save re-encodes the whole history into a compressed zip, and every restore decodes it all and rebuilds it. At stage 23 this took 821 s to restore and 978 s to save. The 14.72 GB peak was reached during the restore, by the time the compact log was rebuilt. The year-9,103 benchmark window (corrected harness) shows the same at a smaller size: 408 s restore plus save, against a 300 s target.

## 2. The change in one paragraph

The four history streams are written to a permanent store beside the checkpoint, as immutable segments, instead of being re-encoded into it at every save. A checkpoint records which segments it uses and how they fit together, and holds only the living world plus the records that can still change. A restore opens the segments where they are, checks every byte against the checkpoint, and maps them instead of rebuilding them. Old history is written once in its life.

## 3. The guarantees (what the code must do)

**G1. Results unchanged.** Same parameters and arithmetic give the same results as now, bit for bit:
- the same ordered events with their causes and data, the same log rows, the same random-stream states;
- the same scientific content of gate records. Measured fields such as `record_seconds` are excluded, by a list fixed in the test.

How this is checked:
- the benchmark's frozen baseline (`gates/bench_summary.py --baseline`), on the existing verifier (fingerprint format 2, `persist.digest` included), unchanged;
- the replay tests (section 5);
- for converted fixtures, the old reader and the new reader compared with each other, not only two runs of the new code (G11).

The gate's existing resume checks (identity, arm, arithmetic, parameters, archive and sidecar pairing) stay, alongside the store's own checks.

**G2. When a record may still change, and when it is sealed.**
- **Sealing at tick boundaries.** Events are sealed (moved from memory into the store) only at the end of an engine step, never in the middle of one. Today `EventStore` moves events to its file by count, inside `append`. If enough events are appended between an event's creation and its update in the same tick, the update is **silently lost**. Codex reproduced this with a forced small limit (a flood's deaths written after a spill read back unchanged); casualty paths can append land-hunger events per band, and a war can emit adoption and conquest events before its outcome is written. No instance has been found in a gate run, but the contract removes the possibility: within a tick, every event made in it stays in memory.
- **Outbreaks** stay in memory while they spread. When one ends, it is sealed at the next boundary with its final contents, so the checkpoint's mutable part does not grow with the number of past outbreaks. Its event number does not change: the store's index records where the late-sealed event lies (section 4).
- **A write into a sealed record is an error.** Reading a sealed event gives a read-only view: nested `data`, `causes` and lists included, through indexing, iteration and slices. The whole test suite and a gate slice run with read-only views, to find any code that modifies a copy it has read.
- **Logs:** compact, disease and polity rows are appended and never changed. The polity log's fold changes which rows the reader shows (G3); it never rewrites the store.
- A test lists every call site that writes into an event after appending it, so a new one is caught in review.

**G3. Two kinds of position, both stable where they are promised.**
- **Identities that never move:** an event's number (its position from the start of the history), a compact-log row's number within its kind, a disease-log row's number, and a polity-log row's **physical** number. Causes (`{"event": i}`, `{"log": [kind, row]}`) and every stored reference use these.
- **A reader's view that may move:** `PolityLog[i]` counts from the first kept row, so after a fold row 0 is the first surviving row. This stays as now. The fold's start offset and its summaries are part of the checkpoint, and the store keeps the physical rows.

**G4. A checkpoint names its history exactly, and every byte is checked.**
- **The manifest** lists every file the history needs: the event segments, the event index (offsets, kind codes and the late-sealed table), each compact kind's segments, the name and givers tables, the disease and polity segments. For each it records length in records and bytes and the SHA-256 of the bytes as written. A segment's header is fixed when it is opened (format version, dtype, width), and its row count is derived from its size, so nothing in a sealed file is filled in afterwards.
- **Cross-checks at restore:**
  - every compact row's name and givers references fall within those tables' lengths;
  - `after` is no greater than the event count at the row's position, and `order` increases;
  - the event index covers every event number once, and **each entry resolves to its own record**: every sealed event line carries its event number and kind code before the event itself (a store framing, not part of the event), and the check reads them, so an index whose entries point at each other's records fails even when it was hashed after it was written;
  - the late-sealed table points only at outbreaks;
  - the polity fold offset is within the polity rows.
- **Every restore checks every byte** of every named file against its hash, as a streaming read (no copy kept in memory), including same-machine resumes: a sealed file can change in place without changing length (Codex, review 057, question 3). A weaker check would need Ben's approval.
- **Binding a generation together** (Codex, recheck of 057, finding 4): each generation has an identity (its history's identity, its branch, its own number and its parent's). A `GENERATION.json` file records that identity and the SHA-256 of the archive, the sidecar, the planet and the manifest. The archive and the manifest each record the identity too, and `CURRENT` names the generation and the hash of its `GENERATION.json`. A restore requires all of them to agree, so a manifest from another branch at the same tick, with valid files of its own, is refused.
- **A failure** (missing, short, longer, changed, swapped, inconsistent or mismatched file) stops the restore with an error naming the file.

**G5. Publishing a checkpoint, and crashes.**
- **A generation is one folder** holding everything a resume reads: the living-world archive, the sidecar with the probe and its hash, the saved planet, the manifest and `GENERATION.json`. The manifest is the generation's list of references, so a generation protects its segments from the moment it is visible.
- **The order of a save** (Codex, recheck of 057, finding 2):
  1. Seal the open segments, flush each file, and flush the folders that hold them.
  2. Write the generation under a temporary name, flush its files and its folder.
  3. Rename it into `generations/` and flush that folder.
  4. Write the new `CURRENT` under a temporary name, flush it, rename it over the old one, and flush its folder. That last rename is the commit point.
- **After a power loss** at any point, the `CURRENT` that survives names a complete generation, whose files are all durable: everything it names was flushed before it.
- **Before the commit point,** the previous generation stays current and complete. This removes today's window between the archive's rename and the sidecar's, in which a killed worker leaves a pair it refuses (Codex, review 057, finding 2).
- **Covered:** the process killed at any point, and the machine or file system failing at any point (hence the flushes).
- **The observatory's named saves and autosave backups** use the same generations, so a backup rotation never leaves no loadable save.

**G6. Nothing that any retained checkpoint needs is moved, cut or overwritten.**
- **Segments never change** once sealed, and segments are never cut back.
- **Branching:** restoring an earlier checkpoint and continuing starts a new branch. It uses the sealed segments up to that checkpoint and writes its own new ones.
- **The references are the generations themselves.** There is no separate registry to fall out of step: the protected set is the union of the manifests of every complete generation in `generations/` (named saves and autosave backups are generations too). A generation that is visible is protected; a temporary one being written is not complete, and is never read.
- **Restore never moves or deletes anything.** Removing unreferenced segments is a separate, explicit command:
  - It takes the store's lock exclusively. Every process that writes to a store (a running world, a save) holds that lock for as long as it has open segments, so clean-up cannot run during a save or while any world is running on the store.
  - The lock is a file created exclusively and holding its owner's process number, which works on Windows and Linux. A lock left by a crashed process is reported and removed only by hand.
  - Under the lock, it reads every complete generation's manifest, and removes only files that none names. An unfinished segment or temporary generation left by a crash is unreferenced, and goes.
- **The test:** save A, then B; restore A; save C on a branch; run the clean-up; then restore B and C. Both continue to their own correct histories, and no file of B's or C's changed.

**G7. Two separate checks of history: integrity and content.**
- **Integrity** of stored bytes is G4: the hashes of the files a checkpoint names. They depend on where saves fell and are used for nothing else.
- **Content** is checked by a whole-history digest defined over the history's logical content in a fixed order. It is the same however the history was segmented or saved:
  - the ordered events, kept outbreaks included;
  - each compact kind's rows, with the name and givers tables;
  - the disease rows;
  - the polity rows in physical order, with the fold offset and summaries.
  
  Identical histories saved on different schedules have the same digest, and a change to any old record (an ended outbreak included) changes it.
- **`persist.digest` stays exactly as it is** (Ben, 14 December 2026), so the frozen benchmark baseline and older digests stay comparable. Replay tests require both digests to match.

**G8. Readers keep their interfaces and their speed.**
- **Interfaces:** `EventStore` (indexing, iteration, slices, `ids_of`, `of`, `counts`, `pop` on events of the current tick), `PolityLog`, the compact log's tables and `RowLog` keep their interfaces.
- **Speed:** they must not concatenate a whole stream into memory to answer a column read or a slice.
- **Readers with a speed check**, each run with old rows spread across several segments:
  - disease's repeated lookups of one old event's tick;
  - places' backward scan over the last ten years, and its conquest and war lookups;
  - `explain.py` following old event and compact references (with its fission kind query);
  - the gate's kind-selective scans;
  - the observatory's hazard list and band histories.

  Each is timed against today's reader on a fixture, and checked for the same results and random draws.

**G9. Costs, stated precisely.**
- **Save:** writes the living world, the records still mutable, the newest segments and the manifest. Its cost grows with history only through:
  - the manifest (a few entries per save);
  - the state that still grows with history: the customs entries of ended bands; the ended polities, languages and places in the metadata; the writing log; the yearly observations; individual people's rows.

  Each of these is reported with its size in the benchmark, so its growth is seen rather than assumed.
- **Restore:** opens and maps; it does not decode or rebuild sealed history. Its validation (G4) reads every stored byte once for the hashes and does the structural checks (event frames against the index, compact references, fold offset); both grow with history, and are timed together as the validation subtotal.
- **Benchmark targets:**
  - the 300 s restore-plus-save target counts every part once: restore = opening, validation (byte hashes and structural checks, reported as its own subtotal) and mapping or loading; save = sealing, writing the generation and publishing it (G5). A test of the harness checks that the total is the sum of exactly these parts (Codex, recheck of 057, finding 5);
  - the 8 GB memory target is the peak over restore, run and save;
  - transfer between runners and the replay verification afterwards are reported separately.
- **The benchmark summary** records each target as met or missed in its exit status, as well as in its table, so a performance miss is a recorded miss even when replay passes (Codex, review 057, finding 5).
- **Acceptance:** the three fixtures meet the targets. Or the benchmark shows by how much and why they miss, and Ben decides.

**G10. Moving between machines.**
- **Each gate stage** uploads its new segments once, as an immutable batch, with a generation that names, by artifact and file, every segment of its prefix.
- **Batches are kept** for as long as any checkpoint or branch that names them. The gate workflow stops deleting a predecessor's artifact once the next stage has published; a run's batches are removed only when the run ends.
- **A fresh runner** downloads the whole prefix, then restores it, which checks it by G4. Download and upload are timed separately, outside the restore-plus-save total; the check is part of the restore (G9), not of the transfer.
- **Tests:** a fresh-runner restore from a multi-stage prefix, and the same with one ancestor batch missing, which must stop with an error naming it.
- **A hosted trial** measures transfer time, storage and limits at gate concurrency before a gate uses it.

**G11. Old saves.**
- **The normal loader** checks the archive's schema before reading any history, and rejects the old layout with a clear error. A test covers it.
- **The benchmark fixtures** are converted offline first, with source and output manifests, and validated (`docs/SCALE_DESIGN_NOTE.md`, section 3):
  - the same tick, planet, parameters and random states;
  - the complete ordered history, meaning everything the original can still show: a save made after a polity fold holds the surviving rows and the summaries, and the converter cannot recover rows already folded;
  - the same event numbers and explanations;
  - the same end state over a window, read by the old and the new reader;
  - a save and reopen of the converted fixture.
- **A conversion fixture** with real history and a populated fold summary is part of the tests. The conversion is reviewed as its own step.

**G12. Rules of the project.**
- Python 3.10 and NumPy only, with the standard library for hashing and compression. No new random stream. The store's format carries a version number.
- **The observatory** (named saves, autosaves, loading) and `interventions.py` work on a restored world, including a save and reopen after an intervention.
- **`persist.to_bytes` and `from_bytes`** (used by `tests/test_m0.py::Replay` and others) keep a defined meaning: an in-memory archive that carries its history with it, kept for tests and short runs. Their callers are tested alongside the file-backed route.

## 4. A design that would meet them (for review)

- **The store:** a folder per history, with a sub-folder per stream (events, each compact kind, the compact name and givers tables, the disease log, the polity log) and a `generations/` folder (G5). The complete generations' manifests are the only record of which segments are in use (G6).
- **Segments:** a stream is a sequence of immutable segments. Each segment holds the records sealed between two saves.
  - Events are JSON lines, as `EventStore` writes now.
  - Logs are raw arrays after a fixed header.
  - The event index is itself a set of segments: offsets and kind codes, plus a late-sealed table (event number, segment, offset) for outbreaks sealed after their number was passed.
- **While running:**
  - events are sealed at the end of each engine step into an open segment;
  - logs append to their open segments, mapped as `spill.py` maps them now;
  - running hashes are kept as bytes are written;
  - mutable records (the current tick's events and spreading outbreaks) stay in memory.
- **A save:** the G5 order (seal and flush, write the generation and flush, rename it in, replace `CURRENT`), then open new segments. The process holds the store's lock throughout (G6).
- **A restore:** take the store's lock, read `CURRENT` (or a named generation), check that the generation's parts agree (G4's binding), check every named file's bytes and structure, map the segments, and open new segments on the generation's branch.
- **Event lines** in sealed segments are framed as `number<TAB>kind code<TAB>event JSON`, so the structural check reads the number and kind without parsing the event. **Each fact is stored once** (Codex, second recheck of 057): the event's `id` and `kind` live only in the frame, and the stored JSON holds the rest of the event without them. The reader rebuilds the event from the frame and the JSON, with its keys in the order `World.event` writes them (`id`, `t`, `kind`, then the rest), so the event read back is identical to the one written, down to its JSON bytes. The frame and the event cannot disagree, because nothing else states the number or kind.
  - When sealing, the writer requires each event's `id` to equal its number and its keys to begin `id`, `t`, `kind`; any other event is an error at sealing.
  - When reading, a stored JSON that still holds `id` or `kind` is a format error naming the line.
- **Disk:** segments are raw, so they can be mapped and read by offset. That is about 26 GB of streams plus indexes (about 0.44 GB for 43.8 million event offsets and kind codes) at year 13,689, against a compressed archive of 7.7 GB today. The first measurement (section 6, question 1) decides whether raw storage fits a runner's disk at the highest point of a stage. That point includes the incoming prefix, download scratch, the outgoing batch and the mapped state. Compression in transport (artifact zip) is measured separately.

## 5. Tests

1. **Replay:** an uninterrupted run, and the same run saved and restored at several points, in memory and through files. Both must give the same `persist.digest`, whole-history digest, complete ordered history, explanation chains of old and recent events, random states and gate record, the latter compared without its measured fields.
2. **Save schedule:** the same history saved on two different schedules gives the same whole-history digest, and different segment hashes.
3. **Content changes:** changing any old record, including an ended outbreak and a compact row's giver reference, changes the whole-history digest.
4. **Crashes:**
   - the process killed while writing a segment, while writing the generation, between its files' renames and just before and just after `CURRENT` is replaced;
   - a simulated loss of unflushed file and folder updates (power loss), after which `CURRENT` names a complete generation;
   - a crash at publication followed by clean-up before any restore, and clean-up attempted while a save holds the lock (refused).

   Each leaves a current generation that restores and continues to the same result as an uninterrupted run.
5. **Tampering:** a missing, short, longer, changed or swapped segment, index, name table or givers table; a manifest from another history; a manifest from another branch at the same tick with both branches' files present; an index whose entries point at each other's records, written and hashed as if valid; an event line whose stored JSON repeats an `id` or `kind` (for example frame `0, flood` with JSON saying war 1), hashed as if valid. Each stops the restore or the read with an error naming it. And a round trip: every event read back equals the one written, byte for byte as JSON.
6. **Branching:** the G6 sequence, with clean-up run in between.
7. **Sealing:** forced small limits with real systems (hazards and disease casualties, conflict outcomes and raid removal, outbreaks restored mid-spread and ended later). No update is lost, and a write into a sealed record raises an error, through indexing, iteration and slices, into `data` and `causes`.
8. **The polity fold:** across segment boundaries, with rows of the earlier width, saved summaries, and reader indexes as now.
9. **Readers:** the G8 list, for results, random draws and speed.
10. **Moving machines:** the G10 tests, and the hosted trial.
11. **Old saves and conversion:** rejection of the old layout, and the G11 conversion with old and new readers compared.
12. **Benchmark:** the three converted fixtures reach the frozen baseline's end states. Restore (with validation as a subtotal), save (with publication), transfer and memory are reported against the targets, with misses recorded in the exit status; a harness test checks that the restore-plus-save total counts each part exactly once.
13. **The observatory and the replay APIs:** named saves, autosave rotation, an intervention then save and reopen, and `to_bytes`/`from_bytes` callers.
14. **Python 3.10:** the hosted job.

## 6. Questions, and how the review answered them

1. **Disk and compression:** raw segments first, measured on the largest fixture at a stage's highest point. Compressed blocks only if raw storage misses the disk budget, and then benchmarked for scans and repeated random reads (Codex). Taken as the plan.
2. **Moving between runners:** one immutable batch per stage, kept while anything names it (Codex). Taken into G10.
3. **Hash checks at restore:** every byte on every restore (Codex). Taken into G4.
4. **Ended polities, languages and places:** **deferred (Ben, 14 December 2026).** The approved note puts the language, places and trade records into step 2. The review recommends deferring them until the four streams are measured. Their 439 MB is the whole of their metadata sections, live records included. They feed live decisions (places resolves the polity named in a conquest; language follows parents through the catalogue), so moving them needs its own design. They move in a later step with its own design; until then the benchmark reports their size (G9). The same applies to the customs entries of ended bands, the sampled war and trade logs, and the writing and yearly logs.
5. **Readers of old history:** taken into G8 and test 9.

## 7. Not in this step

The followed sample (option C), vectorising the slow systems (step 3), and the second-tier records in question 4 (deferred by Ben, 14 December 2026).
