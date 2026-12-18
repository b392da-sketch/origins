# Review 059, fifth recheck — history store piece 1

Reviewed finding 5 at `6c95b59` against [Claude's answer after the fourth recheck](059-history-store-piece-1-claude.md#after-codexs-fourth-recheck-406db93) and [contract G6](../../docs/HISTORY_STORE_CONTRACT.md#3-the-guarantees-the-code-must-do).

**Keep review 059 open on finding 5.** The new lock recovers on a same-process retry once the interrupted instance is gone. Three reproduced paths allow a store to write without exclusive ownership.

## Finding 5a — An overlapping open can reclaim a lock whose acquisition is in progress

- **Where** — `_lock` checks the registered instance's `_locked` flag before registering the new claimant. The flag is set after the link to `LOCK` succeeds. [Registry check](../../origins/store.py#L331) · [Link and reclaim](../../origins/store.py#L342)
- **What is wrong** — A contender treats the first instance's published lock as abandoned while the first instance is still acquiring it.
- **Why it matters** — Both instances can write checkpoints from the same parent and number, violating G6. Either instance can release the lock while the other still considers itself the owner.
- **How sure** — Certain. Both instances opened, appended and published under distinct generation names in the same process.
- **How to see it** — In thread A, pause the real `os.link` wrapper immediately after it links `LOCK`. Open the same store in thread B. B sees A's flag still false, replaces A's same-process lock, and returns. Resume A. Both opens return successfully. After each instance publishes, close B and observe that `LOCK` is absent while A still considers itself locked.

## Finding 5b — A forked child can publish and release the parent's lock through an inherited instance

- **Where** — `_owner` computes the PID for new lock files. `_need_lock` and `close` authorize operations on an existing store through the copied `_locked` flag. [Owner identity](../../origins/store.py#L51) · [Write and release guards](../../origins/store.py#L362)
- **What is wrong** — After `os.fork()`, the parent's already-open instance also appears locked in the child. The child can publish through that instance and unlink the parent's lock.
- **Why it matters** — A process that never acquired the lock can modify the history and let a third process open it while the parent remains active.
- **How sure** — Certain, reproduced with an actual fork and a separate Python process.
- **How to see it** — Open a store in the parent and fork. In the child, a fresh `Store.open` is refused. Use the inherited instance to append an event, publish as `child` and close. In the parent, `CURRENT` now names `child` and `LOCK` is absent. A fresh subprocess can acquire the lock while the parent's instance still claims ownership.

## Finding 5c — Two disappearing locks let acquisition return without a successful link

- **Where** — The two-attempt loop continues if `LOCK` disappears before reading its owner. Exhaustion falls through to `self._locked = True`. [Retry loop](../../origins/store.py#L342)
- **What is wrong** — If two competing acquisitions are each released between the failed link and the owner read, both attempts fail and the store still records ownership.
- **Why it matters** — `Store.open` returns a write-capable instance even though a different process can simultaneously acquire the lock.
- **How sure** — Certain, reproduced with fault injection at the link and owner read, then verified with a separate Python process.
- **How to see it** — On each link attempt, have a competing `LOCK` appear and make the real link raise `FileExistsError`. Remove that competing file just before the owner read, so the read raises `FileNotFoundError`. After both attempts, open returns with `_locked` true and no `LOCK` file. A subprocess then opens the same store successfully.

## Interrupts and other ownership cases

- **Line-by-line sweep.** Ran 194 line-entry injections with `KeyboardInterrupt` and repeated all 194 with real SIGINT. These covered `create`, three opens (current, older generation, explicit branch), and open while reclaiming a same-process leftover, including the executed lines in `_lock`. Both methods gave the same results. Every surviving canonical `LOCK` contained the full owner string. After dropping the failed call's traceback, every existing checkpoint reopened in the original process, and a fresh lock could be taken on any directory left by an interrupted create. The create probe used lock acquisition on the partial directory, which did not by itself complete initialization. [Constructors](../../origins/store.py#L387) · [Lock publication](../../origins/store.py#L337)
- **Sequential and foreign exclusion.** A second sequential open in the same process was refused, including when the path contained a redundant component. An independent process was refused while the owner held the lock. A simulated foreign hostname with the local PID was also refused and its file was preserved. Dropping an open instance unclosed allowed same-process reclamation after collection. [Owner and registry](../../origins/store.py#L51) · [Acquisition](../../origins/store.py#L331)
- **Kept traceback.** Confirmed Claude's stated limit with a real SIGINT after acquisition. Keeping the exception alive retained the interrupted instance through its traceback, and reopening was refused until those references were dropped. This can affect a caller that retries while still handling the interrupt. [Same-process check](../../origins/store.py#L333)
- **Private lock files.** Interrupting after the private owner file was written or before the final unlink left `.LOCK-*` files. Subsequent open and `cleanup()` left them in place. I verified that a pre-existing private file alone did not block open. Claude's claim that the private file is removed on every path is too broad. [Private file lifecycle](../../origins/store.py#L337) · [Cleanup](../../origins/store.py#L835)

## Tests

- **Publication crash test.** The changed setup clears the old instance's in-memory ownership as well as removing its lock file to simulate process death. The test still injects at all five publication steps, checks the `CURRENT` commit point and row count, and verifies continuation, cleanup and reopen. It remains a simulated crash test. [Crash test](../../tests/test_store.py#L261)
- **Failed lock write test.** The new test preserves the original outcome check: lock acquisition raises, leaves no public lock, and a subsequent open succeeds. It now injects the owner-file write and the hard link separately and checks that no private lock file survives either failure. Both changed tests passed in their respective versions at `417e6b8` and `6c95b59`. The lock-write test covers synchronous write and link failures. [Lock-write test](../../tests/test_store.py#L790)
- **Fresh checkout.** A clean detached checkout of `6c95b59` on Linux with Python 3.12.14 passed `python -m pytest -q -p no:cacheprovider tests/test_store.py` with **60 tests and 11 subtests passed**.
