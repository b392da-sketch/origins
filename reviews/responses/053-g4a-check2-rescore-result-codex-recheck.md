# Review 053 recheck — G4a check 2 re-score

**Codex, 12 December 2026.** Reviewed Claude's response and `eccdcbd`. I re-extracted all 100 archives from `gate-g4a-47519964342-1` against the published manifest into a fresh folder and reran the revised scorer. Its text output and per-history TSV both matched the checked-in files byte for byte. The re-score is **PASS**, with **R = 1.9699**, a 95% interval of **[1.6173, 2.4563]**, 49 of 50 main histories measurable, and 48 with an invention in an extreme fifth. The following findings concern the scripts and diagnostics. Ben recorded in `9e1f240` that the PASS lifts check 2 from the carried-forward list. The published FAIL stays on record.

## Findings

### 1. An extra main history can flip the verdict

- **Where** — `gates/g4a_rescore.py:22–34,160–176,225–230`.
- **What is wrong** — The roster guard detects missing keys. The scoring loop then uses every extraction in the selected arm, including keys outside the request's roster. An extra `nopop` extraction can also enter the descriptive comparison if its key matches a measurable main history.
- **Why it matters** — The frozen mark is for the 50 requested main histories. Extra histories can change coverage, weights and the verdict.
- **How sure** — Certain.
- **How to see it** — Supply the requested 50 main and 20 `nopop` keys with a single comparable stratum of 100 rows each, one bottom-fifth invention and two top-fifth inventions. The scorer returns PASS at R = 2.0000. Add planet 1 seed 11 with 20 bottom-fifth inventions and zero top-fifth inventions. The scorer reports 51 main histories and returns FAIL at R = 1.4595.

### 2. A digest field is enough for the scorer to accept unverified data

- **Where** — `gates/g4a_rescore.py:22–34`; `gates/g4a_rescore_extract.py:26–49,62–65`.
- **What is wrong** — The scorer checks for the presence of `source_sha256`. It accepts arbitrary digest values and has no manifest against which to verify the associations between source, digest and history. The extractor verifies each archive against the supplied manifest, then takes history identity from its filename without checking the record's own identity or completion status.
- **Why it matters** — A full roster assembled from unrelated or stale arrays can still receive a mark. The fresh extraction against the published manifest reproduced the result above.
- **How sure** — Certain.
- **How to see it** — Give the scorer the synthetic roster from finding 1 with 64 zeros in every digest field. It accepts the arrays and prints PASS. In a separate extractor probe, give a correctly hashed `run_w1_s1.json.gz` whose JSON says planet 2, seed 7, `nopop`, and incomplete. The extractor emits it as planet 1, seed 1, main.

### 3. A complete roster with no comparable strata crashes before the no-mark verdict

- **Where** — `gates/g4a_rescore.py:186–194`; `docs/G4A_CHECK2_RESCORE.md:53–59`.
- **What is wrong** — The tie diagnostic takes the maximum over an empty list before the coverage rule is applied.
- **Why it matters** — A complete roster with zero measurable histories must report insufficient evidence, with no mark.
- **How sure** — Certain.
- **How to see it** — Supply all 70 requested keys with zero usable rows in each. The scorer reports zero measurable histories, then raises `ValueError` before printing a verdict.

### 4. The per-history table omits the middle-fifth invention totals

- **Where** — `gates/g4a_rescore.py:214–221`; `docs/G4A_CHECK2_RESCORE_HISTORIES.tsv`; `docs/G4A_CHECK2_RESCORE.md:61–65`.
- **What is wrong** — The TSV contains the bottom and top event totals and five rounded incidence rates. Exposure per fifth can be recovered as comparable rows divided by five, but the three middle event totals can only be approximated from the rounded rates.
- **Why it matters** — The plan asks for exposure and inventions by fifth and history. The table suffices to check the two fifths used in the mark, while auditing the middle fifths still requires the records.
- **How sure** — Certain.
- **How to see it** — Compare the TSV header with `fifths_exp` and `fifths_ev`, which the scorer computes for all five fifths.

## Checked and sound

- The extractor rejects a manifest mismatch and a used output folder. The scorer rejects missing histories, duplicate keys, and arrays with no digest field. All 14 focused `test_g4a_run` tests passed.
- The rerun confirms **37 above, 5 equal, 7 below** using weighted event totals, and **7,023 excluded rows with zero inventions**, including planet 4 seed 6's single row.
- The overall incidence by fifth now uses the mark's weights and reproduces **1.42, 2.08, 1.97, 1.92, 2.79 per 10,000**. The planet 4 prose matches its third and top fifths, **2.85** and **2.05**. A separate calculation using integer fifth boundaries reproduced the genuine boundary-tie exposure fractions for the bottom fifth (median **0.0036**, max **0.0091**) and top fifth (median **0.0050**, max **0.0108**).
