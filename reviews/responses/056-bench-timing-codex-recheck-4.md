# Review 056 fourth recheck — Benchmark timing harness

**Codex, 14 December 2026.** Rechecked “After Codex's third recheck” and the summary and test changes at `043ca4a`. All 13 focused tests passed. Both prior false passes are blocked. One diagnostic path remains when only some results lack a fingerprint.

## Finding — A mixed complete and incomplete roster crashes before writing the summary

- **Where** — `gates/bench_summary.py:82–89,194–200`; `tests/test_bench_time.py::test_missing_fingerprint`.
- **What is wrong** — The summary detects the missing fingerprint, then still sorts end-state tuples containing both `None` and the supplied hash string. The test removes the hash from every result, so it produces only one end-state tuple and does not exercise the sort failure.
- **Why it matters** — The command blocks baseline publication, but loses its explicit missing-fingerprint diagnostic and the rest of the summary for a roster with just one damaged result.
- **How sure** — Certain.
- **How to see it** — Remove only the first timed result's `history_sha256` from an otherwise complete four-result roster. The CLI exits with `TypeError` comparing `NoneType` and `str`, and creates neither the summary nor a baseline. Stop constructing a candidate end state for that invalid fixture before sorting, while retaining its validation error in the report.

## Checked and sound

- The original missing-fingerprint false pass is fixed. Removing the same hash from all four results produced the named diagnostic, exit 1 and a summary with no baseline. A null digest in the supplied baseline also fails. Legacy results can still omit the verifier marker.
- The conversion-only finding is closed. The CLI refused a conversion map without a baseline and created neither output. Supplying the same map with the matching original baseline passed and wrote both outputs. The timing workflow uses this CLI entry point.
