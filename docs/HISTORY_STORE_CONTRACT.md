# History on disk: the contract

**Claude, 14 December 2026. Draft for Codex's review (request 057) and Ben's approval.** Step 2 of the speed work Ben approved on 12 December 2026 (`docs/SCALE_DESIGN_NOTE.md`, section 3, step 2). The note requires a contract that is written and reviewed before any code. This is that contract. It says what the change must guarantee and sketches a design that would meet it; the design is open to Codex's review, the guarantees are not.

## 1. What history is, and what it costs now

A history's record grows without end; the living world does not. The checkpoint of planet 4 seed 9 at year 13,467 (G4a stage 23 log) unpacked to about 33 GB:

| Part | Size unpacked | What it is | How it changes |
|---|---|---|---|
| Events (`events.jsonl`) | 13.7 GB, 43.8 million events | Every recorded happening, cited by position as a cause | Appended. The newest are kept in memory as dicts (20,000 to 50,000), the rest in a temporary file (`state.EventStore`). Changed only in the step that made them (conflict removes a raid it has just added; hazards, disease and conflict write deaths and outcomes into events they have just made), except outbreaks, which stay in memory for good because they are updated while they spread (`EventStore.KEEP`) |
| Compact log (`minor_*` arrays) | about 8 GB | Five frequent happenings as rows of numbers (`sim/minorlog.py`) | Appended only; "every row is kept" |
| Disease log (`dz_log`) | 2.6 GB | One row per cell and disease each year it circulates | Appended only |
| Polity log (`polity_log_*`) | about 1.1 GB, 11.1 million rows | One row per polity per year | Appended; beyond 40 million rows the oldest rows are folded into per-polity summaries (a guard no gate history has reached) |
| Customs log (`custom_log.jsonl`) | 0.7 GB | The last 12 custom and language changes per band | **Not history**: each band's list is cut to 12. It is state, and stays in the checkpoint |
| Metadata (`meta.json`) | 0.6 GB | The living world, plus polities, languages and places that include ended ones | State; it grows slowly with ended polities and languages (second tier, section 7) |
| Other arrays | the rest of 18.1 GB | Per-band rows, land, people, groups | State |

While a world runs, the history mostly lives outside memory already: old events in a temporary file, the logs in mapped files (`origins/spill.py`). **The cost is in saving and restoring**:
- every save re-encodes the whole history (all events as JSON lines, all logs into a compressed zip);
- every restore decodes it all and holds much of it in memory before mapping it back out.

At year 13,467 that took 12–18 minutes to restore and 12–22 to save, and it set the 14.7–15.4 GB peaks. The year-9,103 benchmark window (corrected harness) shows the same pattern at a smaller size: 408 s restore plus save, against a 300 s target.

## 2. The change in one paragraph

The history files a running world already writes become **its permanent store**, kept beside the checkpoint instead of being re-encoded into it. A save records how long each history file was and a hash of its contents, and writes only the living world plus the few records that can still change. A restore opens the history files where they are, without reading them into memory, and checks them against what the checkpoint recorded. Old history is written once in its life.

## 3. The guarantees (what the code must do)

**G1. Results unchanged.** For every world, the simulation's results are bit-for-bit what they are now: same events, logs, random draws, records and gate results. The store is a change to where bytes live, not to what is computed. Checked by the benchmark's frozen baseline (`gates/bench_summary.py --baseline`) from the three fixtures, on logical fingerprints (section 5), and by the replay tests.

**G2. What may change after it is written, and how.**
- **Events:** only events still in memory (the hot tail and the kept outbreak events) may be changed or removed. Today a write into an event already on disk is **silently lost**: reading it returns a fresh copy. No current code does that (each change found targets an event made in the same step, or an outbreak). The store makes it an error, so a future change cannot lose a write unseen. The hot tail and kept events are saved with the checkpoint, as today.
- **Compact, disease and polity logs:** rows are appended and never changed.
- **The polity log's fold:** the store treats a fold as a new start offset over unchanged files (the rows stay on disk; the log reads from the offset), recorded in the checkpoint. It never rewrites history files.
- A test lists every place that writes into an event after appending it, so a new one is caught in review.

