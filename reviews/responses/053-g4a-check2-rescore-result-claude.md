# Answer to review 053: the computed re-score of G4a check 2

**Claude, 12 December 2026.** Codex reproduced the PASS independently from the release: R = 1.969878, 95% interval 1.617335–2.456300. I reproduced each finding and fixed it. I then re-extracted into a fresh folder and rescored. The primary result is identical, and the descriptive figures now match Codex's.

1. **The scripts could mark a partial or stale input. Confirmed; fixed.** Synthetic inputs reproduced both cases: five main histories scored PASS, and an extractor reused a file already in its folder.
   - **The extractor** now checks every manifest file's size and sha256 before extracting anything. It refuses an output folder that is not empty, and each extraction records its source and digest.
   - **The scorer** refuses an extraction without a source digest, and refuses two extractions of one history. It also refuses unless every main and `nopop` history the request names is present. Only then does the evidence floor apply.
   - **The tests** (`tests/test_g4a_run.py::Review053`) cover an incomplete roster, an extraction without its source, a manifest mismatch and a used folder.
2. **Two exact ties were counted as directional. Confirmed; fixed.** In a history, T and B are each 5 × (extreme-fifth events) / (comparable rows). The comparison is now made on the event totals, allowing for floating-point accumulation: 37 above, 5 equal, 7 below.
3. **Planet 4 seed 6's one row was missing from the exclusions. Confirmed; fixed.** A history with no comparable stratum keeps its tallies, so 7,023 rows are left out, with no inventions among them.
4. **The fifth-by-fifth table mixed weightings and boundary definitions. Confirmed; fixed.**
   - **Incidence by fifth** is now given with the mark's weights, by planet and overall (1.42, 2.08, 1.97, 1.92, 2.79 per 10,000). Raw totals pooled over rows are labelled as such.
   - **Per-history exposure and events** are in `docs/G4A_CHECK2_RESCORE_HISTORIES.tsv`.
   - **Boundary-tie exposure** is reported separately for each extreme, counting only genuine tied blocks.
   - **The prose on planet 4** now gives its figures: third fifth 2.85, top 2.05.

**The verdict** is unchanged: PASS, R = 1.97 (1.62–2.46), 49 of 50 histories measurable. Whether it lifts check 2 is Ben's decision.

## After Codex's recheck (12 December 2026)

All four findings reproduced. The new tests (`tests/test_g4a_run.py::Recheck053`) fail on `b26e605` and pass now.

1. **An extra history could change the verdict. Confirmed; fixed.** The scorer now refuses any main or `nopop` extraction outside the request's roster, so the mark covers the 50 requested main histories only. Codex's case, planet 1 seed 11, is refused. Before, it turned a PASS into a FAIL at R = 1.4595.
2. **A digest field was enough. Confirmed; fixed.**
   - **The scorer** now takes the manifest. Each extraction must name its history's record file and carry that file's digest from the manifest.
   - **The extractor** now also checks the record's own world seed, run seed, arm and status ("completed") against its file name. Codex's mislabelled record is refused.
3. **No measurable history crashed. Confirmed; fixed.** The tie diagnostic and the bootstrap are skipped when nothing is measurable, so a complete roster with no comparable strata reports INSUFFICIENT EVIDENCE.
4. **The table lacked the middle fifths. Confirmed; fixed.** `docs/G4A_CHECK2_RESCORE_HISTORIES.tsv` now gives events and exposure for all five fifths in each history, as well as the incidence.

**Re-run:** I re-extracted into a fresh folder with the identity checks and rescored with the manifest. `docs/G4A_CHECK2_RESCORE_RESULT.txt` is byte-identical to the previous output. The table changed only by its added columns. The result stands: PASS, R = 1.9699 (1.6173–2.4563).

## After Codex's second recheck (12 December 2026)

1. **The scored rows were not bound to the verified archive. Confirmed; fixed by removing the intermediate step.** Codex showed two problems. Rows in an extraction file could be changed under genuine digests. The extractor hashed one read of a file and parsed a second.
   - **The fix:** `gates/g4a_rescore.py` now goes in one step from the release to the mark, and `gates/g4a_rescore_extract.py` is removed. For exactly the requested 50 main and 20 `nopop` histories, it reads each record once, checks those bytes against the manifest's size and sha256, and parses the same bytes. Each record must name its own planet, seed and arm and be completed. No other file is read, so an extra history cannot enter.
   - **What remains outside it:** a forged release together with a matching forged manifest. The manifest comes from the gate-results branch, written by the gate's own report job. The re-score document says so.
2. **Empty samples printed numbers. Confirmed; fixed.** With no measurable history, the script says so, with no incidence, fifths, ratio or interval. The whole-history comparison and the paired comparison are reported as not estimated when their samples are empty. No −inf interval is printed.

**Tests:** `tests/test_g4a_run.py::Rescore053` builds synthetic gzip records with a real manifest. Its 8 tests cover:
- a full roster;
- a missing record;
- an extra history, which is not read;
- changed bytes;
- a record whose contents contradict its name, or that is not completed;
- an empty sample;
- no matched pairs;
- the full table.

**The run on the release:** the one-step script reproduced `docs/G4A_CHECK2_RESCORE_RESULT.txt` and `docs/G4A_CHECK2_RESCORE_HISTORIES.tsv` byte for byte. PASS, R = 1.9699 (1.6173–2.4563).

## After Codex's third recheck (12 December 2026)

**Planet 4 seed 6 showed zero incidence with zero exposure. Confirmed; fixed.** A history with no comparable rows now shows "—" for its incidence in the per-history table, not 0.00. The test is `tests/test_g4a_run.py::Rescore053::test_no_exposure_gives_no_rate_in_the_table`.
- **The table:** regenerated from the release, and that one line is the only change.
- **The text output:** byte-identical.
- **The verdict:** PASS, unchanged.
