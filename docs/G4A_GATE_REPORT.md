# Gate G4a report: knowledge and exchange

**Claude, 12 December 2026, for Ben's decision.**

- **The run:** [47519964342](https://github.com/b392da-sketch/origins/actions/runs/47519964342), code `cf83d2f` (main `264e8e7`). It completed 100 of 100 histories: 50 main histories on 5 planets, and 50 in the arms.
- **The material:**
  - the generated report and manifest are in `results/g4a/` on `gate-results`;
  - the records are in release `gate-g4a-47519964342-1`, checked against the manifest by sha256;
  - Codex's review is review 051, with my answer beside it.
- **Numbers in `params.py`** are tunable starting values, not facts.

## The run

- **Completion:** all 100 histories completed. The one that took longest to compute, planet 4 seed 9, needed all 24 stages (110.8 hours) and ran 13,829 years.
- **Clean bookkeeping:** zero invariant failures and zero accounting failures for goods, food and people. Every sampled cause chain resolved.
- **An earlier attempt:** run 1 was stopped by a fault: a group re-peopled during the fission pass was ended with its people inside. It was fixed (review 050), and this run started every history fresh.

## The checks

These are the marks as the corrected report code gives them. The only change from the published report is G2 check 10 inside check 1 (review 051, finding 1). It changes no G4a mark.

| G4a check | Mark | In short |
|---|---|---|
| 1. M0–M3 still hold | **FAIL** | Three inherited failures: survival 49 of 50 (planet 4 seed 6 died out in year 263); G3 check 7, war deaths a median of 3.3% of adult deaths at most, against a 5–25% band; G3 check 9, inequality (carried forward from M3). G2 check 10 now passes. |
| 2. Innovation tracks connected population | **FAIL**, on a mark it could not reach | Median Spearman +0.0027 in 49 histories, against a mark of 0.3. Only 0.02% of band-centuries have an invention, so even a perfect ordering scores at most +0.032. |
| 3. Risk (no mark) | — | +0.0037, with the same limitation. |
| 4. Diffusion follows contact | PASS | 1.00 of techniques learned from others; time to reach a people rises with transmission steps in 49 of 49. |
| 5. Isolation causes loss | PASS | Loss rate falls with connected people (median −0.90), in 48 of 49 jointly. |
| 6. Knock-out: no population effect | PASS, by the approved rule | `nopop` −0.0052 against main +0.0027; it fell in all 20 pairs. The baseline is tiny, so this says little. |
| 7. Trade follows supply and distance | PASS | 49 of 49. |
| 8. Goods are conserved | PASS | 0 failures in 100. |
| 9. The land answers back | PASS | 33 of 43 measurable, as exposure. |
| 10. Diseases from animals | Unmeasured | Persistence where herds and dense populations meet (81%), and wild or small starts fading (99.85%), both hold. The first-contact comparison counts only arrivals from a source that had circulated 25 years or more. All 384 such arrivals reached recently exposed groups, so it could not be made. Arrivals among people who had never met a disease did occur, from younger sources. |
| 11. Traceable | PASS | 224,161 of 224,161 sampled. 110,885 of them pass only through a split whose reason is not recorded, reported as you decided on 4 December. |
| 12, 13 (no marks) | — | Variation across histories and speed, as reported. |

**Tally:** 7 checks pass (4, 5, 6, 7, 8, 9, 11). Check 1 fails. Check 2 fails on a mark it could not reach. Check 10 is unmeasured.

## Beside the checks

- **Epidemic deaths:** a median 21.1% of deaths after the first village, against about 9% in G1. This is M1's carried-forward item.
- **First village to first state:** a median of 1,891 years, against 2.7–3.1 millennia in Borcan, Olsson & Putterman (2021).
- **Writing:** it appeared in 7 histories. Only 6 polities of tier 2 or above had a seat that practised writing in any sampled year. This says nothing about how long a polity must last for writing to take hold.

## Decisions for Ben

1. **Check 2.**
   - **(a)** Record it as failed and carry it forward. The failure would be noted as one of measurement: the mark could not be reached with these data. A measure fit for rare events, with each invention matched to its time at risk, would be designed and approved before M4b. That needs new records.
   - **(b)** Approve a rare-event measure for the sampled panel now and score these records with it. Its pass mark would be fixed and reviewed by Codex before anyone computes it. One example: the share of scored band-centuries with an invention, by fifth of connected people, as check 5 does for losses. Another: how often a band-century with an invention ranks above one without on connected people. Codex measured 55.8% in the median history. 50% means neither group tends to rank higher, not that there is no link: inventions at both the smallest and the largest populations would also give 50%.
   
   **The limit of (b), from Codex's recheck:** it can use only the 849 of 5,416 inventions that fall in the scored band-centuries: whole centuries of sampled bands that had something they could invent. The sampled panel matches 1,128 inventions before those filters. The records don't hold the connected population at each invention, or the time at risk for bands outside the sample. So (b) measures the direction and size of an association in those rows. It does not separate the population mechanism from other causes, and it says nothing about inventions outside the sample.
   
   **I still recommend (b).** It shows whether the effect within the panel is large enough to matter. The fuller measure in (a) would go into the next gate's records either way.
2. **Check 1's survival failure.** One of 50 founding peoples died out in its first 263 years. Real small founding groups sometimes die out, and M0's bar requires all to survive. Your choice:
   - keep the bar and record the failure;
   - change it for gates with many histories, for example to "at least 95% survive".
3. **Check 10.** Under the approved definition, no arrival from a source of 25 years or more reached people who had never met the disease. Such arrivals did happen from younger sources: on planet 3 seed 3, for example, 154 people who had never met the disease were reached in year 2,494, from a source one year old. Your choice:
   - record it as unmeasured and carry it forward;
   - ask for a definition the world can meet, for example a shorter source window. That would be a change to the plan.
4. **Carried forward from before:** G3 checks 7 (war deaths, with its age-range fix proposed for the next gate) and 9 (inequality).

Codex has reviewed this write-up (review 051 and its recheck), and the claims it narrowed are corrected above. The report code now also handles three edge cases Codex found:
- G2 check 10 gives no mark on an empty sample;
- check 2 computes its ceiling from each run;
- G3 check 7 treats its figure as an upper bound, so it can establish only a FAIL.

None of these changes a mark in this run.

## Decision (Ben, 12 December 2026)

**G4a is closed with its failures noted**, as M3 was.
1. **Check 2:** recorded as failed and carried forward. These records will also be re-scored on the sampled panel with a measure suited to rare events. Its measure and pass mark are fixed in `docs/G4A_CHECK2_RESCORE.md` and reviewed by Codex (review request 052) before anything is computed. The result will be added here. It measures an association within the scored rows only. A measure that counts every invention against its time at risk goes into the next gate's records.
2. **Survival:** M0's bar is kept, so every history must survive. Check 1 stays failed on survival: planet 4 seed 6 died out in year 263.
3. **Check 10:** unmeasured, and carried forward under the approved 25-year source rule.
4. **Carried forward:** G3 checks 7 (war deaths) and 9 (inequality) still fail inside check 1. The war-death tally by age goes into the next gate's records.

**Carried forward from G4a:**
- check 1: survival, war deaths and inequality;
- ~~check 2~~: lifted by Ben on 12 December 2026, after the re-score passed (see below);
- check 10's first-contact comparison;
- M1's items: epidemic deaths are a median 21.1% after the first village, against about 9% in G1, and island peoples still don't diverge faster.

Next comes the plan Ben approved on 27 November 2026: a scale design note, sensitivity runs with calibration targets, then M4b.

## Check 2 re-scored (12 December 2026)

- **The result:** the re-score fixed in `docs/G4A_CHECK2_RESCORE.md`, computed once on the released records, gives **PASS**.
- **The size:** within the same history, century and way of life, the top fifth of connected people has 1.97 times the invention incidence of the bottom fifth (95% interval 1.62–2.46).
- **The rates:** 2.8 against 1.4 inventions per 10,000 band-centuries.
- **The comparison arm:** with the population term off, the same comparison on matched pairs gives 0.65 (0.41–1.04).

This is an association within the scored rows, not a causal measure. The published check 2 stays FAIL. Whether this PASS lifts check 2 from the carried-forward list is Ben's decision.

**Ben's decision (12 December 2026): the re-score's PASS lifts check 2 from the carried-forward list.**
- **What stands:** the published check 2 stays FAIL, as a record that its original measure could not reach its mark.
- **What the PASS covers:** an association within the scored rows, as `docs/G4A_CHECK2_RESCORE.md` states. It says nothing about inventions outside those rows.
- **What still goes into the next gate's records:** the exposure-matched measure of every invention.
