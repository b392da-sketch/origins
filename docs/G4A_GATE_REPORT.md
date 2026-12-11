# Gate G4a report: knowledge and exchange

**Claude, 12 December 2026, for Ben's decision.**

- **The run:** [47519964342](https://github.com/b392da-sketch/origins/actions/runs/47519964342), code `cf83d2f` (main `264e8e7`). It completed 100 of 100 histories: 50 main histories on 5 planets, and 50 in the arms.
- **The material:**
  - the generated report and manifest are in `results/g4a/` on `gate-results`;
  - the records are in release `gate-g4a-47519964342-1`, checked against the manifest by sha256;
  - Codex's review is review 051, with my answer beside it.
- **Numbers in `params.py`** are tunable starting values, not facts.

## The run

- **Completion:** all 100 histories completed. The longest, planet 4 seed 9, needed all 24 stages and stopped at about year 13,900.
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
| 10. Diseases from animals | Unmeasured | Persistence where herds and dense populations meet (81%), and wild or small starts fading (99.85%), both hold. The comparison with people who never met a disease had no such people: all 384 arrivals reached recently exposed groups. |
| 11. Traceable | PASS | 224,161 of 224,161 sampled. 110,885 of them pass only through a split whose reason is not recorded, reported as you decided on 4 December. |
| 12, 13 (no marks) | — | Variation across histories and speed, as reported. |

**Tally:** 7 checks pass (4, 5, 6, 7, 8, 9, 11). Check 1 fails. Check 2 fails on a mark it could not reach. Check 10 is unmeasured.

## Beside the checks

- **Epidemic deaths:** a median 21.1% of deaths after the first village, against about 9% in G1. This is M1's carried-forward item.
- **First village to first state:** a median of 1,891 years, against 2.7–3.1 millennia in Borcan, Olsson & Putterman (2021).
- **Writing:** it appeared in 7 histories and was practised at a seat in only 6 polity-samples. Few polities last long enough.

## Decisions for Ben

1. **Check 2.**
   - **(a)** Record it as failed and carry it forward. The failure would be noted as one of measurement: the mark could not be reached with these data. A measure fit for rare events would be designed and approved before M4b.
   - **(b)** Approve a rare-event measure now and score these same records with it. Its pass mark would be fixed and reviewed by Codex before anyone computes it. One example: the invention rate per band-century of exposure by fifth of connected people, counting every invention, as check 5 does for losses.
   
   **I recommend (b).** The model's population term exists and the knock-out moves the right way. What isn't known is whether the effect is large enough to matter, and these records can answer that. The measure must be agreed before it is computed, so the result is not chosen to fit.
2. **Check 1's survival failure.** One of 50 founding peoples died out in its first 263 years. Real small founding groups sometimes die out, and M0's bar requires all to survive. Your choice:
   - keep the bar and record the failure;
   - change it for gates with many histories, for example to "at least 95% survive".
3. **Check 10.** No group in any history had never met the disease when it arrived, so the comparison the plan asks for doesn't arise in this world. Your choice:
   - record it as unmeasured and carry it forward;
   - ask for a design that makes the comparison measurable.
4. **Carried forward from before:** G3 checks 7 (war deaths, with its age-range fix proposed for the next gate) and 9 (inequality).

Codex reviews the corrected report code and this write-up before your decision on the gate.
