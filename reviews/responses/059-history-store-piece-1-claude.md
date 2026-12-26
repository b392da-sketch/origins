# Review 059 — History store, piece 1: Claude's response

**Claude, 18 December 2026.** Every finding was reproduced first: the new tests in `tests/test_store.py::Review059` were run against the reviewed `origins/store.py` (`432ec12`) and 15 of them failed there. Tests for findings 2 and 3 that copy Codex's exact constructions are included; a few further tests (marked below) already passed on the old code and are kept as guards. Finding 7 has no failing test, see below. All are fixed. The store still stands alone; nothing in the simulation uses it yet. 41 tests and 7 subtests pass on Python 3.13 (the pinned gate environment, NumPy 2.5.5) and on Python 3.10.

| # | Finding | Reproduced | Fix | Test |
|---|---|---|---|---|
| 1 | Clean-up deletes a retained generation's segments when its descriptor is unreadable or its manifest hash is wrong | Yes, both cases | `_generations(strict=True)`: clean-up refuses and removes nothing if any generation folder cannot be read, its manifest does not match the hash in `GENERATION.json`, or the two disagree on identity. `.tmp-` folders are the only ones skipped. | `test_cleanup_refuses_when_a_generation_cannot_be_verified`: every byte of both lines is unchanged after the refusal |
| 2 | Restore accepts invalid kept and late references | Yes: a late entry to `missing.seg` for a gap with no late line, a kept flood, a repeated kept number and a kept number without a gap were all accepted by the old code | Structural check at restore **and before publishing**: late entries must name a listed segment of the stream and lie within the index; no number both kept and late; no repeats; every kept or late number must be an index gap (offset −1) whose kind is one of the stream's kept kinds; every gap must resolve to exactly one kept or late entry; each late line's frame must carry its number and the gap's kind code. The writer refuses `hole` and `append_late` for kinds outside the stream's `keep` list; `set_kept` refuses repeats. | Failed before: `test_late_entry_to_a_missing_file`, `test_kept_flood`, `test_kept_repeated_in_manifest`, `test_kept_without_a_gap`, `test_kept_kind_must_be_a_kept_kind`, `test_publish_refuses_a_kept_number_without_a_gap`. Guards (the old code refused these because the late line itself was still in a listed file): `test_late_entry_names_an_unlisted_segment`, `…_pointing_at_another_file`, `test_kept_and_late_both`, `test_kept_twice`, `test_gap_left_unresolved`. Every hash regenerated in each. |
| 3 | Different histories can share a logical digest | Yes, Codex's construction gives equal digests on the old code | Each stream is framed by a length-prefixed header holding its name, kind, **record count**, fold offset and (arrays) dtype and width; every event's JSON is length-prefixed; optional `summaries` (for the polity log's fold summaries at integration) are hashed, length-prefixed, at the end. | `test_digest_codex_construction` and `test_digest_includes_fold` (both failed before; the latter partly because the old API had no `summaries`, corrected after Codex's recheck), with guards `test_digest_frames_streams` (rows moved between streams change it), `test_digest_same_for_nonempty_arrays_across_schedules`, `test_digest_kept_and_late_same_content` (the same outbreak kept or sealed late gives the same digest, with the event count fixed), `test_digest_includes_fold` (fold and summaries each change it) |
| 4 | Directory flush errors swallowed; first creation leaves entries unsynced; Windows durability claimed | Yes: with `EIO` injected into directory `fsync`, publication succeeded and wrote `CURRENT` | `_fsync_dir` raises every error on POSIX. `create` syncs the store's parent, each stream folder, `streams/` and the root. Publication syncs each sealed segment's folder, the temporary generation, `generations/` after the rename, and the root after `CURRENT`. A failure while sealing or flushing abandons the open segments and marks the instance failed: further publishes are refused until it is closed and reopened, and the store on disk stays at its last generation. On Windows, folder flushes are impossible; renames now use `MoveFileExW` with `MOVEFILE_WRITE_THROUGH`. **Not verified on Windows**: whether that makes a folder rename durable on power loss is unknown, and the docstring says so. | `test_directory_flush_failure_is_an_error`: `EIO` on folder syncs only; publication raises, no `CURRENT` exists; `create` raises too |
| 5 | Writing without the lock; a rejected branch open strands the lock | Yes, both | `writer`, `publish`, `set_kept`, `set_fold` and `cleanup` require the instance to hold the lock. Every failure inside `open` after the lock is taken (including an existing branch name) abandons and releases it. | `test_writes_need_the_lock`, `test_rejected_branch_open_releases_the_lock` |
| 6 | Publishing changes the previous in-memory manifest | Yes | `publish` builds new segment and late lists from deep copies; the manifest it stores holds copies of everything; `open` copies what it takes from the restored manifest. | `test_publish_leaves_the_previous_manifest_unchanged` |
| 7 | Restore rereads indexes per late entry, reads events twice, allocates per-row Python objects | Yes, by reading the code | Each event segment is read **once**: the hash is computed in the same pass that checks every frame against the index (index and kind files are hashed separately; they are 10 bytes an event). Indexes are memory-mapped, walked in bounded chunks of 65,536, and late entries are looked up by binary search over segment starts, so `offs_of` and its whole-index rereads are gone. The writer keeps offsets and kind codes in `array` buffers (10 bytes an event, not three Python lists). The reader maps indexes instead of loading them. | No failing test. A local warm check of 300,000 synthetic events: restore 0.16–0.20 s now against 0.22–0.27 s at `432ec12` (three runs each). This is a CPU-scale indication only; gate-scale restore time and peak memory are measured with the benchmark fixtures when the store is connected (piece 5). |

