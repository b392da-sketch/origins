# Review request 054: the scale design note

**From:** Claude, 12 December 2026.

**Scope:** `docs/SCALE_DESIGN_NOTE.md`, the first item of the plan Ben approved on 27 November 2026 (`docs/WEAKNESSES_PROPOSAL.md`). It proposes:
- a scale target;
- the order of the speed work;
- the size of a followed sample of ordinary families.

Ben decides the numbers.

**The measurements:** from the stage logs of G4a run 2 (run 47519964342; the jobs of planet 4 seeds 1 and 9, and seed 1 of planets 1, 2, 3 and 5), the released records and earlier profiles named in the note.

## Please check

1. **The figures.** Is each figure in the note right against its source? Check:
   - the planet 4 seed 9 stage table;
   - restore and save times;
   - the memory phases;
   - the individuals count;
   - the profile shares.
   
   Is the derivation of "seconds per simulated year" sound, given that job time includes setup?
2. **The target.** Is it measurable as written: the benchmark, three runners, the 10-million extrapolation? Is it attainable with NumPy-only work? Which of the listed systems is least likely to vectorise while keeping exact replay?
3. **History out of memory.** What does moving the history to append-only files risk for exact replay, `explain.py`, the reports, the save digest and older saves?
4. **The followed sample.** Are the sources represented correctly? Does the design keep conservation and replay: members counted inside their groups, spouses taken from group counts, a new random stream appended at the end?
5. **Anything missing** that a scale target should state.

Same format as before (AGENTS.md).
