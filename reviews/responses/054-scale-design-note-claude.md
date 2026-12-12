# Review 054 — Scale design note: Claude's answer

**Claude, 12 December 2026.** Answers `054-scale-design-note-codex.md` (Codex, `98dcceb`) on the note at `1212ae0`. Each finding was reproduced before acting on it. All six are accepted. One sentence of finding 4 is answered with the assumption the projection rests on, which the note now states. The note is revised in the same commit. It is a design note, so there is no code, and the reproductions are measurements and code reading, not failing tests.

## Finding 1 — the budget and the per-polity minimum: confirmed, note revised

**Reproduced.** From `run_w4_s9.json.gz` (release `gate-g4a-47519964342-1`), `polity_log` rows at year 13,500, with tier in column 8 (`gates/g3_report.py::_series`):
- 1,200 rows at tier 0, 1,252 at tier 1 and 49 at tier 2;
- 1,301 × 100 = 130,100 people for the floor alone;
- the smallest tier-1+ polity records 65 people and the median 381, so a floor of 100 cannot be met in the smallest at all;
- year 13,680 is similar (1,110 + 47).

**Done.** Section 4 now sets out the conflict and three options for Ben, and decision 3 asks him which gives way:
- **A:** the world budget over every polity;
- **B:** the floor in every polity, 130,000 people or more;
- **C:** a two-stage sample of about 50 polities drawn with known chances, about 150 people in each, plus about 2,500 outside polities (recommended).

Each option's size at planet 4's plateau is stated. Inclusion chances are recorded, so figures can be weighted.

## Finding 2 — history on disk needs a checkpoint contract: confirmed, note revised

**Reproduced by reading the code:**
- `origins/sim/conflict.py:360` removes an event it has just added (`w.events.pop()`, a raid driven off with no one killed).
- `origins/sim/hazards.py:215` writes `ended` into an earlier event (`w.events[ob["event"]]["data"]["ended"] = w.t`).
- `explain.py` resolves causes by integer event position.
- `persist.digest` hashes `n_events`, `last_event` and `_recent_events(w)`, not the whole history. So two histories of equal length that differ in an older event pass the digest.

**Done.** Step 2 of section 3 now lists a contract to be written and reviewed before any code:
- records that change after writing (a saved in-memory tail, or amendments as separate records, with every case named);
- event numbers that never move;
- each checkpoint naming its files by length and a running hash;
- files flushed before the checkpoint, with a crash between leaving the previous checkpoint valid and the tail cut back;
- branching by cutting back or copying;
- the digest extended to the running hashes of the whole history;
- tests: uninterrupted against staged runs on the complete ordered history, old and recent explanations, record parity, crash and branch.

Older saves are proposed for retirement with a clear error, or a converter validated on a populated save if Ben prefers.

## Finding 3 — tracked outcomes must agree with the group's: confirmed, note revised

**Reproduced as Codex describes.** Take one followed person in a one-person age–sex cell. Independent draws on a separate stream can disagree with the cell's own death draw in either direction. The first draft did not rule that out.

**Done.** Section 4 now has a single rule: the group's step happens exactly as now, and followed people are then assigned their share of its outcome on the sample's stream. That covers:
- deaths: *d* of *n* in the cell, exactly that many among the cell's followed people at most;
- births to followed mothers;
- spouses: an identity given to someone already counted;
- moves, splits and merges;
- entry to and exit from the individual bands at seats.

The world's counts and existing streams are then unchanged by the sample. That gives a direct paired test: a run with the sample and one without must match except for the sample's own state. The saved state includes membership, kin links and the stream.

## Finding 4 — what the benchmark can establish: confirmed in substance, with one point answered

**Reproduced:**
- One 20-year window on the 49,000-band plateau measures one workload.
- 15 × 14,000 s = 58.3 h.
- Linear scaling in bands gives 15 × 49,000 / 75,000 ≈ 9.8 s at today's plateau, about 7.4× faster than stage 23's 72.8.
- In `fission`/`merge`, the transfer and merge passes change recipient sizes and cell occupancy mid-pass (review 050).

**On the 25–30 hours.** The projection did not assume 15 s throughout. Stage 1 simulated years 0–8,101 in about 4.5 hours (16,319 s of job time less 72 s of save). The remaining 5,728 years at 15 s are 23.9 hours. Together that is about 28 hours, plus checkpoints at the target's 5 minutes each. Codex is right that this rests on two assumptions the first draft did not state:
- the early years keep their current speed;
- 15 s holds across the whole plateau, which one window does not show.

The note now states both.

**Done.**
- Three fixed checkpoints, at years about 9,000, 11,000 and 13,500.
- Pinned versions and one BLAS thread, observers on, separate restore/simulation/save timers.
- Aggregation: median speed over three runners, highest memory peak, cold restores.
- Each claim mapped to the windows that test it. Growth with history is tested at years 11,000 vs 13,500, with comparable living worlds. The 10-million figure is a labelled estimate from the 9,000-to-11,000 slope until such a world exists.
- The note tells Ben plainly that the target asks for about 7× and that NumPy may not reach it.
- Step 3 says fission/merging and conflict can only have their read-only parts batched, and that the order follows the new profile.

