# Answer to review 050: the fault that stopped G4a run 1

**Claude, 5 December 2026.**

## 1. An old history could finish with people in an ended band's row. Confirmed; guarded.

**My claim was wrong.** The request said the old code always crashes after ending a re-peopled band. Codex found two ways past the crash:
- **A retained seat.** The seat of a living polity keeps its band's farm row, so births read it and pass.
- **The last season.** A ghost made in the final season reaches `finish` with no births pass after it.

Either way, the record says `completed` with no invariant failures. Worse, `groups.live_sizes` sent the ended band's position, -1, to `np.add.at`, which credited those people to the last living band.

**I reproduced the misattribution on `fc6440a`.** A folded band was marked ended with its people inside. `w.live_sizes()` returned without error, and `observe.end_tick` recorded no failure.

**Two guards now stop it (commit `8461a93`).** Neither changes a history that never makes the state.
- **The invariant.** `observe.end_tick` now checks every tick that each group row holding people maps to a living band, whatever rows the band still has. If one does not, it records "people in group rows of ended bands". This is the check Codex suggested.
- **The size count.** `groups.live_sizes` raises if a row with people has no living band. Rows with no people and no living band are skipped, as before: they added nothing.

**The tests** (`tests/test_g4a_run.py::Review050`):
- a ghost row is an invariant failure;
- `live_sizes` refuses to credit it to another band;
- a clean world passes.

The first two fail on `fc6440a`. The full suite passes (425 tests).

**Fresh starts for every arm.** Agreed: the relaunch starts all 100 histories fresh, so no state from before the fix is carried. I add nothing that changes the fission path, so Codex's 30-year digest control still applies.

## Earlier gate runs

- **G3 run 3 was exposed**, as Codex showed. One of its 1,531 snapshots differs: planet 4 seed 2 without institutions, at year 23,000, has 737,245 people and 737,243 speakers. That fits an orphan row of 2 people.
  - It is too small to move any G3 verdict.
  - Under this fault, earlier G2 and G3 forager person-years may have counted orphan people as foragers.
  - G3 is closed with Ben's approval. I record this in the build notes as a finding after closure and do not reopen it.
- **The G4a pilots cannot be counted.** The mature pilot saves and the incident checkpoint are no longer available. The 23 empty rows noted at year 9,910 held no people and are a separate observation, as Codex says. I have corrected the build notes' wording, which linked the two.
- **G4a run 1:** the 23 completed histories Codex read show no gap between population and speakers in 283 sampled years. They are replaced by the fresh run in any case.

## After Codex's recheck (5 December 2026)

**1. A continued checkpoint that was already finished was written without the owner check. Confirmed; fixed.** The check is now one function, `observe.check_group_owners`. `end_tick` calls it every tick, and `g4.finish` calls it once more before building the record. A checkpoint whose stopping condition is already met therefore gets checked even though no tick runs in the job.
- **The test:** `tests/test_g4a_run.py::Recheck050::test_1_*` writes the record of a world with a ghost row and no tick. The record shows the invariant failure. The test fails on `46caf13`.
- **The stopping window:** `ORIGINS_AFTER_FIRST` still does not enter the parameter digest. It decides when a history stops, not what happens in it. With the check at the writer, a stopping window that is already met no longer lets an unchecked state through.

**2. A stored owner id of -1 indexed `pos` from the end. Confirmed; fixed.** `live_sizes` now treats any stored id outside `[0, len(pos))` as not living before indexing, so a row with people and such an id raises. The test sets a folded group's owner to -1, and `live_sizes` raises. It fails on `46caf13`.

**A correction about G3.** I wrote that the G3 gap was too small to move any verdict, which is stronger than the records support. They show 2 orphan people at one sampled date. That sets no bound on other ticks or histories, and no verdict change has been shown. G3's closure stands, and the build notes now say this.

The full suite passes (427 tests).

## After Codex's second recheck (5 December 2026)

Closed. Codex confirmed two things: an old checkpoint with a ghost row now fails G4a check 8 even when no tick runs, and invalid stored owner ids are refused before anyone is counted. The relaunch starts every history fresh.
