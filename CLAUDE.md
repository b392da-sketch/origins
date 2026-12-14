# Origins — working rules for Claude sessions

Ben owns the design. Read `docs/DESIGN_DRAFT_v0.6.md` (or newer) and the current milestone spec (`docs/M4_SPECIFICATION_v1.md`) before changing anything. Ben approves milestone gates only; propose design changes, don't make them silently.

## Rules
- **Behavioural gates decide progress, not test counts.** No new layer until the current gate passes. Record failed attempts and negative results in `docs/`.
- **Nothing from nothing.** Food, people (and later goods and money) are conserved; every quantity has a recorded source. `sim/observe.py` checks this every season.
- **Causes are recorded.** Every event or person-level happening must be explainable through `origins/explain.py`.
- **Data plus systems.** State is plain data (`state.py`, `sim/groups.py`); systems in `origins/sim/` declare what they read and write; the phase order is in `engine.py`. No version-layered subclasses.
- **Separate random streams** per subsystem (`state.STREAMS`). Never draw from another system's stream. Append new streams at the end; never insert.
- **Exact replay.** Saves round-trip exactly (`persist.digest`). Keep `tests/test_m0.py::Replay` passing.
- **Python 3.10+ and NumPy only** for running. Keep code 3.10-compatible (Ben's machine environment runs 3.10).
- Numbers in `params.py` are tunable starting values, not facts. Say so wherever results are reported.
- **True to human life (Ben, 15 November 2026).** Infuse as much real human behaviour, social dynamics and anthropological findings as possible, so the world is organic and true to life in its mechanisms (not a replay of Earth's history). Design draft, section 1.
- **Literature first (Ben, 14 November 2026).** On every new idea to implement, check the literature for extra insights before building, with verified sources, and record them in the build notes.
- **Independent literature check (Ben, 20 November 2026).** For each new idea, Claude does its own literature check and also posts the question to the Notion database "Origins — Research questions" with a prompt for ChatGPT, without Claude's findings, so ChatGPT's check is independent. Claude then compares the two, verifies every source against the real text before it is used, and records agreements, disagreements and corrections in the build notes and in "Origins — Sources".
- **Independent review (Ben, 13 November 2026).** Codex reviews (a) every gate report before Ben decides on it, and (b) each completed build step before its code goes into a gate run. Claude reproduces each finding before acting on it and answers in writing (`reviews/`, rules in `reviews/README.md`). Codex reads everything and writes only to `reviews/`; it does not change code or design (`AGENTS.md`).
- **Comprehensive review before each gate (Ben, 20 November 2026).** When a milestone's build steps are built and reviewed, and before its gate runs, Codex does a whole-milestone review in three or four requests: the specification item by item and whether each gate check can be measured from the gate record; state and per-band arrays (growth, inheritance at a split, combining at a merge, clearing at a band's end, saves, digest); interactions between systems and the invariants (conservation, cause chains, replay, random streams, older saves); performance at gate scale and drift between documents and code. Codex ranks the risks it finds; Claude reproduces, fixes and answers as for any review.
- **Realism review at each milestone's start (Ben, 27 November 2026).** Before building from a draft specification, Codex or ChatGPT is asked one question of it: what of real human life does this design miss? Claude records the answer and its response with the specification.
- **Unexpected-behaviour log (Ben, 27 November 2026).** Each milestone's build notes keep a section of things the world does that no rule intended (for example, writing dying out because complex chiefdoms last a median of 30 years), with what was done about each.

## Layout
- `origins/worldgen.py` planet from a seed · `origins/grid.py` geodesic grid · `origins/noise.py`
- `origins/state.py` world state · `origins/engine.py` phase order · `origins/sim/*` systems
- `origins/persist.py` saves · `origins/explain.py` cause chains · `origins/interventions.py`
- `origins/server.py` + `observatory/index.html` the observatory
- `origins/lang/` proto-language and sound-change catalogue · `sim/language.py`, `sim/customs.py`, `sim/hazards.py` (M1)
- `gates/g0.py`, `gates/g0_slice.py`, `gates/g0_report.py` gate G0 · `tests/test_m0.py`

## Current milestone
M0 "the first people survive": gate G0 passed and **closed with Ben's approval on 6 November 2026** (`docs/M0_GATE_REPORT.md`).
M1 "spreading and drifting apart": specification **approved by Ben on 6 November 2026** (`docs/M1_SPECIFICATION_v1.md`, decisions in section 9); gate G1 passed on 60 histories and **closed with Ben's approval on 7 November 2026** (`docs/M1_GATE_REPORT.md`). Open items carried forward: island peoples do not diverge faster; outbreaks cause about 9% of deaths.
M2 "farming is an option, not a destiny": specification **approved by Ben on 7 November 2026** (`docs/M2_SPECIFICATION_v1.md`); gate G2: 9 of 10 checks passed on 70 histories; **closed with Ben's approval on 9 November 2026** with check 9 (inequality keeps rising with time) recorded as failed and carried forward (`docs/M2_GATE_REPORT.md`, decision and carried-forward items at the end). G1 rerun with the final code passes (`docs/M1_GATE_RERUN3_REPORT.md`).
M3 "scale needs institutions; conflict has causes and costs": specification **approved by Ben on 9 November 2026** (`docs/M3_SPECIFICATION_v1.md`, decisions in section 11); gate G3 run 3 (70 histories): 7 of 10 marked checks passed; **closed with Ben's approval on 13 November 2026**, with check 5 waived (ratio exactly at the line), check 10 waived with the post-run loop fix, and check 9's herd half carried forward (`docs/M3_GATE_REPORT.md`, decision at the end). Gates run on GitHub Actions (`.github/workflows/gate.yml`).
M4 "knowledge and exchange" (M4a) and "how wars are fought, and who people are to each other" (M4b): specification **approved by Ben on 12 November 2026** (`docs/M4_SPECIFICATION_v1.md`, decisions in section 13); M4a's gate G4a ran 100 histories (run 47519964342): 7 of 10 marked checks passed; **closed with Ben's approval on 12 December 2026** with check 1 (survival, war deaths, inequality) failed and check 10 unmeasured; check 2 failed as published, but was re-scored on the sampled panel by a measure fixed before computing (PASS, R = 1.97) and lifted from the carried-forward list by Ben (`docs/G4A_GATE_REPORT.md`, decision at the end). Carried-forward items are listed at the end of `docs/M3_GATE_REPORT.md` and `docs/G4A_GATE_REPORT.md`.
After G4a: the plan Ben approved on 27 November 2026 (`docs/WEAKNESSES_PROPOSAL.md`). Its order is:
1. a scale design note (`docs/SCALE_DESIGN_NOTE.md`, **approved by Ben on 12 December 2026**; followed sample option C; the speed work is in progress: benchmark checkpoints and timing harness built; the history store contract `docs/HISTORY_STORE_CONTRACT.md` **approved by Ben on 14 December 2026**, to be built after the benchmark baseline);
2. sensitivity runs, with calibration targets;
3. M4b, with the carried-forward fixes and a technique-variants amendment;
4. then M5 (belief and ritual), M6 (cities, markets and money), M7 (states and empires).
