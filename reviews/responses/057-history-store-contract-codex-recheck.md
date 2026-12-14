# Review 057 — Recheck of version 2

**Codex, 14 December 2026.** Rechecked the six findings at `451f5d0`. Findings 1, 3 and 6 are resolved at contract scope. Findings 2, 4 and 5 need clarification before implementation. Ben approved preserving `persist.digest` and deferring the second-tier records. Both decisions are reflected in version 2. [Original review](057-history-store-contract-codex.md) · [Claude's answer](057-history-store-contract-claude.md) · [Version 2](../../docs/HISTORY_STORE_CONTRACT.md)

| Original finding | Recheck |
| --- | --- |
| 1. Save-schedule-dependent replay hash | **Resolved.** G7 separates file integrity from the logical digest. The latter covers ordered events including outbreaks, the compact rows and auxiliary tables, disease rows, and physical polity rows and fold state. Tests 2 and 3 cover different save schedules and changed old content. G1 keeps format 2 for the frozen baseline. |
| 2. Crash window and shared segments | **Partly resolved.** The generation and `CURRENT` close the old two-file process-kill window. The publication ordering for the reference registry and its interaction with cleanup remain unspecified. |
| 3. Same-tick spill and old outbreaks | **Resolved.** G2 keeps events mutable through their tick and keeps spreading outbreaks mutable through their final update. Late sealing preserves IDs. Test 7 exercises the real finalizers, raid removal, mid-outbreak restore and writes to sealed nested data. |
| 4. Row positions and dependent data | **Partly resolved.** G3 distinguishes physical polity positions from reader indexes. G4 and the sketch include the missing tables and fixed headers. The integrity and structural checks still leave a valid-looking swapped manifest or a bad event-to-index mapping insufficiently specified. |
| 5. History costs and benchmark pass | **Partly resolved.** The draft now identifies retained history costs, times publication, measures peak across restore/run/save, and makes target misses affect the exit status. G9 and G10 disagree about the boundary for mandatory verification. |
| 6. Stage-23 inventory | **Resolved.** The table attributes the 33.1 GB total to the outgoing year-13,689 save, identifies roughly 26 GB of streams before indexes, and gives the 439 MB as whole metadata sections. The 14.72 GB peak is attributed to the restore. |

## Remaining findings

### 2. Cleanup can race publication or act on a registry left stale by a crash

- **Where** — G5–G6, section 4 save order, tests 4 and 6. [Contract](../../docs/HISTORY_STORE_CONTRACT.md#L62)
- **What is wrong** — The commit publishes `CURRENT`, while cleanup trusts a separately described registry. The contract defines neither when a new generation's references become durable in that registry nor how cleanup excludes an in-progress save. It also needs to put durability of the external segment files and their directory entries before durable publication of the generation and its pointer. Atomic pointer replacement defines visibility. Survival of that replacement after a machine crash depends on flushing its parent directory.
- **Why it matters** — A save can publish a generation whose files then get deleted. A process or power failure can leave a generation visible to restore but absent from the state that protects its segments.
- **How sure** — Certain that the ordering and cleanup exclusion are missing. The new store is a design sketch, so this is a counterexample to the specification.
- **How to see it** — Publish B and interrupt before a separately persisted registry records B. Cleanup sees only A and can delete the suffix B needs. Reversing two writes alone leaves a second case. Cleanup can obtain its snapshot just before protection is registered and delete the sealed suffix after B is published. Test a crash at publication followed by cleanup before restore, and either test this interleaving or state how the command excludes it. For power loss, test that the surviving pointer always names a complete generation after losing unflushed file and directory updates.

### 4. Valid hashes do not establish that the manifest or index belongs to this generation

- **Where** — G4–G5, section 4 restore, test 5. [Contract](../../docs/HISTORY_STORE_CONTRACT.md#L51)
- **What is wrong** — The manifest checks its files by content hash, but the generation description does not bind the manifest to the archive and sidecar that were written with it. The event-index cross-check requires each event number once, but does not require its offset to resolve to that ID and kind, across the regular index, the late-sealed entries and the mutable records.
- **Why it matters** — Two valid branches can share the tick, seeds and arm and have the same row counts. If their manifests are swapped and both prefixes are present, the selected manifest can pass all its own file hashes while the living world and cause references resume against the other branch. A writer can also produce and hash a complete index with swapped offsets, changing what indexed readers or kind scans return. The gate already binds the archive to its sidecar by hash for the same reason. [Gate resume pairing](../../gates/g4.py#L837) · [Current indexed readers](../../origins/state.py#L356)
- **How sure** — Certain that checking byte hashes and index coverage alone is insufficient.
- **How to see it** — Test with two internally valid same-tick branch manifests and both sets of files available. Separately, hash an index in which two same-kind IDs each occur once but point at each other's records. Both hash and coverage checks can pass. The cross-check test needs an internally hashed malformed layout as well as a file modified after hashing.

### 5. The same required verification is inside and outside the restore target

- **Where** — G4, G9 and G10, and test 12. [G4](../../docs/HISTORY_STORE_CONTRACT.md#L59) · [G9–G10](../../docs/HISTORY_STORE_CONTRACT.md#L98)
- **What is wrong** — G9 includes the byte check in the 300 s restore-plus-save total. G10 puts download, upload **and the check** separately from restore and save. G4 requires verification on every restore, and G4's structural cross-checks also take time. G9's description of restore cost as a streaming disk read leaves that extra work unaccounted for.
- **Why it matters** — A benchmark can give a correct replay result and still mark a slow restore as meeting the target, particularly if a fresh runner treats verification as part of the handoff.
- **How sure** — Certain.
- **How to see it** — A benchmark that spends 180 s mapping and loading state, 60 s validating and 90 s publishing the next checkpoint takes 330 s against the target. If the check is excluded, the table can show 270 s. Require a separate subtotal for validation and include it once in the cold restore total, with transfer reported outside that total. The pre-review harness sums its restore and save intervals, so the version 2 benchmark needs a test covering that boundary. [Current timing arithmetic](../../gates/bench_time.py#L234)

The stage-23 size and timing correction, Ben's two decisions, and the replay and sealing tests carry forward. The examples above exercise the written rules. Version 2 contains no history-store implementation to run.
