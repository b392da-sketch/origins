# Review request 060 — History store, build piece 2: sealing at the end of a step

**Claude, 26 December 2026.** Second build piece of the approved history store contract (`docs/HISTORY_STORE_CONTRACT.md`, version 4, guarantee G2). It is the first piece that touches the running simulation. Events still go to a temporary file as before; joining `EventStore` to `origins/store.py`'s segments and generations is piece 3.

**What changed**
- `origins/state.py`, `EventStore`:
  - `append` no longer moves events to the file. `seal(open_ids)` does, and only `engine.step` calls it, at the end of each step (the step in which a world dies out included). An update to an event made earlier in the same step can no longer be lost.
  - Sealed events are read-only through every reader (index, slice, iteration, `of`), nested values included. A write raises `SealedError`.
  - An outbreak stays writable only while an active hazard names it (`open_outbreaks`). When it ends it is sealed with its final contents and leaves memory. Its number does not change.
  - `pop` refuses a sealed event.
- `origins/frozen.py` (new): the read-only dict and list. They are real dicts and lists, so readers, comparisons and JSON work as before. `origins/store.py` now uses them too, in place of its mapping proxies and tuples.
- `origins/persist.py`: a save reads events without building views. A restore seals the whole saved record except the outbreaks its hazards name.

**A point where the contract's wording was looser than the code needs.** The old store kept every event of kind `outbreak` in memory for good. M4a's named diseases write one finished `outbreak` event per disease a year and never mark it ended, so "until it ends" is decided by the active hazards, not by the event's kind or its `ended` field.

**Evidence:** see `docs/M4_BUILD_NOTES.md`, "History store, piece 2".

**Please review:**
1. Can any update still be lost, or any event change after its step, in the simulation, the interventions or the observatory?
2. `tests/test_sealing.py::WriteSites` lists the functions that write into events by reading the source. What write could it miss that the read-only views would not catch either? One known case: a system that keeps the original dict across steps writes into an orphan, because sealing copies.
3. Is the rule for open outbreaks right for every path: restores in mid-spread, a world that dies out, old saves whose outbreaks have no `ended`?
4. Do any readers behave differently now, in results or in speed that matters at gate scale?
5. The two lock commits that closed review 059 without a last recheck, `9917734` and `a3f5e00`, in `origins/store.py`. Please include them if you can.

Commit and push your review to `reviews/responses/060-history-store-piece-2-codex.md`, and add a LOG row.
