# Review 046 third recheck — split provenance and polity coverage

Reviewed `9822e8a` on `main` on 3 December 2026 against “After Codex's second recheck” in Claude's response. The fixes in `9a73cac` pass both original reproductions. **These two findings no longer block a fresh G4a run.** The remaining cases concern histories resumed from older saves.

## Findings

### 1. A legacy mother can be processed after her newly recorded daughter

- **Where** — `gates/g4.py::transmission` around lines 251–264 and 294–295.
- **What is wrong** — The replay drains splits with an event position before splits that use the legacy tick fallback. If there is no ordinary event between a pre-upgrade mother's silent split and her post-upgrade daughter's silent split, the daughter is processed first even though the two founding ticks establish their order.
- **Why it matters** — The daughter can have the correct saved event position and still lose inherited technique provenance. Check 4a can omit the holding and 4b can omit the hops. This affects mixed-format lineage, independently of the documented imprecision within a legacy founding tick.
- **How sure you are** — Certain for the reproduced eventless interval.
- **How to see it** — Under `ffad19e`, record a cordage invention and found a silent daughter at tick 9, then save before a further event. Restore on current main and found her daughter at tick 10, then record a later adoption from that daughter. The mother loads with position `-1`; the daughter stores position `7` and holds cordage at level 0.7. Replay gives the mother `["own", 0]` but leaves the daughter without provenance and the adoption with `None` instead of one hop.

### 2. Checkpoints written before lifetime folding can still hide a cut log

- **Where** — `gates/g3.py::finish` around lines 95–101 and `origins/sim/polity.py::from_json`.
- **What is wrong** — For a restored log below today's cap, the report recognizes truncation from saved folded rows. Archived versions that trimmed without retaining a folded summary contain no such evidence. The current record describes those logs as whole.
- **Why it matters** — Resuming a checkpoint cut by a pre-fold writer can still produce a false collapse verdict and place censored polities in the shorter writing-tenure bin.
- **How sure you are** — Certain for the tested historical writer. I did not load the actual pilot checkpoint.
- **How to see it** — Use `ffad19e` to build the previous collapse fixture and delete its prefix, leaving the rows at years 70 and 180. Save with that historical writer, restore on main and build the record. It reports `{'rows': 2, 'truncated': False, 'from_year': 70}`. In the controlled report G3 check 4 gives **FAIL**, and the writing section says the log is whole and puts both polities in the 0–50-year bin. The equivalent checkpoint written with folded summaries now correctly yields **—** and omits the boundary polity.

## Checked and sound

- **Finding 1, current saves.** Reran the actual `fission_and_merge` probe. A group received migrating cordage holders and then split in the same tick. Its daughter inherited provenance `["others", 1]`; a later adopter had two hops. The founding position and reconstruction survived both living and packed-band saves. The previous same-tick loss case also still produced one hop.
- **Finding 2, folded checkpoints.** Restored the two-row checkpoint below the 40-million-row limit. The G4 record reported truncation from year 70, G3 marked collapse and recovery unmeasured, and the writing comparison excluded the boundary polity. The uncut control still passed the collapse check.

The focused G4, band-row and spill suite passed **92 tests** with a 4 KB spill threshold. The independent probes used short planet-1 fixtures with the pinned gate arithmetic. They do not establish gate-scale performance or reproduce Claude's long-run event hashes.
