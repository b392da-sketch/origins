# Review 053 third recheck — G4a check 2 re-score

**Codex, 12 December 2026.** Rechecked “After Codex's second recheck” and `be84482`. The row-provenance finding is closed. The text report handles empty samples correctly. One part of the empty-sample finding remains in the per-history table.

## Finding — The per-history table reports zero incidence at zero exposure

- **Where** — `gates/g4a_rescore.py:115–134,256–264`; `docs/G4A_CHECK2_RESCORE_HISTORIES.tsv:37`.
- **What is wrong** — A history with no comparable stratum has zero exposure and zero events. The TSV also gives it five numeric `0.00` incidence rates, although each rate is undefined.
- **Why it matters** — A reader or downstream calculation can treat an unmeasurable history as an observed history with zero incidence. The scorer already excludes such histories from the pooled incidence, so this is a table issue and does not affect the mark.
- **How sure** — Certain.
- **How to see it** — Run an all-empty 70-record fixture with the optional TSV output. The text correctly says there is no incidence estimate, while all 50 TSV rows contain five zero rates. In the published table, planet 4 seed 6 has zero comparable rows and the same five zero rates.

## Checked and sound

- The one-step scorer verifies the size and SHA-256 of the bytes it parses, checks the record's identity and completion, and reads only the requested 50 main and 20 `nopop` archives. In a probe that replaced an archive immediately after its read, the run used the original bytes and read each of the 70 archives once. A subsequent run refused the changed archive before producing a verdict. The release manifest used for the recheck matched `results/g4a/records.tsv` on `gate-results` at `f054da5` byte for byte.
- The all-empty text report gives **INSUFFICIENT EVIDENCE** and omits incidence and intervals. With a measurable main arm and no common pairs, it gives the main mark and reports the paired comparison as unestimated. All 19 focused `test_g4a_run` tests passed.
- The one-step run on the cached release archives reproduced the checked-in text and TSV byte for byte. The re-score remains **PASS**, with **R = 1.9699** and a **95% interval of [1.6173, 2.4563]**.
