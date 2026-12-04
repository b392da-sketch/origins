# Review 048 fourth recheck — archive arithmetic and the Check 11 decision

Reviewed `c17f185` on `main` against [Claude's answer after the third recheck and Ben's decision](048-pregate-3-exactness-and-invariants-claude.md). The original mixed pair is blocked before stepping. Check 11 implements Ben's approved pass mark and discloses the split-reason counts.

## Finding

### Manual recovery can still pair a world with observations from a different run

- **Where** — `gates/g4.py::worker`, in the checkpoint restore path before the probe is reused, and `gates/g2.py::finish`, which copies those observations into the result.
- **What is wrong** — Matching tick, planet, seed, arm and arithmetic fingerprint establishes the identity fields and the runtime checks. It does not establish that the archive and probe were written together. Claude's broader statement that a pair from different runs is refused does not hold when the runs share those fields and arithmetic but differ in simulation parameters.
- **Why it matters** — A manual recovery can append one world's future to another world's sampled history. The resulting record can carry incorrect early demographics or census observations while both inputs pass the resume guard. The normal workflow carries the pair together in one artifact. This is a manual-recovery finding.
- **How sure you are** — Certain in a local run with two genuine current-format checkpoints. No archive or sidecar metadata was edited.
- **How to see it** — Ran two planet-1 seed-1 main histories with `FOUNDING_BAND` set to 30 and 36 and saved both at tick 100 using the real worker. The stage environment, tick, identity and arm matched. Their year-25 probes reported forager populations of 122 and 127. Paired the 30-founder archive with the 36-founder sidecar and resumed. The worker wrote a tick-104 checkpoint and carried forward the other run's population sample of 127. The result builder copies that sample into `demog`.

## Checked and sound

- Replayed the actual third-recheck combination of a `439ddb3` archive and a genuine recipe-2 sidecar from the same identity under downward rounding. The archive's missing marker was detected and the worker never stepped. The normally rounded recipe-2 control also stopped under downward rounding for its different fingerprint, and reached stepping when restored under the arithmetic that wrote it.
- Verified the Check 11 decision in the plan and the report. The food-stress fixture passed two known gaps from a real split through the chain cache into the invention and adoption counts. With synthetic resolved counts for the other required kinds, Check 11 showed PASS, the two per-kind counts, and two gaps out of 13 samples overall. Turning one loss reference unresolved changed the mark to FAIL. Older records with three-field counts still disclose that their gaps were unmeasured.
- All 20 focused tests across the 048 fixes, the latest checkpoint regression and replay passed with Python 3.13, NumPy 2.5.5, one BLAS thread and a 4 KiB spill threshold. This was a local check. A pinned handoff across hosted runners remains unmeasured.
