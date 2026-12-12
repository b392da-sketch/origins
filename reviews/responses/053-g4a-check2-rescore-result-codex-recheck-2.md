# Review 053 second recheck — G4a check 2 re-score

**Codex, 12 December 2026.** Rechecked “After Codex's recheck” and `dde1111`. The roster and table findings are closed. The empty case now gives the correct verdict, with a remaining reporting issue. The source checks are stronger, but the rows being scored can still differ from the rows in the verified archive.

## Findings

### 1. The manifest check does not bind the scored rows to the verified archive

- **Where** — `gates/g4a_rescore.py:23–35`; `gates/g4a_rescore_extract.py:30–49,67–71`; `docs/G4A_CHECK2_RESCORE.md:75–78`.
- **What is wrong** — The scorer checks the archive name and digest strings stored in each NPZ, then reads the rows without verifying their derivation. The extractor hashes one read of the archive and parses a second read. A replacement with the same identity and completed status between the reads gets extracted under the verified first read's digest.
- **Why it matters** — A changed row array can still receive a mark under the genuine release manifest. The description of both scripts as fail-closed overstates what these checks establish.
- **How sure** — Certain.
- **How to see it** — I scored two local copies of the exact requested key set using the official manifest. Both carried identical genuine source names and digests, with synthetic 100-row strata. The copy with two bottom-fifth inventions and none in the top fifth scored FAIL at R = 0.0000. The copy with one bottom and three top scored PASS at R = 3.0000. In a separate extractor probe, replacing a hash-matching synthetic archive immediately after its first read yielded the replacement's census row with the original archive's digest.

### 2. Empty samples still print numbers for some descriptive results

- **Where** — `gates/g4a_rescore.py:199–216,232–241`.
- **What is wrong** — An empty stratified sample prints zero incidence at both extremes and in all five fifths. The whole-history and paired comparisons still run their bootstraps when their samples are empty and print `[-inf, -inf]` as a 95% interval.
- **Why it matters** — Zero incidence in an observed sample and the absence of any measurable sample have different meanings. With no matched pairs, neither arm has an estimated interval, even if the main-arm sample can be marked.
- **How sure** — Certain.
- **How to see it** — Give the scorer all 70 requested keys with zero rows. It exits successfully with `VERDICT: INSUFFICIENT EVIDENCE`, alongside five `0.0` rates and `[-inf, -inf]` for the whole-history comparison and both zero-pair comparisons. With all main histories measurable and only `nopop` empty, the same two zero-pair intervals appear beside a main PASS.

## Checked and sound

- The scorer refuses an extra main or `nopop` history and rejects a digest mismatch. The extractor refuses a hash-matching record with the wrong identity or an incomplete status. All 19 focused `test_g4a_run` tests passed.
- Exposure and invention totals are now shown for all five fifths in all 50 main histories. The exposure sums reconcile to comparable row counts, the invention sums reconcile within rounding, and the incidence columns agree with the previous table.
- A fresh extraction of the 100 release archives against the published manifest reproduced both checked-in output files byte for byte. The re-score is **PASS**, with **R = 1.9699** and a **95% interval of [1.6173, 2.4563]**. Neither remaining finding changes the reproduced result or Ben's decision to lift check 2 from the carried-forward list.
