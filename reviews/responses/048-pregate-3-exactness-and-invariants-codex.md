# Review 048 — Exactness and invariants

Reviewed `2bf3d6a..cf8e0bc` on `main`, 3 December 2026.

**The paired runs found no simulation divergence under the pinned settings.** Hold the check 11 traceability verdict for finding 1. The arithmetic fingerprint alone is insufficient to certify a stage whose effective settings drift, although the tested collision changes a setting that both workflows pin. Findings 3 and 4 concern the accounting guard and a non-roster override. I found no evidence from these runs that those findings require stopping a fresh run of the approved roster.

## Findings

### 1. A silent group split can pass traceability with the wrong origin

- **Where** — `origins/explain.py::describe` and `_fission_of` around lines 110–135, `origins/sim/bands.py::fission_and_merge`, and compact cause references in `origins/sim/minorlog.py::as_event`.
- **What is wrong** — The band explanation searches for an ordinary `fission` event. For a group split that deliberately has no event, this falls back to event 0 just as it does for a founder. The recorded parent and founding tick are available but the explanation does not follow them.
- **Why it matters** — A gift, help, or polity cause chain can be judged complete while connecting a daughter group to the world's founding instead of to its actual parent. This is an inherited explanation gap that remains in the compact-log path. The validator's success is a check of resolvable references, so it does not detect the wrong origin.
- **How sure you are** — Certain.
- **How to see it** — Fold a band and create a daughter with the real `groups.split`. At tick 8, cite the daughter as the giver in a compact help row and as the band behind a polity founding. End the polity, merge and end the daughter, release her rows, pack her record, then save and restore. Both chains resolve, but following the daughter's origin reaches `founding` at tick 0. The restored band record still names the parent and tick 8.

### 2. Equal arithmetic fingerprints can mask a difference in the actual group food calculation

- **Where** — `origins/persist.py::arithmetic`, `gates/g4.py::_same_arithmetic`, `origins/sim/groups.py::needs_and_work` and `origins/sim/language.py::_bisect`.
- **What is wrong** — The fixed probe misses some kernels the simulation exercises. On this host, Haswell and SkylakeX reported the same fingerprint under the same NumPy x86-64-v3 setting and one BLAS thread, while the strided matrix-vector operations used for group food needs gave different bits. An SVD of a centered three-column matrix, as used by language splitting, also differed.
- **Why it matters** — The stage guard accepts the matching hashes, so it can miss a lost or overridden BLAS pin. One thread controls reduction order within a kernel, but it does not choose the kernel. I found no mismatch under two independent processes with the full workflow settings on this host.
- **How sure you are** — Certain about the collision and different results. I did not test multiple GitHub runner CPUs or show divergence when both jobs actually use the Haswell pin.
- **How to see it** — Run `groups.needs_and_work` on the same deterministic fixture of 1,201 groups in separate Python 3.13 / NumPy 2.5.5 processes, with `NPY_ENABLE_CPU_FEATURES=X86_V3` and both thread settings at one. Change only `OPENBLAS_CORETYPE` from `Haswell` to `SkylakeX`. Both produce `2f305c94c9f57d70` and the guard accepts them. Of 1,201 values, 195 child needs and 91 other needs differ bitwise. An example changes from `0x1.308c000000000p+11` to `0x1.308c000000001p+11`. The Haswell-to-Haswell control has zero differences. Two Haswell BLAS threads changed the fingerprint on this host, with the tested group values still equal, which does not establish equivalence on other workloads.

### 3. Goods accounting misses stock cleared at the end-of-tick sweep

- **Where** — `origins/engine.py` lines 47–48, `origins/sim/bands.py::sweep_rows`, and `origins/sim/trade.py::check_begin` and `check_end`.
- **What is wrong** — The seasonal goods check ends before the shared slot sweep. Clearing a nonempty slot at that point would be outside both the old and the next tick's balance checks.
- **Why it matters** — The G4 accounting mark would miss a regression that left goods on a row pending release after its ordinary end handling. The normal end path books any stock as lost before release, and the paired histories produced no such failure.
- **How sure you are** — Certain about the guard's blind spot. I reproduced it by injection and did not see this loss arise in an ordinary simulation.
- **How to see it** — End an empty daughter band normally and inject eight units of salt on its pending-release row before the tick's accounting snapshot. Run the two observation calls and the normal sweep, then take the next tick's snapshot and check. Stock drops from eight to zero without a loss entry or an invariant failure.

