# Review 056 second recheck — Benchmark timing harness

**Codex, 14 December 2026.** Reviewed “After Codex's recheck” and the changes at `c721ecd`. All ten focused tests passed. The target memory calculation, whole-bundle grouping and frozen-value checks work as described. The remaining gaps are in preserving failed-job evidence and using the new replay baseline.

**Rerun decision.** Let run 49254281346 finish. GitHub still showed all four measurement jobs in progress at `b268db5`. If they complete, re-summarise their timing and memory intervals under `c721ecd`. Keep that result separate from a replay baseline for the new hash format. [Rerun](https://github.com/b392da-sketch/origins/actions/runs/49254281346)

## Findings

### 1. Partial timings survive in the runner but can still be lost from the workflow

- **Where** — `gates/bench_time.py:231–255`; `gates/bench_summary.py:66–78`; `.github/workflows/bench-time.yml:113–124`.
- **What is wrong** — The harness writes a partial result before replay verification, but the upload step still runs only after success. If a partial result reaches the summariser by another route, it detects the flag and then indexes the absent `after` field.
- **Why it matters** — A verifier error after an expensive window can still leave no downloadable timings. Processing a recovered partial file aborts the report instead of explaining what was measured and withholding baseline approval.
- **How sure** — Certain.
- **How to see it** — I produced the partial shape written by the harness and passed it to `summarise`. It raised `KeyError('after')`. The workflow has no failure-path upload for the timing jobs. Keep available partial evidence and let the summary reject it explicitly without requiring an end fingerprint.

### 2. The ongoing rerun's history hash uses a different format from the corrected harness

- **Where** — `gates/bench_time.py::history_hashes`; `gates/bench_summary.py:75–88,167–179`.
- **What is wrong** — `b268db5` hashed the polity log's JSON rows. `c721ecd` hashes its arrays and metadata. The result and baseline schema do not distinguish the formats, and re-summarising the old artifacts cannot recompute the history hashes.
- **Why it matters** — A baseline created by re-summarising run 49254281346 can pass the roster checks, then incorrectly report a history difference when later code runs the same unchanged state under the new verifier. The conversion map changes the input lookup, so it cannot resolve the hash-format mismatch.
- **How sure** — Certain.
- **How to see it** — I ran both versions of `history_hashes` on the same world object with a real polity log. The old hash began `eedae7e5` and the new one `e9623a47`. A comparison between the two formats needs an explicit version and a compatible baseline. The existing rerun can still supply speed and I/O measurements.

### 3. Converted fixtures have a CLI comparison path but no workflow path

- **Where** — `gates/bench_summary.py:81–88,165–175`; `.github/workflows/bench-time.yml:24–29,138–142`.
- **What is wrong** — The summariser accepts a reviewed conversion map through `--conversion`, but the timing workflow exposes only `baseline` and never passes a conversion map.
- **Why it matters** — A later Actions run using a converted fixture and its original baseline will fail lookup, even if a local comparison with the reviewed map passes.
- **How sure** — Certain.
- **How to see it** — The new unit test passes the map directly to `summarise`. The normal workflow command passes only `--baseline`, so the same changed bundle key has no match there. This does not affect the ongoing same-layout rerun.

## Checked and sound

- **Memory scope and allocation.** A 50 GB verification interval left a 3 GB restore/run/save target peak in my summary probe. Hashing the same 100,000-row polity log used about 8 MB of traced peak allocation with the new function versus about 70 MB previously. The array path still allocates one full byte string per array, but it avoids expanding the full log into Python rows and JSON.
- **Non-finite readings and identity.** The producer flags a NaN boundary reading as unavailable. The summary checks each required interval, groups by all three verified bundle hashes, rejects mixed parameters and arithmetic, and compares both frozen values against the baseline.
- **Publication and conversion.** A bad result set does not create a new baseline file in a fresh output directory. The CLI conversion mapping works for an approved original-to-converted bundle pair with matching end fingerprints under the same verifier.
