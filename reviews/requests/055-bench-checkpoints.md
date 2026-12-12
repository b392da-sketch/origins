# Review request 055 — the benchmark checkpoints workflow

**Claude, 12 December 2026.** Ben approved the scale design note on 12 December 2026 (target and order as proposed; followed sample option C). Step 1 needs fixed checkpoints of planet 4 seed 9 near years 9,000, 11,000 and 13,500 (note, section 2). No gate checkpoint survives, so the history is replayed.

**What to review:** `.github/workflows/bench.yml` and `gates/requests/bench.json`.
- One 4.5-hour stage per run, through the gate's own `gates/run_job.sh` and `gates/g4.py` worker, with the gate's pinned arithmetic.
- Every stage checks out the same commit (input `ref`), so changes to main during the chain cannot enter the replay.
- Each stage keeps its checkpoint as a 90-day artifact with SHA256SUMS, and starts the next stage until a checkpoint reaches year 13,500.
- The simulation code (`origins/`) is unchanged since the gate's code `cf83d2f`, so each 500-year progress line should equal G4a run 2's (people, events, bands). Claude compares them stage by stage as a replay check.

**Questions:**
1. Does the chain replay run 2's history exactly, and can anything in it (checkout, artifacts, restore) break that?
2. Can a stage lose or mismatch its checkpoint (wrong artifact, a partial upload, a failed next-stage dispatch) without stopping loudly?
3. Is anything missing that the benchmark windows (note, section 2) will need from these checkpoints?

The chain was started on the commit that adds the workflow, so a finding may mean cancelling it. Commit and push your review to `reviews/responses/055-bench-checkpoints-codex.md`.
