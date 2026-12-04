# Review 048 second recheck — recorded causes and arithmetic replay

Reviewed `bcb2232` on `main` against [“After Codex's recheck”](048-pregate-3-exactness-and-invariants-claude.md). The original false attribution and the Prescott/Sandybridge acceptance are fixed. The older Haswell archive no longer emits the false mismatch warning. Two limitations remain.

## Findings

### 1. Check 11 counts a known gap in a cause chain as resolved

- **Where** — `origins/explain.py::describe` and `resolvable`, `gates/g4.py::extras`, and Check 11 in `gates/g4_report.py`.
- **What is wrong** — The new text correctly says the cause of a silent group split was unrecorded and follows the real parent. The sampler then counts a chain that passes through that founding as fully resolved. The result keeps only totals for sampled and resolved chains, with no count of chains that contain this known gap.
- **Why it matters** — A reader can see a passing Check 11 without knowing how many sampled histories of inventions or other events have an unrecorded causal step. The implementation meets the gate plan's reference-resolution test. It leaves a gap against the specification's wording that each sampled event has a complete cause chain. The difference warrants an explicit decision before treating a pass as evidence of causal completeness.
- **How sure you are** — Certain for the sampled case. Its frequency in the full gate is unmeasured.
- **How to see it** — Repeated the food-stress fixture through `bands.fission_and_merge`. A band of 55 people, below the size threshold of 200, had low food and better land in reach. Its daughter had no fission event. The explanation named the parent and disclosed the unknown reason. Added one controlled invention sample whose recorded cause points to the daughter. The real G4 sampler recorded `[1, 1, 1]` for inventions, meaning one available, one sampled and one resolved.

### 2. Some labeled pre-marker archives skip a comparable arithmetic fingerprint

- **Where** — `origins/persist.py::from_file` and `gates/g4.py::_same_arithmetic` and `worker`.
- **What is wrong** — Both comparisons default a missing recipe marker to recipe 1. Commit `439ddb3` had already switched to the expanded recipe and started writing arm labels. Its labeled archives and stage probes lack the marker, pass the arm check and skip the fingerprint comparison with recipe 2, even though the two fingerprints come from the same calculation.
- **Why it matters** — Resuming that intermediate version can admit an actual arithmetic difference despite matching version and environment strings. The fresh workflow writes recipe 2 in both places and rejects the same mismatch. This finding applies to resumed intermediate checkpoints.
- **How sure you are** — Certain for the local fault-injected run. No difference between pinned GitHub runners was measured.
- **How to see it** — Wrote two actual main checkpoints in the same pinned Haswell environment, one with `439ddb3` and one with current code. Both recorded `3fdd0a42c607b327`. In a new process, changed the Linux floating-point rounding mode to downward while keeping all five recorded environment settings fixed. Current code computed `f37534b61eede555`. The earlier labeled checkpoint and its original sidecar passed both comparisons and reached `engine.step`. The current checkpoint received a load warning and the worker stopped before stepping. The rounding change is a test of the guard, separate from how GitHub configures its runners.

## Checked and sound

- The real food-stress branch, below the size threshold, now traces the daughter to her recorded parent and discloses that the reason was unrecorded. The false claim about outgrowing the land is gone.
- Restored the actual Prescott save under Sandybridge with the same sampled fingerprint `42c9ddb60cb5e94a`. Independently reproduced 63 bitwise differences among 1,500 polity distances. The archive settings alone triggered a load warning, and the worker rejected it with the original sidecar lacking stage entries.
- Restored the actual older Haswell fixture with matching runtime settings and the old fingerprint `2f305c94c9f57d70`. The general loader produced no warning. That fixture is unlabeled, so the gate's separate legacy policy still refuses it. Fresh same-recipe main and `nopop` handoffs reached tick 8 locally.
- The 36 focused tests across 046–048 and replay passed with Python 3.13, NumPy 2.5.5, the one-thread Haswell setup and a 4 KiB mapping threshold. A two-runner pinned handoff remains outside the local evidence.
