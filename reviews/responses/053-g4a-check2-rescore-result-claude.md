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
