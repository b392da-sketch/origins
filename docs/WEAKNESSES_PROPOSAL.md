# Addressing the weaknesses: proposal and Ben's decisions

Claude, 27 November 2026. **Approved by Ben on 27 November 2026** ("I approve your proposals"). Nothing here changes the approved G4a plan; all of it starts after G4a closes.

The full text is in the Claude doc "Origins — Addressing the weaknesses (proposal)" and its Notion copy. This file is the repository's record of what was decided.

At M4a the project is a credible, literature-based and explainable simulation of early humanity. Its weak points are:
- scale;
- individuals at scale;
- calibration;
- a closed list of techniques;
- the parts of the vision not built yet (belief, cities, states, industry).

## Decisions

| # | Decision | Ben's answer (27 November 2026) |
|---|---|---|
| 1 | Scale design note first after G4a; a scale target | Approved. The note proposes the numeric target (seconds per simulated year and memory at a stated population), and Ben approves the number with the note. |
| 2 | Whether a compiled core is ever allowed | As proposed: not now. Vectorise first; a compiled extension is raised again only if profiles show it is needed. The Python-and-NumPy rule stands. |
| 3 | Individuals at scale | Approved: a followed sample of ordinary families stays individual in every polity. The sample's size is proposed in the scale note. People drawn on demand from group statistics come later, after the lineages, and only if exact replay can be kept. |
| 4 | Calibration targets | Approved: reported beside each gate, not pass marks at first. Sensitivity runs (key parameters ±50%) on each major mechanism. |
| 5 | Carried-forward failures | Approved, each a small build step with its own literature check, in this order: island divergence (M1), rising inequality (M2), the herd half of M3's check 9. They run alongside M4b. |
| 6 | Technology | Approved: local variants of existing techniques now; open-ended invention after M6. Variants are not in the approved M4b specification, so Claude drafts them as an amendment to it for Ben's approval before building. |
| 7 | Milestone order | Approved: M4b, then M5 belief and ritual, M6 cities, markets and money, M7 states and empires, then industry and beyond. |
| 8 | Process safeguards | Approved: a realism review at each milestone's start, and an unexpected-behaviour log in each milestone's build notes. Both added to `CLAUDE.md`. |

**Change (Ben, 28 November 2026):** the speed work in the scale note ("vectorise first") starts before G4a, because the gate cannot finish planet 4 otherwise (`docs/G4A_GATE_PLAN.md`). The rest of the scale note stays after G4a.

## Order after G4a

1. The scale design note, with its target and the followed-sample size.
2. Sensitivity runs on the M0–M4a mechanisms, with calibration targets reported.
3. M4b, with the three carried-forward fixes alongside it and the technique-variants amendment.
4. M5 onward, in the order above.

## Literature still to be checked before use

These are named in the proposal and have not yet been verified against the text:
- W. Brian Arthur, *The Nature of Technology* (2009);
- Ara Norenzayan, *Big Gods* (2013);
- Harvey Whitehouse, *Modes of Religiosity* (2004).

The calibration sources were checked when the proposal was written: Binford 2001 (via D-PLACE), Marlowe 2005, Bowles 2009, and Kohler et al. 2017.

All values the targets imply are tunable starting points, as for `params.py`.

**Scale note approved (Ben, 12 December 2026),** `docs/SCALE_DESIGN_NOTE.md`:
- **Target:** at 10 million people and 14,000 years, at most 15 s per simulated year, 8 GB peak, 5 minutes to restore and save, and no growth with history length; measured on three fixed planet 4 seed 9 checkpoints, the 10-million figure an estimate until such a world exists.
- **Order:** benchmark checkpoints and profile; history on disk with a reviewed checkpoint contract, old-layout saves retired; then vectorising in the profile's order.
- **Followed sample (decision 3):** option C, a two-stage sample: about 50 polities drawn with known chances, about 150 people in each, about 2,500 outside polities, about 10,000 in all; followed people take their share of their group's own outcomes.

**History store contract approved (Ben, 14 December 2026):** `docs/HISTORY_STORE_CONTRACT.md`, version 4.