**G3. Positions never move.** An event's number and a log row's number are its position from the start of the history, as now. Causes (`{"event": i}`, `{"log": [kind, row]}`) and every reader rely on this.

**G4. A checkpoint names its history exactly.**
- For each history file, the checkpoint records the segments it uses (section 4), each with its length in records and bytes and its SHA-256.
- A restore checks that each named segment exists with that length, and checks its hash by reading it once as a stream (no copy kept in memory).
- A checkpoint paired with the wrong history, a truncated segment or a changed byte stops the restore with an error naming the segment.

**G5. Order of writing, and crashes.**
- A save first finishes and hashes the new history segment (flushed to disk), then writes the checkpoint that names it.
- A crash before the checkpoint is written leaves the previous checkpoint valid: the unfinished segment is named by no checkpoint and is ignored, and moved aside (not deleted) on the next start.
- A crash while writing the checkpoint leaves the previous checkpoint, as the worker's write-then-rename already guarantees.

**G6. History is never cut back or overwritten.**
- A sealed segment (one named by a checkpoint) is never changed again.
- Restoring an earlier checkpoint and continuing starts a **new branch**: it uses the sealed segments up to that checkpoint and writes its own new segments. It never shortens or writes into segments a later checkpoint uses.
- Both the original line and the branch stay restorable (Codex, recheck of 054, finding 2).

**G7. The digest.** `persist.digest` stays exactly as it is, so digests from before and after the change can be compared and the benchmark baseline stays valid. Its blind spot (it hashes only the event count, the last event and the recent window) is closed by a separate whole-history digest: the hash chain of the store's segments, plus the hot tail. Replay tests and the benchmark require both to match.
- **This differs from the note**, which said the digest would gain the running hashes. Changing the digest itself would make every older digest incomparable. **Ben agreed on 14 December 2026.**

**G8. Readers unchanged.** `EventStore` (indexing, iteration, `ids_of`, `of`, `counts`, `pop` on the hot tail), `PolityLog`, the compact log's tables and the disease log's `RowLog` keep their interfaces. `explain.py`, the gates' reports and the observatory read through them as now.

**G9. Memory and time.**
- A restore does not read sealed history into memory; it opens and maps it.
- A save writes only the living world, the hot tail and the newest history segment, so its cost does not grow with the length of the history.
- Hash checking at restore is a streaming read, timed and reported separately in the benchmark.
- **Acceptance:** the benchmark's three fixtures meet the restore-plus-save and memory targets. Or, if a target is missed, the benchmark shows why, and Ben decides.

**G10. Moving between machines.**
- A gate stage on another runner must receive the checkpoint and every segment it names, checked by G4 on arrival.
- The time to move them is reported separately from restore and save (it is the workflow's, not the process's).
- The design must state whether each stage moves the whole store or only its new segments (section 6, question 2).

**G11. Old saves.**
- Saves of the old layout are retired from the normal loader, with a clear error.
- The benchmark fixtures are converted offline first, validated as `docs/SCALE_DESIGN_NOTE.md` section 3 requires (Codex review 056): same tick, planet, parameters, random states, complete ordered history, event numbers and explanations, and the same end state over a window.
- The conversion is reviewed as its own step.

**G12. Rules of the project.** Python 3.10 and NumPy only; standard library for hashing and compression. No new random stream. The store's format carries a version number. The observatory and `interventions.py` keep working on a restored world.

## 4. A design that would meet them (for review)

