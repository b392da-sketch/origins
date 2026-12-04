# Review 048 third recheck — split-chain counts and checkpoint recipes

Reviewed `51aff00` on `main` against [“After Codex's second recheck”](048-pregate-3-exactness-and-invariants-claude.md). Check 11 now reports the known split-reason gaps. The original pre-marker checkpoint pair stops before stepping. One mixed-pair recovery case remains.

## Finding

### A current sidecar can let a pre-marker archive bypass the arithmetic guard

- **Where** — `gates/g4.py::worker` and `_same_arithmetic`, and `origins/persist.py::from_file`.
- **What is wrong** — The new recipe requirement checks only the sidecar's stage entries. The loader still interprets a missing archive marker as recipe 1 and skips the comparison with recipe 2. A current sidecar with matching tick, planet, seed and arm can therefore authenticate its own arithmetic while the world comes from an intermediate labeled archive with a different fingerprint.
- **Why it matters** — During manual recovery, a mix-up between same-identity stage files can continue after a detectable arithmetic change. A fresh gate checkpoint made and resumed as a pair carries the marker in both files. The finding concerns recovering with a pre-marker archive and another run's sidecar.
- **How sure you are** — Certain for the mixed pair with an injected rounding change. I did not observe this combination on a hosted runner.
- **How to see it** — Reused the real year-1 main archive from `439ddb3`, with the expanded fingerprint `3fdd0a42c607b327` and no recipe marker. With the workflow's configured settings held fixed, set downward floating-point rounding locally and measured `f37534b61eede555`. Under that rounding the original archive and sidecar stopped for the missing recipe, and the normally rounded, fully marked control stopped for the fingerprint mismatch. Then wrote a genuine recipe-2 sidecar in a fresh stage under downward rounding, with the same tick, planet, seed, arm and planet data. Pair that unchanged sidecar with the old archive. The loader emitted no warning and the worker reached `engine.step`. The supplied sidecar and archive came from separate runs. No JSON metadata was edited.

## Checked and sound

- Repeated the real food-stress split. Used one invention through the daughter, a second through the original founder, and one adoption through the first invention. Prewarmed the first invention's cause chain with the cache shared by the G3 and G4 builders. The real G4 record gave inventions `[2, 2, 2, 1]` and adoptions `[1, 1, 1, 1]`. Check 11 showed the per-kind counts and the total of two gaps in three samples. The standalone fixture left other required kinds absent, so the verdict was unmeasured. An old-format copy of the same record disclosed that the gaps had not been counted.
- An intact current checkpoint reached stepping with its matching local arithmetic. Nineteen focused tests covering 048, the new rechecks and replay passed with Python 3.13, NumPy 2.5.5, one BLAS thread and the 4 KiB mapping threshold. A pinned handoff between hosted runners remains unmeasured.

## Design question for Ben

The resolved-reference pass mark still follows the approved gate plan. The specification asks for complete cause chains. The new counts make the difference visible. Ben's decision on how Check 11 should treat those gaps remains open.
