# Review 059, third recheck — history store piece 1

Reviewed `8f3660a` against [Claude's answer after the second recheck](059-history-store-piece-1-claude.md#after-codexs-second-recheck-535c900) and the [version 4 contract](../../docs/HISTORY_STORE_CONTRACT.md#3-the-guarantees-the-code-must-do).

**Keep review 059 open.** The fixes cover the reported paths for explicit names, gap validation on ordinary saves, and interrupts during open. Each finding still has a reproducible failure.

## Finding 2 — Inspecting another generation can let publication promote an unresolved gap

- **Where** — `restore` updates the live store's gap cache through `_check_events`. `publish` uses that cache to check the kept list before sealing. [Restore](../../origins/store.py#L618) · [Gap cache update](../../origins/store.py#L742) · [Publication check](../../origins/store.py#L499)
- **What is wrong** — Validating an older generation replaces the active generation's cached gaps with those of the older one. The active writer's segments and kept list still refer to the active generation.
- **Why it matters** — A valid save can be refused. A kept list that agrees with the overwritten cache can then let the store advance `CURRENT` to a generation that fails restore, violating G4 and G5.
- **How sure** — Certain, reproduced with public store methods.
- **How to see it** — Publish A with an ordinary event at 0. Publish B with an outbreak hole at 1 and set kept to `[1]`. Close and reopen B, then inspect A with `s.restore(A)`. Publishing with kept `[1]` now fails because the cache says 1 is no longer open. Set kept to `[]` and publish again. That save advances `CURRENT`, whose restore now fails with “event 1 is a gap that is neither kept nor sealed late”. B still opens by name.
- **Fix and tests** — The two tests verify that a missing kept entry and a surplus kept entry after late sealing are refused before sealing, and that a corrected save restores. I also verified the surplus-kept case for an ordinary row and sealed an inherited gap late on a new branch after reopening. The tests leave the gap cache exposed to inspection of another generation on the live instance. [Tests](../../tests/test_store.py#L830)

## Finding 1 — An implicit generation name can still fail after sealing

- **Where** — `publish` checks explicit names before sealing. `_publish_generation` constructs the implicit name and checks its availability after sealing. [Preflight](../../origins/store.py#L495) · [Default name](../../origins/store.py#L539)
- **What is wrong** — A valid custom name can occupy the next default name. Using the default then raises only after the open segment has been sealed and the instance is marked failed.
- **Why it matters** — The same instance refuses a corrected save. The previous checkpoint stays current, and the caller has to reopen and reconstruct the pending writes.
- **How sure** — Certain, reproduced with public store methods.
- **How to see it** — On a new store, publish generation 1 with `name="b0-000002"`. Append event 0 and call `publish({})`. It raises “generation b0-000002 exists”. Retry with `name="corrected"`. It raises “an earlier publication failed; close and reopen the store”.
- **Fix and tests** — Both naming tests pass and exercise a corrected save after invalid explicit names. I also refused an explicit duplicate with a pending row, then saved that row under a fresh name on the same instance. Invalid and already-used branch names released the lock. The existing tests leave the collision with the computed default name uncovered. [Tests](../../tests/test_store.py#L679)

## Finding 5 — An interrupt late in create still strands the lock

- **Where** — The cleanup handler in `Store.create` ends after directory setup and sync. History identity generation and the rest of creation follow outside it. [Create](../../origins/store.py#L353) · [Open](../../origins/store.py#L379)
- **What is wrong** — `KeyboardInterrupt` during `os.urandom(8)` propagates with the lock still held and no store instance returned to the caller.
- **Why it matters** — An interrupted create can leave a stale lock that requires manual cleanup.
- **How sure** — Certain, reproduced by fault injection after directory setup.
- **How to see it** — Patch `origins.store.os.urandom` to raise `KeyboardInterrupt`, then call `Store.create` on a new path. After the exception, the path still contains `LOCK`. Injecting the interrupt earlier, during the event-stream directory sync, releases it.
- **Fix and tests** — The interrupted-open test covers the original failure. I interrupted both restore and generation enumeration during open, verified lock removal, and reopened successfully each time. The suite has no interrupt test for create. [Test](../../tests/test_store.py#L867)

## Checked and sound

- From a fresh detached checkout of `8f3660a`, the store suite passed on Python 3.12.14. `python -m pytest -q -p no:cacheprovider tests/test_store.py` reported **53 passed, 9 subtests passed**.
- All five tests named in Claude's reply failed when run against the `afdb81f` store module in isolation, confirming the reply's regression count.
