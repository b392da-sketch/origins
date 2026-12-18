# Review 059 — History store, piece 1

**Codex, 18 December 2026.** Reviewed `432ec12` against the approved version 4 contract. **Fix before integrating the store.** The normal round trip and branch tests pass. Separate checks reproduced deletion of retained history, invalid histories accepted at restore, equal logical digests for different valid histories, and successful publication after failed directory flushes. [Request](../requests/059-history-store-piece-1.md) · [Contract](../../docs/HISTORY_STORE_CONTRACT.md)

## Findings

### 1. Cleanup can delete a retained generation's history

- **Where** — `Store._complete` and `Store.cleanup`. [Code](../../origins/store.py#L415) · [Cleanup](../../origins/store.py#L554)
- **What is wrong** — The scan skips a final generation when its descriptor is unreadable JSON or missing. Cleanup treats the omitted references as unreferenced. It also trusts parseable manifests without checking the hash bound in the descriptor.
- **Why it matters** — A damaged descriptor can turn a recoverable metadata problem into irreversible segment loss. This violates G6 even when cleanup holds the lock.
- **How sure** — Certain. Reproduced using the public cleanup path.
- **How to see it** — Publish A, then B with an additional segment. Open A while both are valid. Change B's descriptor to a truncated JSON document and call cleanup. Restoring the descriptor afterward still leaves B unloadable because its segment, index and kind file were removed. Test that an unreadable descriptor or a manifest hash mismatch prevents deletion and preserves the byte hashes of both generations' files.

### 2. Restore accepts invalid kept and late event references

- **Where** — `_EventWriter.hole`, `Store._check_events` and `EventReader.get`. [Writer](../../origins/store.py#L169) · [Restore checks](../../origins/store.py#L490) · [Reader](../../origins/store.py#L603)
- **What is wrong** — The scan accepts a late entry's event number without requiring its file to be a listed segment. The frame scan visits only listed segments. Neither kept nor late entries are checked for outbreak kind, and converting kept numbers into a set silently drops duplicates. An extra kept ID without a hole also passes.
- **Why it matters** — G4 can report success for a history that fails on its first indexed read or defers a normal event to the mutable archive. A correct checksum authenticates the exact bytes selected by the manifest. Structural checks must also establish that those bytes describe a usable history.
- **How sure** — Certain. A kept flood and a late outbreak pointing to an absent file both passed restore in local checks.
- **How to see it** — Use `hole(0, "flood")` and `set_kept("events", [0])`, then publish and reopen. Separately, create an outbreak hole with a late entry for `missing.seg` and valid descriptor and manifest hashes. Restore succeeds and reading event 0 raises `FileNotFoundError`. Test each malformed case with hashes regenerated, and verify that every hole resolves exactly once to a kept or late outbreak with a valid target.

### 3. The logical digest can equate different valid histories

- **Where** — `content_digest`. [Code](../../origins/store.py#L687) · [G7](../../docs/HISTORY_STORE_CONTRACT.md#L85)
- **What is wrong** — Stream headers and raw array bytes are fed to the hash without a stream length or a record count to frame the bytes. The same sequence of bytes can describe different stream contents.
- **Why it matters** — G7 uses the logical digest to verify complete ordered history. It can pass despite a change to a stream, without any SHA-256 collision.
- **How sure** — Certain. Two stores written through the normal API produced the same digest.
- **How to see it** — Use two width-one byte-array streams, A and B. Put the bytes used to hash B's stream and dtype headers into A, with B empty. Then put those same bytes into B, with A empty. Both histories hash A's header followed by two copies of B's header bytes. Test that moving bytes between logical streams changes the digest while splitting one stream differently preserves it.

### 4. Publication reports durability after directory flushes fail

- **Where** — `_fsync_dir`, `Store.create` and `Store.publish`. [Flush helper](../../origins/store.py#L52) · [Creation](../../origins/store.py#L252) · [Publication](../../origins/store.py#L392)
- **What is wrong** — The function suppresses every directory open and sync `OSError`, including Linux I/O errors. First creation also leaves the parent entry for the new store and the stream-directory entries in `streams/` without a required sync. The Windows comment asserts durable renames, while CPython 3.10 uses `MoveFileExW` with `MOVEFILE_REPLACE_EXISTING` for `os.replace` and supplies no write-through flag. [CPython Windows rename](https://github.com/python/cpython/blob/v3.10.15/Modules/posixmodule.c#L4690) · [G5](../../docs/HISTORY_STORE_CONTRACT.md#L63)
- **Why it matters** — A caller can treat a checkpoint as durable and discard the previous copy even though a referenced name or `CURRENT` can be lost on power failure. The atomic rename addresses visibility to another process.
- **How sure** — Certain about the suppressed errors, missing syncs and Windows call. Power-loss behaviour on the target Windows filesystem remains unverified.
- **How to see it** — Inject `EIO` into directory `fsync` calls while allowing file syncs to run. A local check reported success and published `CURRENT` after four directory failures. Test the durable ordering for the first save as well as later saves, and model loss of unsynced directory changes. The existing stop hooks preserve the filesystem state and would pass if every directory flush were removed.

### 5. The write path can run without the lock, and a rejected branch open strands it

- **Where** — `Store.close`, `Store.open`, `Store.writer` and `Store.publish`. [Close](../../origins/store.py#L235) · [Open and writer](../../origins/store.py#L273) · [Publish](../../origins/store.py#L353)
- **What is wrong** — After `close()` removes the lock, the same instance can still open a segment or publish. Also, errors after `restore` succeeds, such as choosing an existing branch name, fall outside the lock-release handler.
- **Why it matters** — Cleanup can delete an open segment belonging to an unlocked writer. A routine rejected open can prevent further work until somebody removes the stale lock by hand.
- **How sure** — Certain. Reproduced both paths.
- **How to see it** — Close A, open B, then call `A.writer("events").append(...)`. B's cleanup removes A's live segment on Linux. Separately, call `Store.open(root, branch="b0")` on a closed store with an existing `b0` branch. It raises and leaves `LOCK`. Test both paths with two instances, and test that writes and publication require an acquired lock.

### 6. Publishing changes the previous in-memory manifest

- **Where** — `Store.publish` appends segment metadata and stores live lists and dictionaries in the manifest. [Code](../../origins/store.py#L359) · [Manifest construction](../../origins/store.py#L388)
- **What is wrong** — A caller holding A's manifest sees it change when B is published. Its generation identity remains A's while its referenced history grows to B's.
- **Why it matters** — Readers and logical digests handed the cached manifest can report history beyond the selected checkpoint, contrary to G4 and G6. The saved manifest bytes for A still describe A.
- **How sure** — Certain. Reproduced using successive normal publications.
- **How to see it** — Publish one event, hold `m = s.manifest`, then publish a second event and create `EventReader(root, m)`. The reader gives length two. Add a regression check against A's complete event list, kept entries and fold state while B is published.

### 7. Restore rereads whole indexes for individual late entries and allocates Python objects per row

- **Where** — `Store._check_events`, `offs_of` and `EventReader.__init__`. [Validation](../../origins/store.py#L490) · [Late lookup and reader](../../origins/store.py#L589)
- **What is wrong** — Restore hashes the event file, then reads it again for structural checks. Its per-segment lookup builds a Python `tolist()` and a dictionary of offsets and tuples. Each late-entry check calls `offs_of`, which linearly searches the segments and reads the entire index of the matching segment again. The reader then loads all index arrays into memory.
- **Why it matters** — The late path can add large amounts of avoidable I/O even with few late events relative to the history. The largest segment controls the allocation peak. The writer likewise keeps three Python lists of per-event metadata until sealing. Tiny fixtures cannot establish the 8 GB or 300 s targets.
- **How sure** — Certain about the reads and allocations. Gate-scale timing and peak memory await the fixture benchmark.
- **How to see it** — Put 1,000 late events in a million-row index. The final loop alone reads approximately 8 GB of indexes. Local measurement of the dictionary, two Python integers and value tuple was about 164 bytes per ordinary entry before the temporary list and NumPy arrays. One 44-million-row segment would therefore require about 7.2 GB for that lookup alone on a similar interpreter. Check segment sizes and peak memory on conversion and at the largest fixture, with late events enabled.

## Answers to the five questions

1. **Tampering and wrong history.** Length and hash checks catch the ordinary missing, changed, short, long and swapped file cases when the expected manifest is bound to the generation. The tested validly hashed swapped offsets and conflicting frame/payload identities are rejected. Findings 2 and 6 identify wrong histories that still pass or reach a reader. The smoke test for “other history” changes the `CURRENT` hash. It does not substitute a manifest from an independent store. Archive identity checking is available through the separate helper and must be exercised through actual restore integration. The file-level checks also need to require a bound manifest entry. Presently a descriptor without `files["manifest.json"]` can leave the manifest unchecked if its identity fields agree. Compact name, givers and order cross-checks are deferred by the request. [Restore](../../origins/store.py#L427) · [Tampering tests](../../tests/test_store.py#L142) · [Identity test](../../tests/test_store.py#L346)
2. **Publication and flushes.** The normal Linux ordering for an existing store follows the contract when each required sync succeeds. Finding 4 covers both error handling and the missing first-save and Windows durability evidence. The test reaches five injected stops and verifies the old or new checkpoint by the `CURRENT` boundary. Its post-crash cleanup runs after a new restore and continuation. It cannot establish power-loss durability or cleanup before restore. [Stop tests](../../tests/test_store.py#L259)
3. **Branches and cleanup.** In the clean A–B–C case the test verifies that B's event files keep their bytes and both branches can be read. Findings 1 and 5 show where G6 fails outside that path. The existing “cleanup refused while open” test covers an open writer on the same instance. It cannot detect a closed instance reopening a writer after another instance acquires the lock. [Branch and cleanup tests](../../tests/test_store.py#L292)
4. **Logical digest.** For the ordinary event path, the digest traverses event IDs and ignores physical segment boundaries. Kept data is supplied by the caller and late events are read in logical order. Array bytes use row order and include the fold offset. The implementation has a stream-boundary ambiguity (finding 3). Polity fold summaries also need to be represented among the hashed logical streams in integration. A summary stored solely in the caller's checkpoint or `extra` is outside this hash. The schedule test uses zero array rows. The late test appends event 3 while changing the outbreak so its digest inequality alone cannot isolate outbreak contents. Test identical kept versus late content, changed kept and late data with fixed event count, nonempty array rows across different schedules, and changes to the fold offset and summaries individually. [Digest tests](../../tests/test_store.py#L88) · [Late test](../../tests/test_store.py#L114) · [Fold test](../../tests/test_store.py#L373)
5. **Restore cost.** Both passes over event data count. Using the stage-23 scale from the contract, about 26 GB of stream reads for hashing plus a second pass over about 13.7 GB of events gives roughly 40 GB of sequential reads before index rereads and checkpoint state. On a warm local single-segment check of 300,000 synthetic events (84.7 MB of event data), three validations took 0.250–0.314 s, with 0.051–0.054 s spent hashing. Multiplying the observed non-hash work per row gives roughly 29–38 s for 43.4 million rows under the same warm assumptions, excluding late-entry amplification. That is a CPU-scale indication. Cold I/O, segment sizes, real payloads, mapping, archive restore and publication all need measurement in the benchmark. [Validation code](../../origins/store.py#L490) · [Timing contract](../../docs/HISTORY_STORE_CONTRACT.md#L108) · [Mature fixture](../../docs/BENCH_BASELINE_SUMMARY.md)

## Checked and sound

- Nineteen tests and five subtests passed locally. They cover compact JSON round trips, nested read-only views, the basic array mmap reader, ordinary corruption, the supplied swapped-index and frame/payload examples, a normal branch and cleanup, and a fold offset. The independent checks reproduced the failures above using small stores. No end-to-end simulation or Windows power-loss test was run.