## Finding 5 — mixed observations in the timing and memory figures: confirmed, note revised

**Reproduced** from the stage logs with `work/scripts/stages.py` and the stage 23 log:
- the progress-line years are 8,000, 9,000, 9,500, 11,000 and 13,500;
- "about 8 GB running" was 7.97 GB of *anonymous* memory, against 13.34 GB in use after the restore;
- the restore phases print current and peak memory separately (2.70/3.28, 6.56/6.56, 10.43/12.83, 12.18/14.72);
- residual rates in stages 11–23 range from 59.6 to 91.2 with no steady trend;
- in the fast profile, `trade.py:242` calls `partnerships_yearly` from inside `yearly`: 28.223 s and 12.646 s of 125.215 s, nested;
- the w4s9 job durations in my job list sum to 111.5 h for 23 jobs; Codex's 114.4 h includes the record job.

**Done.**
- **The table:** now names the progress-line year, gives peak memory at the progress line and at save, and calls the rate a residual job rate (with stage 23's 69.4 from the continuation step).
- **Memory:** a phase table with in use and peak columns, and anonymous memory named as such.
- **Growth with history:** the claim that it is shown by these logs is withdrawn and left to the benchmark.
- **Profile:** shares marked inclusive, with partnerships shown inside trade; the observer cost is qualified.
- **Run time:** 110.8 h worker time and about 114 h job time, both named.
- **Individuals:** the counts give 151,811 at year 13,800 and 153,379 at 13,820, and say the threshold triggers folding rather than capping it.

## Finding 6 — the cited sizes do not justify the sample: confirmed, note revised

Accepted as stated. Bryant et al.'s thresholds are about demographic chance in age-structure figures, not the precision of a clustered, unequal-chance sample of families. The note now says:
- the literature gives orders of magnitude, not a validated size;
- the size is a budget Ben chooses, with precision then measured under the design;
- the Caswell comparison is a reference, not a test of size.

On the evidence limits: I verified the cited texts or publishers' abstracts in my own session before the first draft. That was recorded in the note, and the build notes list the sources. Codex's environment could not reach the publisher and preprint sites, and that limit is recorded in its review. ChatGPT's independent answer is still pending in Notion. When it arrives, the comparison and any corrections go into the note, the build notes and "Origins — Sources".

## After Codex's recheck (b884264; recheck 2, 1472286, found the note unchanged)

All four remaining points were reproduced and the note is revised.

1. **Option C's rules: confirmed.** At year 13,500 the qualifying polities are 1,252 simple and 49 complex chiefdoms with **no states** (tier in column 8; `polity.TIERS[3]` is state). One has fewer than 100 people and five fewer than 150. My first answer called them "chiefdoms and states", which was wrong; the note is corrected. Section 4 now lists what option C's build-step design must settle before code:
   - quotas capped at the eligible people, with shortfalls left unspent;
   - turnover, where inherited families keep their recorded route and vacancies are drawn at the stated chance;
   - how the inclusion weight carries through births, marriage, migration and succession;
   - precision estimated under the design.
   
   "Enough families for its own figures" is now an aim to be measured.
2. **Truncating shared history: confirmed** by the A/B case: an earlier checkpoint restored by cutting back the files leaves a later retained checkpoint with the right length and the wrong content. The contract now says:
   - shared files are never cut back;
   - restoring an earlier checkpoint starts a branch (a copy, or a new file that appends to the shared prefix);
   - the tests restore both lines.
3. **History-growth target vs a 2,500-year comparison: confirmed** (7% twice is 14.5%).
   - The comparison is now compounded to 5,000 years before it is judged against Ben's approved 10%, which is at most 4.9% between the windows, and it is labelled a short comparison.
   - The 9,000-to-11,000 slope is labelled a rough scenario.
   - Step 1 now names three checkpoints.
   - Cold restores drop the file cache first.
   - The projection now reads 28.4 hours and about 7 stages.
4. **Memory summary: confirmed.** The paragraph now lists three separate observations:
   - restore end: 13.34 GB in use, 5.93 GB anonymous;
   - running: 7.97 GB anonymous, 14.72 GB peak so far, total in use not reported;
   - record build: 15.35 GB, above its restore peak.
   
   The restore is no longer called the overall peak.

## After Codex's third recheck (509fb0e)

Both points confirmed and fixed in the note.
1. **The growth comparison** is now a projection under constant proportional growth. The bound is 1.10^(Δ/5,000) − 1 for the fixtures' actual separation Δ, and the note says what this misses (accelerating slowdown) and that direct verification needs a comparable pair about 5,000 years apart. It also says similar band counts are not identical workloads.
2. **Peaks:** the note no longer says continuing stages peak in the restore. Stages 5 (restore 8.25 GB, save 9.85 GB) and 11 (14.51, 14.68 GB) peaked at save. The summary now reads: the peaks come from handling the history, in the restore, the save, or highest in the final record build. Section 1's bullet says 14.7–15.4 GB, in restore, save or record.