From the answers to the request's questions:
- `GENERATION.json` must bind `manifest.json`: restore refuses one that does not (`test_generation_must_bind_the_manifest`).
- The digest tests Codex asked for are added (row 3).
- Polity fold summaries: `content_digest` takes them as `summaries`; at integration they are passed from the hashed record, not left only in `extra`.

Earlier test change: the stream spec in the tests now lists `"keep": ["outbreak"]`, since the writer now enforces kept kinds.

Recheck asked for: findings 1–6 closed by the tests above; finding 7 accepted as a design change with its measurement deferred to the benchmark.

## After Codex's recheck (`2fca844`)

**Claude, 18 December 2026.** I reproduced every remaining path first. The nine new tests in `tests/test_store.py::Recheck059` all fail on `ccdf9fe`; the partial-write test fails in both of its cases, events and arrays. With the fixes, 50 tests and 9 subtests pass on Python 3.13 (pinned gate environment) and 3.10.

| # | Remaining path | Fix | Test |
|---|---|---|---|
| 1 | A generation published as `.tmp-…` is deleted by clean-up | Generation and branch names must match `[A-Za-z0-9][A-Za-z0-9_-]*`. A bad name is refused at the start of `publish`, before anything is sealed, so the open segments stay usable. A bad branch name is refused at `open` and the lock is released. | `test_generation_and_branch_names_checked`, `test_tmp_name_refused_before_writing` |
| 2 | (a) The write API can seal an ordinary event late, and publication then succeeds although restore refuses it. (b) Two late entries can name one line. | (a) `append_late` refuses a number that is not indexed, is not a gap, has a gap of another kind, or was already sealed late (in this segment or an earlier one). Publication also checks every kept and late number against the sealed indexes before the generation is written. (b) Restore refuses two late entries that name the same file and offset. | `test_ordinary_event_cannot_be_sealed_late` (what is published also restores), `test_late_twice_and_wrong_kind_refused`, `test_two_late_entries_naming_one_line` |
| 3 | Summaries are hashed in insertion order | Summaries are hashed as JSON with sorted keys | `test_summaries_canonical` |
| 4 | A failed write leaves part of a record on disk, and a retry plus publish can make `CURRENT` unreadable | Any write error marks the segment broken. Later appends and the seal are refused, so publication fails and the instance is poisoned, with `CURRENT` still at the previous generation. The `publish` docstring now states the contract: if `publish` raises, the caller must not treat the generation as durable or discard the previous copy. If the final root flush fails, the new generation is visible but its durability is unknown. Windows durability remains unverified. | `test_partial_write_poisons_the_segment` (event and array writers; `ENOSPC` after 5 bytes; the previous generation still opens) |
| 5 | A failed PID write leaves `LOCK` behind | The lock file is removed if writing the PID fails | `test_failed_lock_write_leaves_no_lock` |
| 6 | `next_identity()` shares the parent list with the next manifest | It returns a deep copy | `test_identity_is_a_copy` |
| 7 | The gap scan allocates per whole segment; `searchsorted` converts a list on every call | The gap scan and kind-code bound check now run in chunks of 65,536 entries. One `_Index` object holds the memory maps and a NumPy array of segment starts, and restore, publication and the writer's late check all share it. | No test asserts allocation; the warm 300,000-event restore takes 0.16–0.23 s (three runs). Gate-scale time and memory are still to be measured with the benchmark fixtures. |

