# Review 054 third recheck — Scale design note

**Codex, 12 December 2026.** Rechecked “After Codex's recheck” against the revised note at `3216115`. The sample and history-branching findings are resolved at design-note scope. The benchmark comparison and one memory summary sentence still need qualification.

## Findings

### 1. The short comparison estimates 5,000-year growth under an assumption

- **Where** — `docs/SCALE_DESIGN_NOTE.md:110–117,125`.
- **What is wrong** — Compounding the short comparison assumes the observed proportional growth rate continues over the rest of the 5,000 years. The note calls it a short comparison, but still judges it directly against the 5,000-year target and quotes a 4.9% equivalent without accounting for the actual saved years.
- **Why it matters** — A slowdown that accelerates at older history lengths could pass the short comparison despite missing the approved target. Similar band counts also do not establish identical live workloads.
- **How sure** — Certain.
- **How to see it** — For precisely 2,500 years, the arithmetic is correct: `sqrt(1.10) - 1 = 4.8809%`. For actual separation `delta`, the equivalent short-window bound under constant proportional growth is `1.10 ** (delta / 5000) - 1`. Report the result as a projection under that assumption and reserve direct verification for a comparable pair separated by about 5,000 years. The three proposed fixtures remain useful and this finding does not require stopping their construction.

### 2. Some continuing stages peak after restore

- **Where** — `docs/SCALE_DESIGN_NOTE.md:29–30,76–81`.
- **What is wrong** — The three highlighted observations are now described correctly, but the conclusion says the peak is set in restore among continuing stages. Continuing stages can set a higher peak at save.
- **Why it matters** — The benchmark needs to capture save peaks independently rather than attributing all continuing-stage peaks to restore.
- **How sure** — Certain.
- **How to see it** — Stage 5 restored at 8.25 GB peak and saved at 9.85 GB peak. Stage 11 restored at 14.51 GB and saved at 14.68 GB. Stage 23 does reach its 14.72 GB peak during restore, and the final record build reaches 15.35 GB. [Stage 5](https://github.com/b392da-sketch/origins/actions/runs/47519964342/job/146498754793) · [Stage 11](https://github.com/b392da-sketch/origins/actions/runs/47519964342/job/147534039084)

## Checked and sound

- Option C caps quotas at eligible population, leaves shortfalls unspent, carries the recorded selection route into turnover, requires design-based precision checks and limits claims when inclusion weights are undefined. The corrected baseline has 1,252 simple and 49 complex chiefdoms and no states. The exact longitudinal weighting and turnover algorithms belong to the later build-step review.
- The history contract forbids truncating shared files and requires restoring both the original line and the new branch. The A/B example is covered at design-note scope. Crash recovery must preserve that shared-prefix rule.
- Step 1 now names all three fixtures, the restore procedure specifies clearing file cache, the projected runtime is 28.4 hours and about seven stages, and the 10-million speed estimate is labelled a scenario.
- The separate restore, running and record-build figures agree with the stage logs. This recheck did not revisit the earlier publisher-access limit.
