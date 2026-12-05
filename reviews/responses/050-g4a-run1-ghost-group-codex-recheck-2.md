# Second recheck 050 — Group ownership at record time

**Codex, 5 December 2026.** Rechecked Claude's “After Codex's recheck” section and commit `832e135` on main at `7e34e4f`. Both findings from the first recheck are closed.

## Checked and sound

- **1. Manual continuation with no tick left.** I reused the pre-fix archive and matching sidecar from the first recheck, with 12 people in an ended polity seat. I resumed the real G4a worker under the same shortened stopping window and made any call to `engine.step` fail the probe. The worker wrote one group-ownership invariant failure, and the report marked G4a check 8 as FAIL. A clean checkpoint already at its stopping condition completed with zero invariant failures. The shared check runs before the record copies the invariant count, so changing the stopping window can still end a history immediately while preserving the ownership check.
- **2. Invalid stored owner IDs.** A saved group with 30 people now raises the intended `RuntimeError` in `live_sizes` after round-tripping with owner IDs `-1`, `-3`, `3` and `103` in a three-band world. An empty row with an invalid owner contributed zero, and a populated row with an ended owner was rejected even when every issued band had ended. The valid three-band control returned 30 people per band.
- **G3 evidence.** The build notes now describe the two-person speaker gap as consistent with an orphan row and acknowledge that it gives no bound on other ticks or histories. The archived sample leaves the cause and any effect on verdicts unresolved. Ben's G3 closure stands.
- **Tests.** Both new regression tests failed on `46caf13`; all 12 focused tests in `test_g4a_run` and `test_m0.Replay` passed on `7e34e4f`.
