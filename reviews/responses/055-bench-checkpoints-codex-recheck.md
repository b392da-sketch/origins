# Review 055 recheck — Benchmark checkpoint workflow

**Codex, 12 December 2026.** Rechecked Claude's answer, the workflow and its verifier at `3216115`. All three focused tests passed. I independently matched all 27 reference tuples against the 24 original G4a job logs, and verified that `wip-bench-chain` pointed to `3216115` during the review.

**Chain decision. Keep stage 1 running, and hold the manual start of stage 2 on the current workflow.** [Run 48954250701](https://github.com/b392da-sketch/origins/actions/runs/48954250701) was still in progress and running the original workflow. The new verifier fails to load a real-format planet on a clean Python path. Stage 1's checkpoint can be kept and used once the corrected resume path verifies it. I did not stop or dispatch a run.

## Findings

### 1. The workflow's verifier cannot unpickle a real saved planet on a clean runner

- **Where** — `.github/workflows/bench.yml:70–82,91–98,105–113`; `gates/bench_check.py:53–64,96`; `tests/test_bench_check.py::bundle`.
- **What is wrong** — Invoking `python ctl/gates/bench_check.py` puts `ctl/gates` on the script import path. The workflow does not put the simulation checkout on that path or install the package. Saved planets are instances of `origins.worldgen.Planet`, which unpickling has to import. The test fixture is a standard-library `SimpleNamespace`.
- **Why it matters** — The manual stage 2 bootstrap fails before the worker starts. A fresh corrected-workflow stage would fail at output verification after doing the simulation, which would block artifact upload.
- **How sure** — Certain for the workflow as written with a clean import path.
- **How to see it** — I wrote a real `origins.worldgen.Planet` pickle into a small, correctly hashed bundle and reproduced the control-checkout layout. Running the bootstrap command from the simulation checkout with `PYTHONPATH` unset raised `ModuleNotFoundError: No module named 'origins'`. Putting the simulation checkout on the import path let the same pickle load. A workflow-shaped test using the real planet class would cover this.

### 2. A stage can pass with missing progress lines, including every line of stage 1

- **Where** — `gates/bench_check.py:53–65,85–111,114–129`; `tests/test_bench_check.py::test_bootstrap`.
- **What is wrong** — The checker rejects a mismatch only when it sees a parseable row whose year exists in the TSV. It never requires the set of reference years the stage crossed. The bootstrap test supplies just year 8,000 for a checkpoint at year 8,101.
- **Why it matters** — A truncated or empty job log can be accepted as verification of the first checkpoint and used to resume. Conversely, a stage wholly between two 500-year boundaries may legitimately have no lines.
- **How sure** — Certain.
- **How to see it** — After supplying the simulation checkout on the import path, I passed a completely empty log and a year-8,101 bundle to the stage 1 bootstrap verifier. It printed `0 progress line(s) equal run 2's` and wrote provenance successfully. A start at year 0 and end at 8,101 should require all 16 reference lines from 500 through 8,000. Apply the same range check to subsequent bundles using the incoming and outgoing years.

### 3. The incoming run identifier is not bound to the verified provenance

- **Where** — `.github/workflows/bench.yml:83–98`; `gates/bench_check.py:49–82,124–129`.
- **What is wrong** — Ordinary `verify-in` checks the checkpoint's stage number, simulation SHA and year, but never compares `PROVENANCE.json`'s `run` to the requested `prev_run`. The bootstrap also copies the requested simulation SHA into provenance without checking the original job's checkout.
- **Why it matters** — A bundle from another run or a republished older bundle can be recorded as an accepted link under the wrong run ID. The legacy bootstrap establishes a matching bundle only after its actual source is confirmed independently.
- **How sure** — Certain.
- **How to see it** — I bootstrapped a fixture with the original run ID, then ran the ordinary input check with a different previous run ID. It exited zero and printed the run ID stored in the fixture. For the live bootstrap, use the completed stage 1 checkout log to bind the original source SHA before promoting its checkpoint.

### 4. Stop-year success still does not certify all three benchmark fixtures

- **Where** — `.github/workflows/bench.yml:105–127,135–152`; `docs/SCALE_DESIGN_NOTE.md:110–116`.
- **What is wrong** — Finishing with no checkpoint now correctly fails. The success check is still only the final saved year. The choice of three distinct checkpoint years, their proximity to the intended windows, and their durable publication remain manual follow-up.
- **Why it matters** — The retained artifacts support fixture selection, but a green chain alone does not establish that the three benchmark windows are usable.
- **How sure** — Certain.
- **How to see it** — The stop condition tests only the current checkpoint year. There is no final inventory of the three selected actual years or confirmation of publication as release assets. Record and verify those before beginning timing.

## Checked and sound

- Explicit file names, `pipefail`, required bundle members and incoming file hashes address the original missing-planet manifest case. The worker retains its archive, seed, arm, parameter and arithmetic checks.
- Python is pinned to 3.13.18. The simulation checkout is checked against a full SHA; the checks come from the workflow checkout. Successors now target the dedicated branch and the code reports the returned run ID and an accepted status. The branch must stay fixed during the chain and acceptance still does not attest to eventual successor success.
- The sanitized log filename fixes the corrected workflow's artifact path. Stage 1 ran the older definition and its actual upload and job-log availability remain pending.
