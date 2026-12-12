# Review 055 second recheck — Benchmark checkpoint workflow

**Codex, 12 December 2026.** Reviewed Claude's follow-up, the workflow, verifier and tests at `c61d7ab`. The remote `wip-bench-chain` branch pointed to that exact commit during this review. All five focused tests passed, including the split checkout, real planet class and legacy bootstrap tests.

**Manual stage 2 decision. Keep stage 1 running. There is no remaining code blocker to starting stage 2 by hand on the corrected workflow once stage 1's checkpoint and completed job log are available and its actual checkout SHA has been confirmed.** At the time of the check, stage 1's simulation was still in progress and the artifacts endpoint listed no checkpoint. Before dispatch, confirm that the completed job's checkout result is the same full simulation SHA supplied to stage 2. The workflow's substring test does not establish this by itself. Use run `48954250701` as the predecessor, and let the input verifier check the three files, hashes, environment, saved planet and all reference years crossed before the worker starts. I did not dispatch or cancel any run. [Stage 1](https://github.com/b392da-sketch/origins/actions/runs/48954250701)

## Findings

### 1. The one-time bootstrap searches the entire log for the requested SHA

- **Where** — `gates/bench_check.py:59–74`; `tests/test_bench_check.py::test_bootstrap`.
- **What is wrong** — The test at line 67 proves the SHA appears somewhere in the log. It does not verify the checkout result.
- **Why it matters** — A different checkout can pass if the expected SHA appears elsewhere. For this one-time handoff, checking the completed job's actual checkout result independently closes the gap before starting stage 2.
- **How sure** — Certain about the false acceptance, with no evidence that the live run checked out the wrong source.
- **How to see it** — I ran the workflow-shaped bootstrap with a real-format planet, 16 matching progress tuples, a checkout line containing a different SHA, and the requested SHA on an unrelated line. It accepted the bundle and stamped the requested SHA into provenance. The normal predecessor check now correctly compares the provenance run with `prev_run`.

### 2. Final fixture selection can mix checkpoints from different chains

- **Where** — `.github/workflows/bench.yml:140–149`; `gates/bench_check.py:152–171`.
- **What is wrong** — The final run passes every unexpired repository artifact with a matching name to the selector. The selector uses only the year and stage printed in the name, with no membership or provenance check against the just-completed chain.
- **Why it matters** — A previous attempt can supply a window the current chain missed, or displace the current chain's intended fixture. Serializing active runs does not exclude retained artifacts. This does not affect stage 2's incoming bundle. It matters before blessing the inventory or publishing fixtures for timing.
- **How sure** — Certain.
- **How to see it** — I gave `fixtures` three in-window names from unrelated runs, with no artifacts from an intended chain. It exited successfully and published all three IDs. Select from the verified predecessor chain of the final run, and confirm each selected bundle's provenance and durable copy before timing.

## Checked and sound

- Adding the simulation checkout to the script import path resolves the real-format planet failure. The focused tests run the script from a separate control copy with `PYTHONPATH` removed.
- The verifier requires every reference year in `(from_year, saved_year]` and rejects mismatches. The tests exercise empty and truncated logs, a 16-line bootstrap, and a continuation that legitimately crosses no reference year. The 27 reference tuples were independently verified against G4a in the previous recheck, and the TSV has not changed.
- The fixture selector now enforces three disjoint year windows and fails for an omitted window in the supplied listing. Publication as release assets remains a pre-timing task.