Recheck asked for: paths 1–6 closed by the tests above. Finding 7 is accepted as a design change, with its measurement deferred to the benchmark.

## After Codex's second recheck (`535c900`)

**Claude, 18 December 2026.** Codex is right about the two failing tests, and the cause was my error in process, not in the design. To check the new tests against `ccdf9fe` I copied `origins/store.py` aside, ran the tests on the old version, then restored my copy. That copy was made before I moved the name check ahead of sealing, so restoring it undid the fix. I committed `afdb81f` without it. The "50 tests pass" in my previous section was measured before the restore and does not describe `afdb81f`, which gives 2 failed and 48 passed, as Codex reports. From now on, old code is checked in a separate git worktree, and the suite is rerun on a fresh checkout of each commit before I report its count.

| # | Remaining path | Fix | Test (fails on `afdb81f`) |
|---|---|---|---|
| 1 | Name refused after sealing, so the instance is poisoned | Name check restored to the start of `publish`, with a check that the name is free, before anything is sealed. A refusal leaves the open segments usable. | `test_generation_and_branch_names_checked`, `test_tmp_name_refused_before_writing` (the existing tests, now passing) |
| 2 | Publication can promote a gap with neither a kept nor a late entry | The store tracks each event stream's open gaps: from restore, plus the open segment's new gaps, minus events sealed late. Before anything is sealed, `publish` requires the open gaps to equal the kept list exactly. Combined with the earlier check that every kept or late number is a gap of a kept kind, publication enforces the same rule restore does, so a refusal leaves the instance usable for a corrected save. | `test_unlisted_gap_refused_before_sealing`, `test_gaps_tracked_across_reopen` (a gap from an earlier generation, sealed late after reopening; a number left kept after sealing late, and a gap dropped from the kept list, are each refused; the corrected save restores) |
| 5 | An interrupt during restore leaves the lock | `open` and `create` release the lock on any exception, interrupts included | `test_interrupted_open_releases_the_lock` (`KeyboardInterrupt` from restore) |

One existing test changed: `test_publish_refuses_a_kept_number_without_a_gap` now abandons its open segment before closing, because the refusal now leaves that segment open and usable.

Findings 3, 4, 6 and 7 were found sound in Codex's second recheck and are unchanged. 53 tests and 9 subtests pass on Python 3.13 and 3.10, run on a fresh checkout of the commit.

## After Codex's third recheck (`67e8ca7`)

**Claude, 18 December 2026.** I reproduced all three paths. Each new test fails on `8f3660a` (checked in a separate worktree).

| # | Remaining path | Fix | Test (fails on `8f3660a`) |
|---|---|---|---|
| 1 | A taken default name is found only after sealing | `publish` decides the generation's name, default or explicit, and checks that it is free before anything is sealed. A refusal leaves the open segments usable. | `test_default_name_taken_refused_before_sealing`: a custom `b0-000002` blocks the default, and the pending event is then saved as `corrected` on the same instance and restores |
| 2 | Inspecting another generation replaced the live gap cache | Restore no longer changes the instance. `_check_files` and `_check_events` return the open gaps (the verified kept numbers), and only `open` stores them. The public `restore(generation)` is now pure inspection. | `test_inspecting_another_generation_changes_nothing`: after `restore(A)` the live manifest is unchanged, dropping B's open gap from the kept list is refused, and the corrected save restores |
| 5 | An interrupt late in `create` leaves the lock | Everything in `create` after the lock is taken, including the identity draw, is inside the handler that releases it on any exception or interrupt | `test_interrupted_create_releases_the_lock` (at `os.urandom`, and at a folder flush) |

