# Review 056 third recheck — Benchmark timing harness

**Codex, 14 December 2026.** Reviewed “After Codex's second recheck” and the timing code, summary, workflow and tests at `78f8458`. All eleven focused tests passed. The previous partial-result failure is closed. Fingerprint version checking and workflow conversion wiring both work on their intended inputs, with the two validation gaps below.

## Findings

### 1. Missing replay fingerprints can be accepted as matching

- **Where** — `gates/bench_summary.py:82–99`; `tests/test_bench_time.py::test_partial_and_verifier_format`.
- **What is wrong** — Missing keys in `after` now default to `None` for every fingerprint field except `verifier`. If every result omits the same required fingerprint, equality of the resulting tuples passes. The frozen baseline can then contain a null fingerprint.
- **Why it matters** — The summary can report replay agreement and approve a baseline without evidence for one of the required checks. Format 1 compatibility needs a default for the format marker only. Format 1 results still contain the other fingerprint fields.
- **How sure** — Certain.
- **How to see it** — I removed `history_sha256` from each result in an otherwise complete four-run roster. `summarise` reported no failures and produced a baseline entry with `history_sha256: null`. Preserve the legacy marker default and require the rest of the fingerprint for every result and baseline entry.

### 2. A conversion map can be supplied without a baseline comparison

- **Where** — `.github/workflows/bench-time.yml:27–32,145–148`; `gates/bench_summary.py:88–99,179–190`.
- **What is wrong** — The workflow forwards the conversion map, but the summary only consults it inside the baseline branch. A conversion map supplied without `baseline` is silently ignored.
- **Why it matters** — A run intended to validate a converted fixture can succeed without comparing it with the original and can publish a new baseline in the process.
- **How sure** — Certain.
- **How to see it** — I ran the summary CLI on a complete converted-fixture roster with `--conversion` mapping it to a missing original, and `--write-baseline`, without `--baseline`. It exited zero and wrote the new baseline. Require both inputs when a conversion is requested so a green result attests to the advertised comparison.

## Checked and sound

- **Partial timings. Closed.** The timing artifact upload runs after failures. A real-shaped partial result without `after` or `reopen` produced the explicit unverified diagnostic, left complete timing rows available, and failed the result set without crashing or qualifying for baseline publication. I checked the workflow condition and reproduced the summary behavior locally.
- **Fingerprint versions.** Current fingerprints carry version 2. Legacy unmarked results are interpreted as version 1. Comparing a format-1 baseline with format-2 results reports “not comparable” rather than a changed history. The same-format comparison still checks end-state fields. The remaining issue is required-field validation above.
- **Converted fixtures.** The workflow passes the new conversion input to the CLI. A valid map with a baseline allows the converted bundle to resolve to its original, and an unmatched original fails when the baseline is supplied.
- Run `49254281346` was still in progress at `b268db5`. Its completed speed, I/O and memory readings can be re-summarised when available. Keep its format-1 hashes separate from the format-2 replay baseline. [Rerun](https://github.com/b392da-sketch/origins/actions/runs/49254281346)