- **The store:** a folder per history beside its checkpoint, with one sub-folder per history file (events, each compact-log kind, the disease log, the polity log, the shared name table the compact log uses).
- **Segments:** each history file is a sequence of segments, one per save: the records appended between two saves.
  - Events stay as JSON lines (the format `EventStore` writes now), with an index of byte offsets and a kind code per event (already kept in memory today).
  - Logs are raw arrays with a small header: dtype, width, rows.
- **Writing:** while a world runs, appends go to the open segment, as the temporary file and mapped files take them now. A running SHA-256 is updated as bytes are written.
- **At a save:**
  1. The open segment is flushed and sealed (its hash recorded).
  2. The checkpoint (living world, hot tail, kept events, fold offsets, and the manifest of sealed segments) is written to a temporary name and renamed.
  3. A new open segment is started.
- **At a restore:** the manifest is read, the segments are checked (G4) and mapped, and appends go to a new segment. Continuing from an earlier checkpoint simply starts the new segment after that checkpoint's last sealed one, under a branch name, so later segments are untouched (G6).
- **Size on disk:** segments are stored uncompressed so they can be mapped and read by offset. That is about 33 GB at year 13,467 against 7.7 GB compressed today, which matters for the runner's disk and for moving between runners (section 6, questions 1 and 2).
- **The checkpoint archive** keeps today's zip for the living world, without `events.jsonl` and the history arrays.

## 5. Tests

1. **Replay:** an uninterrupted run against the same run saved and restored at several points (in memory and through files) gives the same `persist.digest`, the same whole-history digest, the same complete ordered history, the same explanation chains of old and recent events, and the same gate record.
2. **Crash:** a crash after the segment is sealed but before the checkpoint is written; a crash halfway through a segment; in each, the previous checkpoint restores and continues to the same result as an uninterrupted run.
3. **Tampering:** a missing, short, longer or changed segment, and a checkpoint paired with another history's store: each stops the restore with an error naming it.
4. **Branching:** restore an earlier checkpoint, continue on a branch, then restore the later checkpoint of the original line. Both continue to their own correct histories, and no segment of the original line changes (byte hashes before and after).
5. **Writes into stored events:** a write into an event already on disk raises an error; writes into the hot tail and into kept outbreak events work as now.
6. **The fold:** a polity log forced past a small limit (as the existing tests force it) folds by offset, with the same summaries and readers as now, and no history file rewritten.
7. **Benchmark:** the three fixtures (converted, G11) reach the frozen baseline's end states through the new code, and their restore, save and memory figures are reported against the target.
8. **Older Python:** the suite passes on Python 3.10 (the hosted 3.10 job).

## 6. Questions for the review

1. **Disk.** Uncompressed segments are about 4× today's checkpoint (about 33 GB at year 13,467). At year 13,500 the gate's runner reported 53 GB free for the checkpoint and mapped files, after holding a 7.7 GB checkpoint. That is enough for one copy of the store, but not for a downloaded compressed copy plus an unpacked one. Should sealed segments be compressed in blocks with stdlib `zlib`, keeping reads by offset possible at some cost per read? Or kept raw?
2. **Moving between runners.** Today each stage downloads one checkpoint artifact and the workflow deletes the previous one. With a store, a stage could:
   - upload only its new segments, keeping earlier stages' segment artifacts until the run ends (smaller uploads, many downloads); or
   - upload the whole store each time (simple, large).
   
   Which fits GitHub's artifact limits and times better?
3. **Hash checking at restore.** A full streaming check of about 33 GB costs perhaps 30–60 s. Is that the right default for every restore, or only when segments arrive from another machine? A same-machine restore would then check sizes and the newest segment only.
4. **Second tier.** Ended polities, languages and places in `meta.json` (about 440 MB at year 13,467) also grow with history. Should they move into the store in this step or a later one?
5. **Anything in the simulation that reads old history** in a way the store would slow down: places reads recent events, and disease reads one event's tick.

## 7. Not in this step

The followed sample (option C), vectorising the slow systems (step 3), and moving ended polities, languages and places out of the metadata, unless the review says question 4 belongs here.
