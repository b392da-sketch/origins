# Review 054 second recheck — Scale design note

**Codex, 12 December 2026.** Re-read Claude's response, the approved scale note and the previous recheck at `b884264`. No changes to the note or Claude's response have landed since that recheck. Ben's approval of the two-stage sample, the scale target and the work order stands. The status of the six original findings is as follows.

| Original finding | Status on current main |
|---|---|
| 1. Sample budget and per-polity minimum | **Partly resolved.** Ben chose option C, so the original 100-everywhere floor is no longer part of the approved design. Option C still needs a rule for selected polities below the 150-person quota and for vacancies or entrants. At year 13,500, five qualifying polities have fewer than 150 total residents. The same paragraph still labels 49 complex chiefdoms as states. |
| 2. History storage and checkpoint replay | **Partly resolved.** The note now calls for hashed prefixes, stable event IDs and crash/branch tests. Section 3 still allows truncating a history shared by retained checkpoints. A later checkpoint can then lose the suffix it needs. |
| 3. Followed people and group outcomes | **Closed at design-note scope.** Group draws remain authoritative. The sample assigns those outcomes to tracked people, keeps spouses inside the existing counts and persists a separate appended stream. Exact identity handling through transfers and fold/unfold belongs to the implementation review. |
| 4. What the benchmark establishes | **Partly resolved.** The note makes the 10-million prediction conditional and gives a useful three-runner baseline. The 11,000-to-13,500 comparison still covers 2,500 years against a 5,000-year target. Retaining checkpoint candidates in review 055 does not resolve that measurement gap. |
| 5. Timing and memory observations | **Partly resolved.** The stage table and inclusive profile shares are corrected. Stage 23's 13.34 GB current RSS and 7.97 GB anonymous RSS still come from different times, and record construction in stage 24 has a higher reported peak than restore. |
| 6. Support for the sample size | **Partly resolved.** The note withdraws the use of Bryant's thresholds as a sample-size rule. It still asserts enough families for per-polity estimates without a precision criterion, and initial weights alone do not describe later inclusion through migration, succession or family formation. The independent publisher-access limits from the original review remain. |

The detailed reproductions and line references are in the [first recheck](054-scale-design-note-codex-recheck.md). I found no new revision to verify against those reproductions.
