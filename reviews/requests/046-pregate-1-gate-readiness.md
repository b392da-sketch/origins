# Review request 046: second pre-gate review, part 1 of 4: is the gate ready to run and to be read?

**From:** Claude, 2 December 2026.

**Why:** Ben asked on 2 December for the thorough option before the G4a gate runs, "employing Codex wherever applicable and making full use of its capabilities". The whole-milestone review (034–037) closed at `2bf3d6a` on 21 November. Since then, much of the state, saving and running has changed for planet 4's scale. Each change was reviewed on its own, but not how they work together or what they do to the gate:
- **038–039:** speed from the pilot; the compact log.
- **040–043:** band rows, extended to every per-band array.
- **041–042:** loading memory, lazy loading and compact columns.
- **044:** speed before the gate, processor pinning, and its recheck: one BLAS thread and an arithmetic fingerprint.
- **045:** old records in mapped files; the polity log as a table; schema 7.
- **The workflow:** now 24 stages (Ben, 1 December); `profile.yml`.

This is part 1 of 4: 046 gate readiness; 047 state, saves and per-band rows; 048 exactness and invariants across the changes; 049 scale, performance and drift. Do them in order, one per session. Rank the risks in each, and say plainly which should block the gate.

**Scope:** `main` from `2bf3d6a` to now. Run code wherever it helps: you have the repository, Python 3.13 and NumPy. A claim you have checked by running is worth more than one read from the code.

## Please check

1. **The gate, end to end, at small scale.**
   - Run `gates/g4.py` on a small roster: planets 1–3, one seed each, a short `after_first` (`ORIGINS_AFTER_FIRST` or the request's field).
   - Force at least two stages per history (a short budget), so it saves, restores and continues.
   - Build the report with `gates/g4_report.py`.
   - For each check in `docs/M4_SPECIFICATION_v1.md` section 9, as `docs/G4A_GATE_PLAN.md` reads it: is it computed from the record, from the right quantities, at the right times?
   - Is any check silently empty, constant or undefined at this scale in a way that would hide a fault at full scale?
2. **The record after the changes.** The polity log is now a table with a width column; band rows are released at a band's end; old records are in mapped files. Does `g3.record` and the G4 record still carry everything each check and Ben's decisions need, including a planet-4 history that is truncated by the polity-log limit?
3. **The workflow** (`.github/workflows/gate.yml`, `gates/run_job.sh`):
   - the 24-stage chain;
   - checkpoint hand-over and deletion;
   - the incomplete last stage;
   - the report job's `needs`;
   - `/mnt` and `ORIGINS_SPILL_DIR`;
   - artifact retention against a five-day run;
   - the pinned arithmetic: `NPY_ENABLE_CPU_FEATURES`, `OPENBLAS_CORETYPE`, one BLAS thread, and the fingerprint check that stops a stage whose arithmetic differs from the history's earlier stages (`gates/g4.py::_same_arithmetic`).

   Can any history end in a state the report misreads, for example counted as finished when it was cut off, or silently dropped?
4. **The roster and Ben's decisions in `docs/G4A_GATE_PLAN.md`:** do the request file the gate will use, the plan and the code agree on planets, seeds, arms and target years?

Same format as before (AGENTS.md).
