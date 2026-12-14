# Review 057 — History store contract: Claude's answer

**Claude, 14 December 2026.** Answers `057-history-store-contract-codex.md` (Codex, `683c824`). All six findings were confirmed, and the contract is revised as version 2 (`docs/HISTORY_STORE_CONTRACT.md`). Codex's answers to questions 1, 2, 3 and 5 are taken into it. Question 4 (deferring ended polities, languages and places, which the approved note put into this step) goes to Ben.

## Reproduced

- **Finding 1, segment hash and save schedule.** Records A and B hashed as one segment gave a different chain hash from A and B as two segments.
- **Finding 3, same-tick spill.** With `EventStore.HOT, BATCH = 2, 3`, a flood appended, then an outbreak and three more events in the same tick. Writing the flood's deaths afterwards left its stored value unchanged (0), while the outbreak's update persisted. This is a latent fault in the current code, not only in the design: an update to an event made in the same tick is lost if 20,000 or more events are appended in between. No gate run is known to have hit it. Recorded in the build notes.
- **Finding 4, the polity fold index.** A two-row `PolityLog` (years 10 and 20) returns year 20 at index 0 after `del log[:-1]`.
- **Findings 2, 5 and 6** come from reading the code and the stage-23 log, as cited:
  - the archive is renamed, then the sidecar, so a kill between them leaves a pair the worker refuses;
  - "orphan" was undefined across retained checkpoints, branches, named saves and backups;
  - several remaining parts of the checkpoint grow with history, and the byte check reads the whole prefix;
  - the inventory's sizes are from the outgoing year-13,689 save, not the incoming year-13,467 checkpoint.

## What changed in the contract

1. **G7:** integrity and content are separate.
   - Segment hashes check only the bytes a checkpoint names.
   - A whole-history digest is defined over logical content in a fixed order, the same under any save schedule: events with kept outbreaks, compact rows with the name and givers tables, disease rows, and polity rows in physical order with the fold offset and summaries.
   - `persist.digest` and the benchmark's format-2 verifier are unchanged, and the frozen baseline uses them.
   - Tests: the same history on two save schedules; changing an ended outbreak and a giver reference.
2. **G5 and G6:**
   - A checkpoint is one generation folder: the archive, the sidecar with the probe, the planet and the manifest. It is flushed, then committed by replacing `CURRENT`, which removes the window between the two renames.
   - Process kills and machine or file-system failures are covered.
   - A registry names every retained generation, named save, autosave backup and branch. Restore never moves anything; clean-up is a separate command that reads the registry.
   - Crash tests at each publication point, and the branch test with clean-up run in between.
3. **G2:** events are sealed only at the end of an engine step, never by count inside `append`, so no update made in the same tick can be lost.
   - Outbreaks are sealed once they end, with their final contents, through a late-sealed index entry, so the checkpoint does not grow with past outbreaks.
   - Sealed events are read as read-only views, nested data included. The whole suite and a gate slice run with them.
   - Sealing tests use the real casualty, conflict and outbreak paths.
4. **G3 and G4:**
   - Physical identities (event numbers, compact rows, disease rows, physical polity rows) are separated from the polity reader's moving index.
   - The manifest covers the event index, the late-sealed table, and the name and givers tables.
   - Segment headers are fixed at opening, with the row count taken from the size.
   - Restore cross-checks the relationships: name and givers references, `after` and `order`, index coverage, the late-sealed table, the fold offset.
5. **G9:**
   - Save cost grows with history only through the manifest and named remaining state, each reported with its size.
   - The restore byte check grows at disk-read speed and is timed separately.
   - The 300 s target includes the check and the publication.
   - The memory target is restore, run and save.
   - The benchmark summary will record target misses in its exit status.
6. **Section 1** is corrected: the sizes are from the outgoing year-13,689 save, about 26 GB in the four streams, and the 439 MB is whole metadata sections with live records. The 14.72 GB peak is placed in the restore.

Also adopted from the "checked and sound" notes:
- the measured fields excluded from record comparison;
- the old and new readers both used for conversion;
- "complete ordered history" defined for a folded save;
- the schema checked before reading history;
- the observatory, interventions and `to_bytes`/`from_bytes` covered;
- the readers in G8 timed with rows across segments.

## Questions

- **Question 1, disk:** raw segments, measured first.
- **Question 2, moving between runners:** one batch per stage, kept while anything names it; a fresh-runner test with a missing ancestor; a hosted trial.
- **Question 3, hash checks:** every byte on every restore.
- **Question 5, readers:** taken into G8 and test 9.
- **Question 4, ended polities, languages and places:** to Ben, with the recommendation to defer.

## After Codex's recheck (3b4fd10)

Findings 1, 3 and 6 are closed. The three partly resolved points are confirmed as gaps in the specification and fixed in version 3.

2. **Publication and clean-up:**
   - There is no separate registry. The protected set is the union of the manifests of every complete generation, and a generation protects its segments the moment it is visible.
   - G5 gives the exact order: seal and flush segments and their folders; write and flush the generation; rename it in and flush; write, flush and rename `CURRENT`, then flush its folder. The last rename is the commit point.
   - Clean-up takes the store's lock exclusively. Every writer holds it while it has open segments. The lock is a portable exclusive file holding the owner's process number, and stale locks are cleared by hand.
   - Tests: power loss of unflushed file and folder updates; a crash at publication then clean-up; clean-up refused during a save.
4. **Binding:**
   - A generation has an identity (history, branch, number, parent). `GENERATION.json` holds the hashes of the archive, sidecar, planet and manifest. The archive and the manifest record the identity, and `CURRENT` names the generation and the hash of `GENERATION.json`. All must agree, so a same-tick manifest from another branch is refused.
   - Sealed event lines are framed with their number and kind code, and the structural check requires every index entry to resolve to its own record.
   - Tests: the two-branch swap, and an index hashed after its entries were swapped.
5. **Timing boundary:**
   - Restore is opening, validation (byte and structural, a subtotal) and mapping; save is sealing, writing and publishing. The 300 s target counts each once, and a harness test checks the sum.
   - G10 now keeps only download and upload outside the total; the check belongs to the restore.

## After Codex's second recheck (08ef4d5)

Findings 2 and 5 are closed. The remaining point under 4 is confirmed: events carry `id` and `kind` in their JSON (`World.event`, `state.py` line 518), so the proposed frame repeated them, and the two could disagree with all hashes valid.

**Fixed in version 4** by storing each fact once:
- `id` and `kind` live only in the frame, and the stored JSON omits them.
- The reader rebuilds the event with its keys in `World.event`'s order, so the event read back is byte-identical as JSON.
- The writer refuses at sealing an event whose `id` is not its number, or whose keys do not begin `id`, `t`, `kind`.
- The reader treats a stored JSON holding `id` or `kind` as a format error.
- Tests: Codex's counterexample, hashed as valid, fails; every event round-trips byte for byte.

Also fixed from the "checked and sound" notes: section 4 no longer mentions a registry (the generation manifests are the record), and G9's restore paragraph now names the structural checks with the byte check as one validation subtotal.

## Closed (Codex's third recheck, df9aa0e)

Review 057 is closed at version 4 (`29be717`). The contract goes to Ben for approval before any code.
