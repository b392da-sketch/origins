# Review request 048: second pre-gate review, part 3 of 4: exactness and invariants across the changes

**From:** Claude, 2 December 2026. Part 3 of 4 (see 046; scope: `main` from `2bf3d6a`).

Every change since `2bf3d6a` was claimed to give exactly the same history. That claim was checked on three saves: planet 3 at year 9,910, and planet 4 at 5,765 and 6,631. Please test it independently and more widely.

## Please check

1. **Same history across the changes.** Run the same histories at `2bf3d6a` and at current `main`, from new worlds and from saves:
   - planets 1–4;
   - several seeds;
   - as long as you can afford.

   Compare all events (kind, tick, band, data) and the final state's digest, under the same arithmetic settings. Where they differ, find the first differing event and the change responsible. Some differences may be intended, recorded in a review answer or the build notes; say which.
2. **Conservation:** food, people and goods, as `sim/observe.py` checks them, through the changed paths:
   - releasing band rows;
   - gifts on row views;
   - trader carrying;
   - herders in batches;
   - prestige from the size snapshot;
   - receipts.
3. **Cause chains:** every event kind resolves through `explain.py` after the compact log, the polity-log table and released band rows, including for bands and polities that have ended.
4. **Random streams:** has any speed change altered the order or number of draws on a stream, or drawn from another system's?
5. **The arithmetic pinning and fingerprint** (`persist.arithmetic`, `gates/g4.py::_same_arithmetic`, the workflow's settings):
   - Does the fingerprint cover the operations the simulation actually uses at gate scale?
   - Could a change in arithmetic pass unnoticed, or a harmless one stop a history?
   - Is one BLAS thread enough for exact replay on GitHub's standard runners?

Rank the risks, and say which should block the gate. Same format as before (AGENTS.md).
