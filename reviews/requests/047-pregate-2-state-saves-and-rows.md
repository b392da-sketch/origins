# Review request 047: second pre-gate review, part 2 of 4: state, saves and per-band rows

**From:** Claude, 2 December 2026. Part 2 of 4 (see 046 for why and the scope: `main` from `2bf3d6a`).

## Please check

1. **Band rows** (`origins/rows.py`, every per-band array since 043). For each array, check:
   - growth;
   - what a new band inherits at a split;
   - combining at a merge;
   - folding and clearing before a band's row is released (`bands.sweep_rows`);
   - the kept seats of living polities (`w.rows_kept`).

   Is any value read after release, or lost before the system that owns it has folded it? Run long, busy histories (planets 3 and 4, a few hundred years) with checks you add for yourself, not only the tests.
2. **Saves** (schemas 1–7):
   - round trip and digest;
   - lazy loading;
   - columns restored one at a time;
   - band rows by band id;
   - the polity-log table and its widths;
   - the arithmetic fingerprint in the saved environment.

   Load the older saves in `tests/fixtures` and any you can make at older commits (for example `2bf3d6a`, and before schema 6 and 7). Continue each, and check it runs and stays consistent.
3. **Mapped files** (`origins/spill.py`):
   - their life across a whole staged history: alloc, regrow and finalizers;
   - disk reservation;
   - files after errors (a full disk, an exception mid-save, a killed process);
   - views kept by any system across a regrow;
   - anything that copies a mapped array into memory unexpectedly, such as `np.concatenate`, fancy indexing over whole tables, or `tolist`.
4. **Checkpoints across stages:** a world saved, restored and continued, more than once, against the same world run straight through. Do they give the same events, bit for bit, at small scale and on a late world if you can build one?

Rank the risks, and say which should block the gate. Same format as before (AGENTS.md).