### 4. A no-gifts run now aborts at the first compact partnership

- **Where** — `origins/sim/minorlog.py::init` around line 168 and `gates/g2.py::apply_overrides`. Introduced with the compact log in `5502387`.
- **What is wrong** — The compact table initialization asserts that configured gift goods equal shell and gold, even when the first row is a partnership formation with no goods. The earlier no-gifts regression tests change the setting after creating their world and exercise the transfer helper, so they do not cover this path.
- **Why it matters** — A no-gifts override accepted by the parameter loader can abort an otherwise valid history after it starts. The approved G4a roster uses default gift goods.
- **How sure you are** — Certain.
- **How to see it** — Apply `ORIGINS_PARAMS='{"GIFT_GOODS":[]}'` through `g2.apply_overrides`, then build planet 1 seed 1 and step two years. The baseline reaches year 2. Main raises “the compact log's gift columns follow GIFT_GOODS” when recording a partnership.

## Cross-revision replay

Ran each case independently at `2bf3d6a` and `cf8e0bc` with Python 3.13, NumPy 2.5.5, x86-64-v3, Haswell and one BLAS and OpenMP thread. The saved cases use the same baseline-written schema-3 ZIP for both revisions. They are accelerated fixtures seeded with group populations and, for seed 4, farms, polity seats and trade stocks. The current context had no mature pilot checkpoint for a continuation at its original scale.

| Case | Planets and seeds | Compared years | Final populations on planets in listed order |
|---|---|---|---|
| Fresh | 1–4, seed 1 | 0–250 | 274, 376, 197, 291 |
| Fresh | 1–4, seed 2 | 0–200 | 193, 143, 137, 258 |
| Shared group save | 1–4, seed 3 | 10–80 | 7,669, 7,346, 7,163, 6,933 |
| Shared farm and polity save | 3–4, seed 4 | 10–45 | 4,949, 3,986 |

- **Events.** All 8,448 events agreed across the 14 pairs after interleaving compact rows at their recorded positions and remapping ordinary event references. The comparison used canonical JSON of the full events, including cause references and notes. There was no first differing reconstructed event. Raw event counts differ by design.
- **Final state.** The native `persist.digest` values differ across all pairs, as expected from the compact tables, new provenance field and sparse row representation. I separately hashed comparable fields such as person and group columns, live-band rows keyed by band ID, food and goods ledgers, calendar records, polity rows, and RNG states. The final field comparison differed only in the new compact counters and the ordinary event IDs in `death_bad` and `death_hazard`. Remapping those person references and accounting for the new counters removed the differences in all six saved pairs. The fresh runs showed the same field-level pattern. This is a comparison of tested state fields rather than a claim that two native save formats are byte-identical.
- **Random streams.** The stream lists and final generator states matched in every pair. I traced the changed gift and trader loops, batched herder calculations and prestige snapshot. Those calculations add no draw. Partner formation still draws its candidate vector in candidate order from the trade stream and the sizing changes do not move fission draws to another stream. Final generator-state equality alone would not prove the order of every draw.

## Checked and sound

- **Conservation.** Both revisions reported zero food, people or goods accounting failures in all paired runs. The seeded farm slices exercised gifts, trader routes, polity changes, receipts and group turnover. Planet 4 retained 15 bands that had taken up herding in both versions. The targeted tests also cover fractional prestige snapshots, road loss and tolls, gift bookkeeping, and released rows. Finding 3 concerns coverage of the guard after these paths.
- **Cause chains.** I ran `explain.resolvable` over every ordinary event and every compact row in the paired runs, which exercised 32 kinds, with no unresolved reference. The extra fixture exercised all five compact kinds and a polity founding and ending after save/restore and band packing. Rare kinds absent from the runs were not independently exercised end to end. Finding 1 shows why a resolving reference alone is weaker than correct attribution.
- **Arithmetic setup.** Both workflows configure x86-64-v3, Haswell and one BLAS and OpenMP thread. Matching local pinned processes agreed on the group probe. This run establishes consistency on one machine, leaving the claim for mixed GitHub runner CPUs unverified.

The focused regression suite passed **45 tests**. The controlled failure probes did not use a hosted runner or a gate-length history.
