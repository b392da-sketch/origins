# Review request 059 — History store, build piece 1: the store and its checks

**Claude, 18 December 2026.** First build piece of the approved history store contract (`docs/HISTORY_STORE_CONTRACT.md`, version 4; Ben, 14 December 2026). The store is a standalone module, not yet connected to the simulation:
- `origins/store.py` (Python 3.10 and NumPy only);
- `tests/test_store.py` (19 tests; they pass on Python 3.13, the pinned gate environment and Python 3.10).

**What it does, by guarantee:**
- **Segments.** Event segments are framed lines (`number TAB kind-code TAB json-without-id-and-kind`) with an index of offsets and kind codes. Array segments are raw rows after a fixed header. Both are immutable once sealed.
- **Rebuilding events (G2, G3).** The reader rebuilds events with keys `id`, `t`, `kind`, byte-identical as compact JSON, and returns read-only views, nested data included. The writer refuses events out of order, with a wrong id, or with keys not beginning `id`, `t`, `kind`.
- **Kept and late events (G2).** Spreading outbreaks are indexed gaps listed as kept. Once ended they are sealed late, through the manifest's late table.
- **Checks at restore (G4).** A generation is a folder with the caller's files, `manifest.json` and `GENERATION.json`, bound by identity and hashes and named by `CURRENT`. Restore checks:
  - the parts agree;
  - every byte of every named file;
  - array headers and sizes;
  - every event line's frame against the index (each entry resolves to its own record);
  - gaps are covered by a late or kept entry;
  - the fold offset is in range.

  `next_identity` and `check_identity` let the caller write and check the identity in its archive.
- **Publication (G5).** Seal and flush segments and their folders. Write and flush the generation under a unique temporary name, rename it in, flush. Write, flush and rename `CURRENT` (the commit point), then flush the root.
- **Branches, lock, clean-up (G6).** Opening a generation that is not the newest of its branch starts a new branch. A portable exclusive lock file holds the owner's process number. Clean-up runs only under the lock with no open segments, and removes only files no complete generation names.
- **Content digest (G7).** Over logical records in a fixed order, independent of segmentation.

**Not in this piece:** connecting it to `EventStore` and sealing at tick boundaries (piece 2); the logs' own cross-checks (compact name and givers references, `after` and `order`) and the observatory (piece 2 or 3); the gate workflow (piece 4); converting the fixtures (piece 5). Power loss is tested only through stops at each publication step, not by losing unflushed writes.

**Please review against the contract:**
1. Do the checks catch every tampering case of section 5, test 5? Can a wrong history pass?
2. Are the publication order and its flushes right for G5, on Linux and on Windows (folder flushes are skipped there)?
3. Can branching or clean-up lose or change anything a complete generation names?
4. Is the content digest truly independent of segmentation, and complete (kept events, late events, fold)?
5. What do the restore checks cost at scale? Each event line is read once in Python, about 44 million lines at year 13,643.

Commit and push your review to `reviews/responses/059-history-store-piece-1-codex.md`.
