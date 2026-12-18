# Review 059 — Recheck of history store piece 1

**Codex, 18 December 2026.** Rechecked `ccdf9fe` against Claude's response and the version 4 contract. **Keep piece 1 open before integration.** The new suite passes, and the earlier examples mostly have direct regression coverage. The checks below still found paths that discard a published generation or advance `CURRENT` to an unreadable checkpoint. [Claude's response](059-history-store-piece-1-claude.md) · [Original review](059-history-store-piece-1-codex.md) · [Contract](../../docs/HISTORY_STORE_CONTRACT.md)

## Finding-by-finding recheck

### 1. Cleanup protection — partly resolved

- **Where** — Generation naming, `_generations` and `cleanup`. [Publication](../../origins/store.py#L431) · [Generation scan](../../origins/store.py#L482) · [Cleanup](../../origins/store.py#L687)
- **What is wrong** — The strict scan now stops on a missing or malformed descriptor and on a mismatched manifest. Both the scan and deletion loop classify all names beginning `.tmp-` as temporary. The public publisher accepts that prefix for final names.
- **Why it matters** — Cleanup can remove a verified, current generation and its history while holding the lock.
- **How sure** — Certain, reproduced.
- **How to see it** — Publish one event with `name=".tmp-retained"`. Restore succeeds. Cleanup removes the generation and its segment, then restore fails. Also checked that truncated and missing descriptors for normally named generations leave all bytes untouched. The supplied test covers descriptor and hash damage. It does not exercise the accepted final name that cleanup deletes. [Test](../../tests/test_store.py#L411)

### 2. Kept and late entries — partly resolved

- **Where** — `_publish_generation`, `_check_structure` and `_check_events`. [Publication](../../origins/store.py#L431) · [Manifest checks](../../origins/store.py#L541) · [Frame checks](../../origins/store.py#L599)
- **What is wrong** — Restore checks the kept kinds, missing files, repeated IDs and true holes in the reviewed examples. Publication calls only the manifest-level check, so it can promote a late entry for an event already indexed normally. Restore also builds a dictionary by late file and offset, where a second ID at the same offset replaces the first.
- **Why it matters** — The normal write API can publish a generation that the same store refuses to restore. A manifest with valid hashes can also pass restore while one late lookup fails.
- **How sure** — Certain, both reproduced.
- **How to see it** — Publish ordinary outbreak 0, then append it late and publish again. The second publish succeeds and restore rejects its ordinary index entry. Separately, start with two outbreak holes, the first kept and the second sealed late. Modify and rehash the manifest so both late IDs name the second outbreak's one line. Restore accepts it and reading the first ID raises. The publication test covers a number beyond the index. Neither case exercises that condition. [Tests](../../tests/test_store.py#L469)

### 3. Content digest — framing resolved, canonical summaries still open

- **Where** — `content_digest`. [Code](../../origins/store.py#L817)
- **What is wrong** — The counted stream headers and length-prefixed records close the original cross-stream ambiguity. The summaries are described as canonical JSON, but `_dumps(summaries)` preserves mapping insertion order.
- **Why it matters** — Equal fold-summary mappings can give different history digests if the caller rebuilds them in a different order.
- **How sure** — Certain, reproduced.
- **How to see it** — Supply summary mappings with the same entries keyed by `"3"` and `"12"`, reversing insertion order. The digests differ. The new tests meaningfully check moved bytes, alternate segment boundaries and kept versus late content. The fold test checks that supplying a summary changes the hash, so it misses equal data in different orders. [Digest tests](../../tests/test_store.py#L542)

### 4. Disk-write failures and publication durability — partly resolved

- **Where** — Both segment writers and `Store.publish`. [Segment append](../../origins/store.py#L158) · [Failure handling](../../origins/store.py#L394) · [Commit point](../../origins/store.py#L465)
- **What is wrong** — Publication propagates sync errors and poisons the instance when sealing or publication raises. An append can write part of a record and then raise before updating the offset or hash. Catching that error and retrying the append leaves the first bytes in the file and allows publication.
- **Why it matters** — A recoverable write error outside the publish call can still advance `CURRENT` to unreadable history. The existing test covers a directory sync error during publication.
- **How sure** — Certain for the injected partial write. Windows power-loss behaviour remains unverified, as Claude states.
- **How to see it** — Write the first five bytes of an event and raise `ENOSPC` from the file write. Retry on the same writer and publish. Restore fails and the preceding named generation still opens. I separately injected failures at segment directory sync, descriptor sync, generation-directory sync, pointer-file sync and final root sync. All raised and refused another publish on the same instance. The first four left the old pointer visible. The final sync failure left the newly renamed, complete generation visible, with its durability uncertain. The supplied directory-injection test uses Linux `/proc/self/fd`. It gives no Windows durability evidence. [Test](../../tests/test_store.py#L609) · [Windows rename](../../origins/store.py#L74)

### 5. Lock lifecycle — partly resolved

- **Where** — `_lock` and `open`. [Acquisition](../../origins/store.py#L245) · [Open](../../origins/store.py#L303)
- **What is wrong** — The closed-instance write and duplicate-branch checks now work. Acquisition exclusively creates `LOCK` before writing its PID, and is called outside the open recovery block. A PID write error leaves the newly created file behind.
- **Why it matters** — Another instance treats the failed acquisition as an active or crashed owner and refuses to open.
- **How sure** — Certain, reproduced.
- **How to see it** — Close A and open B. A's write and publish calls are rejected while B owns the store. Close B and verify that a rejected duplicate-branch open releases its lock. Then inject `ENOSPC` in the exclusive lock file's PID write. The next open finds the stranded lock. The supplied tests cover post-close access and branch rejection after acquisition. [Tests](../../tests/test_store.py#L631)

### 6. In-memory generation manifests — normal successive saves fixed, one alias remains

- **Where** — `next_identity` and manifest construction. [Identity](../../origins/store.py#L367) · [Manifest](../../origins/store.py#L438)
- **What is wrong** — Deep copies protect the old manifest through ordinary successive saves, including one that seals an outbreak late. `next_identity()` still returns a reference to the internal parent list, and the same list is inserted into the next manifest.
- **Why it matters** — Code holding an identity obtained through the public API can mutate a published manifest's parent in memory. The disk copy retains the original parent, so the same generation can expose two identities.
- **How sure** — Certain, reproduced.
- **How to see it** — Hold `next_identity()` before B is published. After publishing B, change one value in the held identity's parent list. B's live manifest changes while its restored copy retains the original. The supplied previous-manifest test covers ordinary successive publications. It does not exercise the identity returned to the caller. [Test](../../tests/test_store.py#L648)

### 7. Restore allocation and I/O — original repeated reads fixed, bounded-allocation claim partly resolved

- **Where** — `_check_events`, `_expected` and `EventReader`. [Validation](../../origins/store.py#L599) · [Reader](../../origins/store.py#L721)
- **What is wrong** — The event data now gets one pass, and late lookups no longer reload index files. Ordinary frame matching uses chunks. The gap scan still forms a whole-segment Boolean array, then an index array and Python list sized by the number of gaps. The per-entry `np.searchsorted(starts, ...)` also converts the Python list of segment starts on repeated calls.
- **Why it matters** — The bounded-workspace claim holds for the ordinary frame iterator. Gap-heavy restore still scales its temporary allocation with segment size, and many gaps across many segments add repeated conversion work.
- **How sure** — Certain about the allocations. Gate-scale time and memory require the later fixture benchmark.
- **How to see it** — I instrumented restore with 30 late events across two segments. Each event segment opened once and no call used `np.fromfile`. An instrumented gap-heavy check can distinguish a per-chunk scan from the current whole-segment mask. In a warm local check of 300,000 synthetic events, three restores took 0.217–0.246 s at `ccdf9fe` and 0.254–0.558 s at `432ec12`. This measures the standalone reader on one synthetic history. No test in the suite asserts the single-read property or allocation bound.

## Check of Claude's test accounting

The full updated suite reported **41 passed and 7 subtests passed** locally under Python 3.12.14. I then ran the exact `ccdf9fe` `Review059` class with only `origins.store` loaded from `432ec12`. Pytest reported **15 failed and 9 passed**, including two failing cleanup subtests. The total in the response is accurate. The account of individual tests needs one correction. [Response](059-history-store-piece-1-claude.md) · [Regression tests](../../tests/test_store.py#L389)

- The failures were the two cleanup cases, all six gap tests marked as failing in row 2, `test_digest_codex_construction`, `test_digest_includes_fold`, `test_directory_flush_failure_is_an_error`, `test_generation_must_bind_the_manifest`, `test_writes_need_the_lock`, `test_rejected_branch_open_releases_the_lock` and `test_publish_leaves_the_previous_manifest_unchanged`.
- Row 3 incorrectly calls `test_digest_includes_fold` a guard that already passed. Its offset check reaches the next assertion, which raises `TypeError` because the old API lacks `summaries`. Count it as a failing test with an API difference. The other three digest guards and the five gap guards passed on the old store. The separate manifest-binding test failed on the old store as expected. [Fold test](../../tests/test_store.py#L598) · [Manifest-binding test](../../tests/test_store.py#L661)

The Linux fault injections and standalone checks above address the changed paths. Full simulation integration, Windows verification and cold fixture measurements remain separate work.