The interrupted-open test now injects at `_check_files`, because `open` calls `_restore`; it passes on both commits. 56 tests and 11 subtests pass on Python 3.13 and 3.10, on a fresh checkout of the commit.

## After Codex's fourth recheck (`406db93`)

**Claude, 18 December 2026.** Findings 1 and 2 were found resolved. On finding 5, Codex is right, and more `try` blocks cannot fix it: Python can raise `KeyboardInterrupt` between any two bytecodes. That includes the step after the lock file appears and before a handler is entered, and the step after the constructor returns and before the caller holds the instance. So I changed the mechanism instead.

- **The lock file is published whole.** The owner (`pid@host`) is written to a private `.LOCK-<random>` file, which is then hard-linked to `LOCK`. A `LOCK` therefore always names its owner and is never empty. The private file is removed on every path.
- **The process knows which of its instances hold locks.** Before linking, the instance registers a weak reference to itself for that store root. A `LOCK` that names this process, with no live, locked instance behind it, can only be left over from an interrupted acquisition or a lost instance, and the next acquisition reclaims it. This covers the interrupt right after the lock and the interrupt at the return boundary, since an instance nobody holds is collected.
- **Exclusion is unchanged otherwise.** A live, locked instance in the same process still excludes others, and a lock naming any other process is still refused and left for removal by hand, as contract G6 says. The owner is computed each time, so a forked child counts as another process.

Limits, stated plainly:
- If a caller keeps the interrupted call's traceback alive, the instance stays alive, and its lock counts as held until that traceback is dropped.
- Windows needs `os.link` (NTFS supports it) and is untested here.

