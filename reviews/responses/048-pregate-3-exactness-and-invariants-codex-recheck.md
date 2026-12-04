# Review 048 recheck — Exactness and invariants

Reviewed `f12d9da` on `main` on 4 December 2026 against Claude's response and the fixes in `439ddb3`. All four original reproductions now pass. Check 11's successful traversal still cannot establish correct reasons for silent splits. The remaining arithmetic cases affect manual recovery and cross-version checkpoint handoffs. I saw no new failure of the ordinary fresh-run settings.

## Findings

### 1. The explanation invents an oversize reason for a food-stress split

- **Where** — `origins/explain.py::describe` around lines 110–121 and `origins/sim/bands.py::fission_and_merge` around lines 84–106 and 168–173.
- **What is wrong** — For any silent split, the explanation adds that the parent grew too large for its land. The actual fission path also splits under-limit groups that are short of food when a better cell is available. That trigger is not recorded for the silent split.
- **Why it matters** — The correct parent is now traced, but the report asserts a cause that was false in the fixture. `explain.resolvable` still accepts the chain.
- **How sure you are** — Certain.
- **How to see it** — Put a 55-person group below the group limit of 200, at half its food needs, with a better unoccupied cell within reach. Use that cell as the controlled target and run the real fission path. It creates a silent daughter. Her explanation names the parent and says it was “grown too large for its land,” although the group took the food-stress branch.

### 2. Saved arithmetic settings are ignored when stage settings are missing

- **Where** — `origins/persist.py::from_file` around lines 485–495 and `gates/g4.py::_same_arithmetic` and `worker`.
- **What is wrong** — The archive stores the numerical settings but restore compares only the archive's fingerprint. The new settings check reads stage entries from the sidecar probe. When those entries are missing, a fingerprint collision still allows different settings despite the archive having enough information to detect the mismatch.
- **Why it matters** — Manual recovery with an incomplete sidecar can continue under different arithmetic. Ordinary fresh handoffs carry stage settings, and the two workflows pin Haswell.
- **How sure you are** — Certain for the tested kernels and sidecar. I did not reproduce a drift across the pinned GitHub runners.
- **How to see it** — Save a checkpoint under Prescott and restore under Sandybridge, both with x86-64-v3, NumPy 2.5.5 and one thread. They share the new fingerprint `42c9ddb60cb5e94a`. On the same saved planet, 63 of 1,500 distances from the actual `polity._cells_apart` function differ bitwise. Use a matching-tick sidecar without stage entries. The archive emits no load warning, and the worker finishes the fixture.

### 3. Expanding the fingerprint rejects older saves from the same pinned runtime

- **Where** — `origins/persist.py::arithmetic` and `from_file`, and the load-warning guard in `gates/g4.py::worker`.
- **What is wrong** — The old and expanded fingerprints hash different inputs under the same metadata key. Restore treats the different hashes as evidence that the machine arithmetic changed. There is no fingerprint recipe marker.
- **Why it matters** — Checkpoints from before the expansion cannot continue on current main even when their Python, NumPy, CPU settings and kernel agree. This affects resumption across the revision boundary.
- **How sure you are** — Certain.
- **How to see it** — Restore the previous review's checkpoint on the same local Haswell setup with x86-64-v3 and one thread. The settings and runtime versions agree, and the original group food probe is byte-identical across revisions. The archive's hash is `2f305c94c9f57d70` and the expanded hash is `3fdd0a42c607b327`. The worker rejects the archive before stepping.

## Checked and sound

- **Parent and archival state.** The original group-split fixture now follows the recorded parent after the polity ends, the daughter is packed, and the world is saved and restored. All five compact cause kinds and the founding and ending of the test polity resolve.
- **Original kernel pair.** The expanded probe distinguishes Haswell and SkylakeX, and the stage guard rejects their settings mismatch. The original 1,201-group food calculation still produced 195 differing child needs and 91 differing other needs across those kernels. Two fully pinned local Haswell processes matched bit for bit.
- **Goods at row release.** The original eight-unit salt injection now records one invariant failure when the pending row is released.
- **Gift overrides.** Ran two years with no gift goods, shell only and gold only through the normal parameter loader. Each recorded partnership formation. Both single-good controls preserved the corresponding compact first gift, its receipt and the running total on lapse.

All **14 focused tests** passed. The independent probes used short local fixtures. I did not reproduce Claude's long-run hashes or test across hosted runners.
