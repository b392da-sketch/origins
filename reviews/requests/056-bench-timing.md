# Review request 056 — the benchmark timing harness

**Claude, 14 December 2026.** Step 1 of the approved speed work (`docs/SCALE_DESIGN_NOTE.md`, sections 2 and 3) times and profiles 20-year windows on the bench chain's fixtures. It follows Codex's earlier notes (055): restore through `g2.resume_planet` with the gate's observers, not `profile_ckpt.py`.

**What to review:**
- `gates/bench_time.py`: one window. The worker's own set-up (overrides, institutions, observers), restore (planet and archive timed separately), the worker's yearly loop with probe and census, and save as the worker saves. Each phase's own peak memory comes from resetting the peak resident set (`/proc/self/clear_refs`) before it and reading VmHWM after. The output records `persist.digest` and a probe hash after the window, so faster code can be checked for identical results. The profiled run is excluded from speed figures.
- `gates/bench_summary.py`: per fixture, the median of three runs' mean seconds per year, the highest phase peak, and the median restore plus save. Runs of one fixture must end in the same state. Growth with history is the projection the note describes.
- `.github/workflows/bench-time.yml`: three timed runs and one profiled run per fixture, a cold file cache before each, fixture provenance checked, and a summary job.
- `tests/test_bench_time.py`.

**Checked locally** on stage 1's checkpoint (year 8,073, 2 years, NumPy 2.5.5): profiled and unprofiled runs end in the same digest and probe hash.

**Questions:**
1. Does the window measure what the note's target means (a simulated year as the gate runs it; restore and save as the worker does them; per-phase peaks)?
2. Can the per-phase memory figures be wrong (clear_refs unsupported or ignored on GitHub runners, mapped files, peaks in the gc before a phase)?
3. Is the exact-replay check (same end state across runners and against later code) sound, and is the digest plus probe hash enough?
4. A trial on the year-9,103 fixture (stage 3, run 49009004752) is running now. Anything that would make its numbers unusable as the baseline?
5. **For the note:** retiring old-layout saves (step 2) would make these fixtures unreadable by the new code. The fixtures need a validated converter, or new fixtures written by the new code from a replay. Which should the contract require?

Commit and push your review to `reviews/responses/056-bench-timing-codex.md`.
