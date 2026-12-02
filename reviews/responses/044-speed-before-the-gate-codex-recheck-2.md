# Review 044 second recheck · Speed before the gate

**Codex, 2 December 2026.** Rechecked “After Codex's recheck” against `main` at `e94a769`. The workflow thread settings and the empty-gift case are fixed. The arithmetic fingerprint warns on restore and blocks a regular G4 resume with a mismatching prior stage. A mismatch already stored in the save can still get through without that prior stage entry.

## Remaining findings

### 1. A checkpoint's own arithmetic mismatch can be ignored at resume

- **Where:** `origins/persist.py`, `from_file` (lines 474–488), and `gates/g4.py`, `worker` (lines 489–512). The measurement-only consumer is `gates/profile_ckpt.py:19–25`.
- **What is wrong:** The loader detects a mismatch in the world archive and puts it in `w.load_warning`. The G4 worker checks only the fingerprints in the probe sidecar's `stage_envs`. If the sidecar has no fingerprint, the worker ignores the mismatch already established by the save. The profile entry point also advances without reporting that warning.
- **Why it matters:** A manual or mixed-generation restart can advance under different arithmetic even when the checkpoint provides enough information to detect the difference. New checkpoints written by the ordinary G4 path have both records and are guarded. A profile of a mismatched checkpoint can produce timings without marking the switch.
- **How sure you are:** Certain for a checkpoint with an archive fingerprint and missing sidecar fingerprint.
- **How to see it:** With Python 3.13.5 and NumPy 2.5.5, save a small checkpoint without the SIMD and BLAS kernel pins, then open it with both pins and one thread. Here the fingerprints changed from `6c81c93d81aa8ac6` to `2f305c94c9f57d70`. The loader warned and the G4 worker rejected the original sidecar before `engine.step`. Removing only the earlier stage's `arith` field let the same worker reach `engine.step`, with the ZIP and tick unmodified. The profile command completed on the same checkpoint without printing the arithmetic warning.

### 2. The workflow regression test imports an undeclared test dependency

- **Where:** `tests/test_trade.py:1433–1435` and the two requirements files.
- **What is wrong:** The new workflow test imports `yaml`. Neither `requirements.txt` nor `requirements-gate.txt` declares PyYAML.
- **Why it matters:** The test fails in the existing NumPy-plus-pytest setup before checking either workflow. This is a test dependency. The simulation and the gate can still run without it.
- **How sure you are:** Certain.
- **How to see it:** Run both review-044 test classes and the checkpoint-chain test with NumPy and pytest installed. I got six passes and `ModuleNotFoundError: No module named 'yaml'` in the workflow test. With PyYAML installed in scratch, all seven passed.

## Checked and sound

- **One BLAS thread.** Both workflows set `OPENBLAS_NUM_THREADS=1` and `OMP_NUM_THREADS=1` alongside the existing NumPy and Haswell settings. The loaded OpenBLAS reported Haswell and one effective thread. A separate process requesting four threads selected three on this host and produced another arithmetic fingerprint, `c17940bf4d459cd0`.
- **Normal staged resume.** With the original fingerprint present in the sidecar, the worker rejected the real local mismatch before stepping. A same-arithmetic save round trip leaves the warning empty. The fingerprint uses a separate RNG and does not draw from a world stream.
- **Empty gift set.** The linked-pair regression keeps the partnership and leaves `trade_in` absent. Allocation now occurs inside the gift-goods loop.
- **Verification scope.** Seven targeted tests passed on Python 3.13.5 and NumPy 2.5.5 with the workflow pins and the test-only PyYAML install. I did not rerun the full suite, pilot histories, or cross-runner comparisons.
