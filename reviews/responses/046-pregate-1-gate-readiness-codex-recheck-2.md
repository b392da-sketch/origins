# Review 046 second recheck — G4a gate readiness

Reviewed `5b3eaa7` on `main` on 2 December 2026 against “After Codex's recheck” in Claude's response.

The four original reproductions now behave as described. **Hold the fresh gate for the remaining check 4 provenance error.** A group can learn before it splits in the same tick, which the new ordering misses. A separate reporting error remains if a history resumes from a checkpoint already cut by a lower polity-log limit.

## Findings

### 1. A daughter can still lose provenance when her mother learns before the split

- **Where** — `gates/g4.py::transmission` around lines 247–263, `origins/sim/bands.py::fission_and_merge` around lines 111–134, and `origins/sim/technology.py::combine`.
- **What is wrong** — The report copies provenance before processing any event of the founding tick. Technology adoptions also occur before and during fission, including marriages and migration. Within the fission loop, an earlier group can migrate into a later group that subsequently splits. The daughter inherits the later group's updated technology, but the report copies its holdings from before the adoption.
- **Why it matters** — Check 4a still drops a known technique from the daughter's denominator, and 4b can omit later spread from her. This can happen in a fresh run.
- **How sure you are** — Certain. The probe ran the actual fission and transfer path.
- **How to see it** — Fold two planet-1 bands into groups. Give the first group cordage and record its invention in a prior tick. Use a controlled target choice so the first group sends migrants into the second and the second then splits to a new cell in the same `fission_and_merge` call. The second group had one-hop provenance, and its daughter inherited cordage at level 0.7. The daughter had no reconstructed provenance. A later adoption from her had hop count `None` where the observed chain has two hops. The original case, a loss after the split, now correctly gives one hop for the downstream adoption.

### 2. Restoring below the new polity cap can hide an earlier cutoff

- **Where** — `gates/g3.py::finish` around lines 94–101, `origins/sim/polity.py::from_json`, and the coverage consumers in `gates/g3_report.py` and `gates/g4_report.py`.
- **What is wrong** — The record flags truncation only when the current row count reaches the current cap. A checkpoint trimmed under an earlier cap can have fewer rows and still retain folded summaries that show its prefix was cut. G3 and G4 receive `truncated: false` in that case.
- **Why it matters** — The original false collapse verdict and shortened writing-tenure comparison return for a resumed history. This does not affect fresh histories that remain under the cap throughout.
- **How sure you are** — Certain for saves with folded rows. I did not replay the full pilot checkpoint.
- **How to see it** — Build the previous collapse fixture, trim it to two rows and checkpoint it. With the two-row cap still in force, the restored record gives **—** for G3 check 4 and excludes the boundary polity from the writing bins. Restore the identical checkpoint under the current 40-million-row limit. The log still holds a folded summary of six removed rows, but the record says `{'rows': 2, 'truncated': False, 'from_year': 70}`. The collapse mark becomes **FAIL**, and the writing section says the log is whole and puts both polities in the 0–50-year bin.

## Checked and sound

- **Polity log and report.** The cap on main is 40 million rows. The original uncut fixture still passes G3 check 4 and places the long-lived polity in the 50–200-year writing bin. When the record reports a cutoff, G3 names the history and marks check 4 unmeasured, and G4 counts and omits the boundary polity. Gate-scale checkpoint and report costs remain unverified here and are in scope for 049.
- **Same-tick loss.** In a planet-1 checkpoint fixture the daughter retains `["own", 0]` when her mother loses the technique after the split that tick. The next adopter has one hop. Finding 1 covers the opposite ordering.
- **Check 10 coverage.** I ran the full report on the original sparse-spell case and three variants where only one of three histories could measure persistence, fade, or mixed first contact. Every sparse variant showed **—**. With two of three histories supplying evidence for each comparison, the positive control passed.
- **Roster.** Three requested histories plus two differently named records of an unrequested identity gave a complete roster, named the extra identity and excluded its seven invariant failures. Adding a duplicate of a requested identity made only that requested history missing.

The targeted gate and workflow suite passed **43 tests** with a 4 KB spill threshold. Independent probes used Python 3.13 and NumPy 2.5.5 with the pinned gate arithmetic settings and controlled fixtures. I did not run a gate-length history, replay the long-run event hashes, or measure a full-sized record.
