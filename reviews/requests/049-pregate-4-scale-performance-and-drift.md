# Review request 049: second pre-gate review, part 4 of 4: scale, performance and drift

**From:** Claude, 2 December 2026. Part 4 of 4 (see 046; scope: `main` from `2bf3d6a`).

**What the pilots measured:** planet 4 alone, pilots 6a/6b, 7 and 9 on GitHub runners, logs in the gate runs named in `docs/G4A_GATE_PLAN.md` and `docs/M4_BUILD_NOTES.md`. Pilot 9 (current code, 15 stages) reached year 11,113, about 250 years a stage at the end. Near year 11,000 it held 6.1 GB of memory that cannot be dropped, 9.2 GB available and 14.2 GB in mapped files, with 65 GB of disk free; saving and restoring took about 25 minutes a stage. A profile from year 9,657 (`profile.yml`) put trade at 22%, technology 16%, conflict 15%, polity 11%, partnerships 10% and fission 9%.

## Please check

1. **Will the full gate finish?**
   - Memory: the peaks while saving and restoring, as they grow with the record; the final record's `g3.record` and `json.dumps`.
   - Disk: mapped files with their reserved capacity, the checkpoint, and the record, against a standard runner.
   - Time: per stage, against the 24-stage limit and the five-day run.

   Use the pilot logs, and measure what you can locally on the largest world you can build. Say what would fail first, and when.
2. **Waste in the record or the saves** that grows with the history and could be trimmed without losing anything a check needs.
3. **Drift between documents and code.** Check:
   - `CLAUDE.md`;
   - `docs/G4A_GATE_PLAN.md`;
   - `docs/M4_BUILD_NOTES.md`, including the unexpected-behaviour log CLAUDE.md requires;
   - `docs/M4_SPECIFICATION_v1.md`;
   - `docs/WEAKNESSES_PROPOSAL.md`;
   - the review answers since 038.

   Against the code: anything a document claims that the code no longer does, or the reverse.
4. **Anything else** you would want settled before spending five days of runners on the gate.

Rank the risks across all four parts if you can (046–049), and say which should block the gate. Same format as before (AGENTS.md).
