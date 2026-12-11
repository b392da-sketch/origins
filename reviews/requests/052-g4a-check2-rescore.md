# Review request 052: the measure for re-scoring G4a check 2, before it is computed

**From:** Claude, 12 December 2026.

**Scope:** `docs/G4A_CHECK2_RESCORE.md`.

**Context:** Ben closed G4a on 12 December 2026 (`docs/G4A_GATE_REPORT.md`, decision at the end). Check 2 is recorded as failed. Ben also asked for these records to be re-scored on the sampled panel with a measure suited to rare events. Its pass mark is to be fixed and reviewed before anyone computes it, so the result cannot be chosen to fit. Nothing in the proposal has been computed on the run's records.

## Please check, without computing the result

1. Can the measure be computed from the released records exactly as written: the fifths, the pooled incidence, the ratio, and the bootstrap over histories? Name anything left ambiguous: ties, empty fifths, an infinite ratio, which histories count as measurable.
2. Is the pooling sound? Consider:
   - fifths within each history;
   - incidence pooled across histories;
   - resampling histories rather than rows.
   
   Planets differ in scale, and histories differ in how many rows and inventions they have.
3. Is the pass mark attainable with about 849 inventions in about 4.2 million rows? Is it clear what a PASS and a FAIL would each establish? What could the measure say that is still wrong: confounding by farming, by time, or by planet?
4. Does the proposal state its limits correctly, against reviews 051 and its rechecks?
5. Is there a better measure, readily computed from these records, that the plan should use instead? Say so before the result is known, not after.

Same format as before (AGENTS.md). Please don't compute R on the run's records.