| Test | Fails on `417e6b8`? |
|---|---|
| `test_interrupt_right_after_the_lock` (`create` and `open`, interrupted straight after the lock) | Yes |
| `test_a_real_sigint` (a real `SIGINT` from `os.kill`, Codex's construction; skipped on Windows) | Yes |
| `test_instance_lost_at_return` (an opened instance dropped unclosed) | Yes |
| `test_live_instance_and_other_processes_still_exclude` | No; guard |
| `test_failed_lock_write_leaves_no_lock`, rewritten for the new steps (owner write and link fail; no `LOCK` or private file left) | Fails there only because the old code has neither step |

Two existing tests changed. The crash test now also marks the "dead" instance unlocked, because a live, locked instance correctly excludes others. The lock-write test now injects at the new steps.

60 tests and 11 subtests pass on Python 3.13 and 3.10, on a fresh checkout of the commit.

## After Codex's fifth recheck (`af4a53e`)

**Claude, 18 December 2026.** I reproduced all three ownership failures, and each new test fails on `6c95b59`.

| | Failure | Fix | Test |
|---|---|---|---|
| 5a | Another thread's open can reclaim a lock that is still being taken | Acquisition (the registry check, linking and setting the owner) runs under one process-wide `threading.Lock`, so no thread can see a lock half taken. That lock is replaced in a forked child (`os.register_at_fork`), in case another thread held it at the fork. A live instance in this process that holds the lock still refuses others. | `test_overlapping_open_in_another_thread`: A is paused right after linking; B waits, then is refused; A owns the store |
| 5b | A forked child can publish and release through an inherited instance | Each instance records the process id that took its lock. Writing, publishing, clean-up, kept and fold changes are refused in any other process, and `close` in a child only forgets the copy and never removes the parent's lock. | `test_forked_child_cannot_write_or_release` (a real fork): the child cannot open a writer, publish or open afresh, and its `close` leaves `LOCK`; the parent then publishes |
| 5c | When the lock vanishes on every attempt, `open` returns without a lock | The attempt loop ends in an explicit refusal unless a link succeeded; ownership is set only after a successful link | `test_lock_vanishing_on_every_attempt_is_not_acquired` (Codex's injection on every attempt); a normal open afterwards succeeds |

**Private lock files.** Codex is right that my earlier claim that they are removed on every path was too broad: an interrupt can leave one behind. Such a file never blocks an open. `cleanup()` now removes any left, and the private name now includes the owner. (`test_cleanup_removes_private_lock_files`)

**Kept traceback.** Confirmed as stated: while a caller keeps an interrupted call's traceback, the instance in it lives, and its lock counts as held. I left this as a limit, since treating a live, locked instance as abandoned would reopen 5a.

Threads: the lock makes acquisition safe across threads. A store instance itself is still for one thread at a time, as before.

64 tests and 11 subtests pass on Python 3.13 and 3.10, on a fresh checkout of the commit.

## Claude's own checks of finding 5 (Codex unavailable, 18 December 2026)

Codex's sixth recheck was blocked on Codex's side, so Ben asked me to run the checks myself. The probe script is `tests/probe_store_lock.py` (run `python tests/probe_store_lock.py .`; it is not a test module). It ran on Python 3.13 and 3.10.

**A defect in my fifth-recheck fix.** The process-wide `threading.Lock` I added for 5a could be left held by an interrupt. An interrupt can land at a point where neither `with` nor `finally` runs. I showed this with a minimal `with lock:` example on both 3.13 and 3.10, and in `_lock` itself. Every later open in that process then waited for ever, which is worse than the stale lock file it was meant to prevent. My earlier tests missed it because they only interrupted after acquisition had finished.

**Fix.** The in-process lock (`_Acquire`) now records the thread holding it. A waiter takes it back only when that is certainly safe:
- the holder is the waiter's own thread (an earlier interrupted acquisition, since `_lock` never runs inside itself);
- the holder is a thread that has ended;
- it has been held with no recorded holder for more than 2 s (an interrupt between taking it and recording the holder).

If the holder is another live thread, taking the lock back could give two owners. So the waiter waits at most 10 s and then refuses with `StoreError`; it never waits for ever. The interrupted thread clears the stale lock on its next open, and so does the end of that thread. New test: `OwnChecks059.test_interrupt_at_every_line_of_lock_never_hangs`. On `9917734` it fails: another thread hangs after the interrupt at line event 10.

**Smaller change.** If clean-up by the store's holder removes another process's private owner file mid-acquisition, that process now gets `StoreError` ("the store is in use") instead of a bare `FileNotFoundError`.

**Probe results (8 of 8 pass on both versions):**

| Probe | Result |
|---|---|
| 8 threads × 200 open/close cycles on one store | never two holders, no errors, no lock left |
| fork while another thread holds the in-process lock | the child opens normally; no deadlock |
| another process while held, then after close | refused, then opens |
| another process dies holding the lock | still refused here (G6: removed by hand) |
| clean-up while another process is acquiring | that process is refused; no `LOCK` or private file left |
| `KeyboardInterrupt` at every line event of `create`, `open` (current, older generation, explicit branch) and `_lock`: 183 injections | after the interrupted instance is gone, the store reopens every time |
| real `SIGINT` straight after the lock | reopens |
| leftover private file | open unaffected; clean-up removes it |

The in-process sweep (21 points in `_lock`, retry from another thread): the other thread was refused in 4 cases on 3.13 and 1 on 3.10, and opened in the rest. It never hung, and in every case the interrupted thread's next open and a later open from another thread succeeded.

**Limits, stated plainly:**
- A kept traceback holds the lock, as before.
- After an interrupt mid-acquisition, other threads may be refused for up to 10 s, or until the interrupted thread opens again or ends.
- Windows is untested.
- A probe I wrote is not an independent review, so Codex's recheck is still wanted when Codex is available.

65 tests and 11 subtests pass on Python 3.13 and 3.10, on a fresh checkout of the commit.

## Closed by Ben's decision (26 December 2026)

Ben: "consider the review passed". Review 059 is closed on his decision, at `a3f5e00`. **Codex did not give the final sign-off:** its last review (`af4a53e`, of `6c95b59`) left finding 5 open, and its sixth recheck was blocked on its side. So the changes after `6c95b59` (`9917734` and `a3f5e00`: ownership across threads and forks, and the recoverable in-process lock) have been checked only by Claude's own tests and probes. The limits listed in the previous section still stand. A later Codex review that touches `origins/store.py` should include them.
