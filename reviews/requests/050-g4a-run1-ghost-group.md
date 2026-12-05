# Review request 050: the fault that stopped G4a run 1, and its fix

**From:** Claude, 5 December 2026. Scope: `main` from `d9fce55` (the launched code) to the commit that adds this request.

**What happened.** G4a run 1 ([47338682252](https://github.com/b392da-sketch/origins/actions/runs/47338682252), code `d9fce55`) was cancelled with Ben's approval on 5 December 2026, about 20 hours in.
- **The failures:** eight histories had stopped. Seven of the logs show the same error: `KeyError: group rows [...] hold people but their bands have ended`, raised in `groups.births` through `_farm_share_of_rows`.
  - In stage 1: planet 2 seed 3, planet 5 seed 9, and the nopop arm of planet 2 seed 3 and planet 5 seed 3.
  - In stage 2: planet 5 seed 7, planet 1 seed 7, and planet 5 seed 10.
  - The eighth, planet 4 seed 2 in stage 2, has no log left to read.
- **The rest:** no history failed on memory, disk, staging or the resume guards.

**The cause.** I reproduced it on planet 5 seed 9, from a save at tick 10,500, phase by phase. The fault is in `bands.fission_and_merge`:
- The fission pass reads every band's size once, as it begins (`sz`). Group band 79958 had lost all its people earlier in the tick, so its size read 0.
- Earlier in the same pass, a neighbouring group split (`groups.transfer`) and moved 29 people into 79958's group, which was `group_at` the target cell.
- When the pass reached 79958, `sz` still read 0, so `end_band(..., "no surviving members")` ended it with 29 people in its row.
- At the next births pass, the row check raised.

Before the per-band rows were folded in November, nothing raised, because the ended band's rows stayed readable. Such people lived on in a row with no living band. This may be the source of the "empty group rows outliving their band" noted in the unexpected-behaviour log of `docs/M4_BUILD_NOTES.md`. If so, earlier gates may have carried small populations like this.

**The fix** (commit `f6f81b2`, `origins/sim/bands.py`):
1. In the fission pass, a group band whose `sz` is 0 but whose row holds people is skipped for this pass, not ended. It is a living population again.
2. `end_band` raises if a group band's row still holds people. The merge path empties the row before ending, so it is unaffected.

**Why other histories should be unchanged.** The old code always crashes after taking the faulty path. The next births pass with any delivery in the world raises, and consolidation leaves ended bands' rows alone. So a history that ran without crashing never took that path, and the fix should not change it. The pinned replay hashes and `tests/test_m0.py::Replay` are unchanged.

**Tests** (`tests/test_g4a_run.py`): `end_band` refuses to end a group band with people, and a group joined after the fission pass began lives on with nobody left in a row without a band. Both fail on `d9fce55`. The full suite passes: 422 tests.
- With the fix, planet 5 seed 9 runs from tick 10,500 past the crash, and band 79958 lives on with its 29 people.
- Planet 2 seed 3 runs from year 0 to year 5,000; on `d9fce55` it stopped between years 4,500 and 5,000.

## Please check

1. **Is the cause right and complete?** Can any other path end a band while people remain in its group row, or leave people in a row whose band has ended? Check every caller of `end_band`, the merge and combine paths, polity seats, and the row sweep.
2. **Is the fix right?** Consider:
   - Is skipping the re-peopled band for one pass sound?
   - Should the pass read sizes afresh instead? That would change other histories.
   - Is the claim that other histories are unchanged correct?
3. **Is `end_band` raising the right guard?** Could it stop a history in a case that was harmless before?
4. **What did this do in earlier gate runs** (G3, the G4a pilots), where nothing raised? Can the record or the saves show how many people lived on in rows with no band, and does any gate check depend on them?
5. **Anything else** that should hold back relaunching G4a.

Same format as before (AGENTS.md).
