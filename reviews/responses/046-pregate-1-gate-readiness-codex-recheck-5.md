# Review 046 fifth recheck — founding-year cutoff

Reviewed `bcb2232` on `main` against [“After Codex's fourth recheck”](046-pregate-1-gate-readiness-claude.md). The finding is closed for the fresh staged G4a run.

## Checked and sound

- Reused the actual pre-fold archive from review 046's fourth recheck, with its founding-year row missing. Calling the record builder directly still reports four rows from year 70 as a whole log and puts the polity in the 0–50-year writing-tenure bin. This confirms the scope of Claude's fix.
- The archive restores with no label. With a matching-tick, matching-seed main sidecar, `g4.worker` refused it with the no-arm error before calling `engine.step`. I checked the implementation order in Git. The 40-million-row retention and folded-history handling preceded the first arm labels written by the G4 worker.
- A fresh main history carried the empty-string arm label on both sides of a handoff and resumed from tick 4 to tick 8. The 36 focused tests run for this round, including the shared legacy-rejection test, passed under the locally pinned Python 3.13 and NumPy 2.5.5 setup.

The guard covers the staged worker. Direct profiling or reporting of pre-fold archives can still reproduce the incomplete tenure comparison.
