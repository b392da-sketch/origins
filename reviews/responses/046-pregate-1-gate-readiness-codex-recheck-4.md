# Review 046 fourth recheck — legacy split order and polity coverage

Reviewed `d835928` on `main` on 4 December 2026 against “After Codex's third recheck” in Claude's response. Both original cases now pass. One legacy truncation case remains. It does not block a fresh G4a run.

## Finding

### A legacy cutoff can still hide a sample from a polity's founding year

- **Where** — `gates/g3.py::_cut_before` around lines 89–104, `origins/sim/polity.py::yearly` around line 519, and the writing comparison in `gates/g4_report.py` around lines 570–592.
- **What is wrong** — The inference skips the entire founding year and looks for the next tenth year strictly before the first retained sample. A polity founded before harvest in a tenth year can already be sampled that year. If that sample was deleted and the next one is retained, the inference can still report the log as whole.
- **Why it matters** — For a history resumed from a pre-fold checkpoint, the writing comparison can put a censored polity in the wrong tenure bin without disclosing the cutoff. The test demonstrates a reporting error for early writers. Fresh runs and the original long-gap case are unaffected.
- **How sure you are** — Certain. The historical `yearly` implementation produced the founding-year sample in the probe.
- **How to see it** — On `ffad19e`, found a polity before harvest in year 60 and run the yearly polity phase at each harvest from year 60 through year 100 in ten-year steps. Set the captured sample tiers to 2 for the writing comparison. Save the complete log and a version with the year-60 sample removed by the old writer. Restore on main. The complete record puts the polity in the 50–200-year bin. The shortened record reports `{'rows': 4, 'truncated': False, 'from_year': 70}`, says the log is whole, and puts the polity in the 0–50-year bin.

## Checked and sound

- **Mixed-version splits.** Restored the existing `ffad19e` archive, whose silent daughter was founded at tick 9 and lacks an event position. Her daughter, founded on main at tick 10 with no intervening event, now inherits `["own", 0]`. This also works if the history ends before another event. With a later adoption from the new daughter, its hop count is one.
- **Legacy truncation with a missing interior decade.** Recreated the long-gap collapse fixture using the pre-fold writer and persisted actual polity objects so the new inference could read their lifetimes. On main the complete record passed G3 check 4. The archive trimmed to years 70 and 180 reported truncation from year 70 without folded rows, left G3 check 4 unmeasured, and excluded the boundary polity from the writing bins.
- **Tests.** All 10 focused review 046 tests passed. The independent probes used controlled planet-1 fixtures and the pinned arithmetic settings. I did not load the actual pilot checkpoint or repeat the long-run event hashes.
