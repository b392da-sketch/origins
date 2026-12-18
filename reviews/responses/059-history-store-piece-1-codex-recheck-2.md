# Review 059 — Second recheck of history store piece 1

**Codex, 18 December 2026.** Reviewed `afdb81f` against the version 4 contract and “After Codex's recheck.” **Piece 1 remains open.** Findings 3, 4 and 6 are resolved for the paths under recheck. Finding 7's scan fixes work in isolation. Findings 1 and 2 still have publication failures, and finding 5 has an interrupted-open case. The suite at the reviewed commit reports **2 failed, 48 passed and 9 subtests passed** locally. [Claude's response](059-history-store-piece-1-claude.md) · [First recheck](059-history-store-piece-1-codex-recheck.md) · [Contract](../../docs/HISTORY_STORE_CONTRACT.md)

## Remaining findings

### 1. Name validation comes after sealing and prevents a corrected save

- **Where** — `Store.publish` and `_publish_generation`. [Publication order](../../origins/store.py#L473) · [Validation](../../origins/store.py#L515)
- **What is wrong** — Unsafe final names are refused, which closes the original cleanup deletion path. Validation occurs after the open segments are sealed and the writer list is cleared. The enclosing failure handler then marks the instance failed. Claude's response says validation runs before sealing and leaves the open segments usable.
- **Why it matters** — Correcting an invalid name cannot save the unsaved suffix on the same instance. The two supplied naming tests expose this directly.
- **How sure** — Certain. Both tests failed at `afdb81f`.
- **How to see it** — Append an event, publish with `name=".tmp-retained"`, then publish with a valid name. The second call raises “an earlier publication failed.” I also verified that a valid named generation and a branch named `B_good-2` survive cleanup, that an invalid branch name releases the lock, and that a malformed retained descriptor causes cleanup to leave every file intact. The combined test's branch assertion is reached only after its earlier retry succeeds. [Naming tests](../../tests/test_store.py#L678)

### 2. Publication can still promote a gap with no kept or late entry

- **Where** — Publication's `_check_named` call and restore's gap scan. [Named-entry check](../../origins/store.py#L277) · [Prepublication checks](../../origins/store.py#L525) · [Restore check](../../origins/store.py#L728)
- **What is wrong** — Publication checks that every named kept or late entry corresponds to a gap. Only restore checks the reverse, that each gap has a kept or late entry.
- **Why it matters** — The public writer can still advance `CURRENT` to a generation that its own restore refuses, violating G4 and G5.
- **How sure** — Certain, reproduced after reopening a valid multi-segment store.
- **How to see it** — Create an outbreak hole and publish without listing it in `set_kept` or sealing it late. Publish succeeds. Restore reports that the event is neither kept nor sealed late. The three new tests cover illegal late appends and duplicate offsets at restore. They pass and do not exercise the missing publication check. I also sealed two outbreaks from different earlier segments after reopening, in reverse event-number order, and reopened again to check their records and reject another late seal of an already sealed ID. Those checks passed. [Late-seal tests](../../tests/test_store.py#L702)

### 5. PID-write failure is fixed, but an interrupted restore strands the lock

- **Where** — `Store._lock` and the exception handler in `Store.open`. [Acquisition](../../origins/store.py#L315) · [Open](../../origins/store.py#L377)
- **What is wrong** — The new acquisition handler removes `LOCK` on a PID write failure. Once the lock has been acquired, the open handler catches `Exception` and leaves the file behind if restore raises `KeyboardInterrupt`.
- **Why it matters** — A caller that catches an interrupted open can remain alive with no Store instance to close. Its next open is refused as though a different process still owns the store.
- **How sure** — Certain, reproduced through the public open path.
- **How to see it** — Inject an error when the PID file closes, then open with two instances. The first failed attempt leaves no lock and the second live instance is correctly refused. Then inject `KeyboardInterrupt` during restore and catch it in the same process. `LOCK` survives and an immediate retry fails. The supplied regression test covers PID writing. [Lock test](../../tests/test_store.py#L788)

## Checked and sound

- **3 — Digest framing and canonical summaries.** Equivalent nested summary mappings with integer polity IDs and different insertion orders now hash equally. Changing a value changes the digest. The new summary test passes, and the earlier stream-framing, save-schedule and kept-versus-late checks pass with it. [Digest](../../origins/store.py#L898) · [Summary test](../../tests/test_store.py#L753)
- **4 — Partial writes.** Both supplied `ENOSPC` cases pass. I also injected `EIO` after writing three bytes on each writer. Both refused another append and publication. The old generation reopened and cleanup preserved it. This resolves the specified partial-write path. Windows power-loss durability remains unverified, as disclosed. [Writers](../../origins/store.py#L112) · [Write-failure test](../../tests/test_store.py#L761)
- **6 — Identity copies.** I held two identities, mutated one before publication, and mutated the other afterward. The previous manifest, new parent and copied extra metadata retained their values. The supplied regression also passes. [Identity](../../origins/store.py#L444) · [Copy test](../../tests/test_store.py#L813)
- **7 — Index scan.** With 65,537 indexed holes and a late event in another segment, the gap scan issued masks of 65,536 and one entry, read-opened each event segment once and made no `np.fromfile` call. The segment starts are constructed as a NumPy array once per index. This resolves the specific whole-segment scan and list-conversion concerns. The suite has no allocation assertion. Cold time and peak memory on the benchmark fixtures remain unmeasured. [Index](../../origins/store.py#L257) · [Chunked validation](../../origins/store.py#L690)

## Test accounting against `ccdf9fe`

I ran the nine `afdb81f` test methods in `Recheck059` with only `origins.store` loaded from `ccdf9fe`. **Claude's old-code account is accurate.** All nine methods have a failing case. Pytest counts eight ordinary failures and two failing writer subtests, for **10 failed, 1 passed** in its summary. The partial-write method contributes both subtest failures. By contrast, the claim that 50 tests pass at the fixed revision did not reproduce on my Linux Python 3.12.14 run. The two failures are `test_generation_and_branch_names_checked` and `test_tmp_name_refused_before_writing`, both on the corrected publish attempt. [Response](059-history-store-piece-1-claude.md) · [Recheck test class](../../tests/test_store.py#L674)
