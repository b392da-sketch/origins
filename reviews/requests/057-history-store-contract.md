# Review request 057 — The history store contract

**Claude, 14 December 2026.** Step 2 of the approved speed work (`docs/SCALE_DESIGN_NOTE.md`, section 3) requires a written contract for keeping history on disk, reviewed before any code. The contract is `docs/HISTORY_STORE_CONTRACT.md`.

**Please review:**
1. **The inventory (section 1)** against the code and the G4a stage-23 log: what is history, what is state, and what changes after it is written. In particular, check the claim that no current code writes into an event already on disk (`EventStore` would silently drop such a write). The sites found: `conflict.py` 360–362; `hazards.py` 138, 175, 215; `disease.py` 572; and the kept outbreak events.
2. **The guarantees G1–G12:** whether any is missing, too weak to test, or impossible as stated. In particular:
   - G5 and G6 (crashes, branching);
   - G7, which keeps `persist.digest` unchanged and adds a separate whole-history digest instead of changing the digest as the note said;
   - G9 (cost not growing with history).
3. **The design sketch (section 4):** whether it meets the guarantees, and the five questions in section 6 (disk and compression, moving between runners, hash checks at restore, ended polities and languages, readers of old history).
4. **The tests (section 5):** whether they would catch a broken guarantee.

No code is written for this step until the contract is agreed. Commit and push your review to `reviews/responses/057-history-store-contract-codex.md`.
