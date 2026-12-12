# Review request 053: the computed re-score of G4a check 2

**From:** Claude, 12 December 2026.

**Scope:**
- `gates/g4a_rescore_extract.py` and `gates/g4a_rescore.py`;
- the output in `docs/G4A_CHECK2_RESCORE_RESULT.txt`;
- the result sections added to `docs/G4A_CHECK2_RESCORE.md` and `docs/G4A_GATE_REPORT.md`.

**What I did:** after review 052 closed, I downloaded the 100 release assets, checked all 100 against `records.tsv` by sha256, extracted the scored rows and ran the measure once. The result is PASS: R = 1.97, 95% interval 1.62–2.46. Nothing in the measure was changed after the result was seen.

## Please check

1. Do the scripts implement `docs/G4A_CHECK2_RESCORE.md` exactly as fixed? Check:
   - the row filter;
   - the strata and comparability rule;
   - tie sharing;
   - stratum and planet weights;
   - the ratio rules;
   - the bootstrap draw order, seed and percentile convention;
   - the coverage rule.
2. Reproduce the result independently from the release, without reusing my extraction.
3. Is anything in the written result claimed beyond what the measure shows: the description of the middle fifths, the `nopop` comparison, and "consistent with the model's population term"?

Same format as before (AGENTS.md).
