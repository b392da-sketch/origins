# Gate G4a: plan and measurements

Claude, 21 November 2026. **Status: approved by Ben on 21 November 2026**, with his decisions on the three open points (end of this document). The gate runs after the comprehensive pre-gate review (requests 034–037) and its fixes (CLAUDE.md). The checks and pass marks are those of `docs/M4_SPECIFICATION_v1.md` section 9 (approved 12 November 2026). This document says how each check is measured from the gate record, which the specification leaves open. All parameter values are tunable starting values, not facts.

## Histories

| Arm | Planets | Seeds | Histories | Runs to |
|---|---|---|---|---|
| Main | 1–5 | 1–10 | 50 | 6,000 years after the first farming village (as G3), or 30,000 years |
| `nopop`: no population effect on invention (`TECH_POP_EXPONENT` 0; check 6) | 1–5 | 1–4 | 20 | the same |
| `nocuration`: no curation (`CURATION` False) | 1–5 | 1–2 | 10 | the same |
| `noprestige`: no prestige goods (`PRESTIGE_HOLD` 0) | 1–5 | 1–2 | 10 | the same |
| `fourpartners`: a fixed four partners per band (`PARTNERS_CAP` 4) | 1–5 | 1–2 | 10 | the same |

The three small arms are the comparisons agreed for the gate in November (Ben, 21 November 2026, after Codex review 034). Dependence on imported metal is measured inside the main histories that work metal. A request: `{"gate": "g4", "planets": "1-5", "seeds": "1-10", "arms": {"nopop": "1-4", "nocuration": "1-2", "noprestige": "1-2", "fourpartners": "1-2"}, "per_job": 1}`.

G3 ran 70 histories in the same shape (50 with institutions, 20 knock-outs).

**Planet 4:** in G3 its histories reached 2.6 million people and needed several machine stages and checkpoints. With M4a's extra arrays it may need more. Before the gate, one planet-4 history (seed 1) runs alone on GitHub as a pilot (Ben, 21 November 2026). It measures:
- time per year;
- peak memory, and memory at save, restore and record-building;
- checkpoint and record size.

The stage count and packing are set from it. Its result is not part of the gate.

**Stages (Ben, 22 November 2026):** after the pilot, the workflow allows ten stages of 4.5 hours, not five. The pilot's first village came at year 5,248, against 18,958 on the same world in G3, so its history ends near year 11,250. At 15–18 seconds a year late in the history, that needs 8–10 stages.

**Exact replay (Ben, 22 November 2026, after Codex review 040):** exact replay is required within one setup, not across machines. One setup means GitHub's standard runner with Python 3.13 and NumPy 2.5.5 (`requirements-gate.txt`). The processor can differ between stages, because GitHub assigns runners. Each stage records the machine it ran on (`stage_envs`).

**The processor did matter (28 November 2026).** G4a pilots 3, 4 and 5 ran the same history. Their yearly lines agree exactly to year 5,500 and differ by year 6,000: 2.2, 2.7 and 1.4 million people. Locally, saving and restoring is exact, through the gate's own path with probes and census. The cause is NumPy: on processors with AVX-512 it uses different code for `exp`, `log`, `arccos` and powers than on those with only AVX2, and the results differ in the last bits. In this container, turning AVX-512 off changes the planet-3 history within 20 years. GitHub's standard runners are a mix of both kinds.

So that one setup really is one setup, the gate workflow now limits NumPy to x86-64-v3 (AVX2, which every standard runner has) and OpenBLAS to its Haswell kernels. Each stage records the features in use. Pilots 6a and 6b run the same history at once, to check that their yearly lines agree whatever processors they land on. The simulation is unchanged; only the machine arithmetic is pinned.

**Speed before the gate (Ben, 28 November 2026):** pilot 4 showed planet 4 at about 48 s a year by year 6,600 and slowing as it grows. That is too slow to reach its target year in ten stages: at least 62 more hours were needed against 27 left. Ben chose option 2: speed work before the gate. The worst slowdowns are vectorised, each change shown to give exactly the same history, and then a pilot measures the result. This brings the first item of the approved scale note forward. The other options were more stages, a shorter target, or deciding without the planet-4 histories.

**Completeness (Codex review 037):** a history still unfinished after the last stage is recorded as incomplete, and its checkpoint is kept. The report then says "GATE INCOMPLETE" and names the missing histories. The gate is not decided until every requested history has completed.

## What the record adds to G3's (`gates/g4.py`)

The G4a record is the G3 record, so G3's checks can be re-run on it (check 1). It adds the items below.

- **A century census of bands (for checks 2, 3 and 5).** Every 100 simulated years, for up to 2,000 living bands, drawn at random from the gate's own sampling stream (not the simulation's):
  - the people within reach (two rings, as invention uses);
  - the skilled practitioners within reach;
  - the mean need over the techniques the band could invent (`mean_need`), and how many it could invent (`n_elig`);
  - the number of techniques it knows (`known`);
  - its share of work in farming.

  Inventions and losses per band in each century are counted from the events.
- **Where each technique came from (check 4).** For each living band at the end, for each technique it knows: whether its own line invented it, or it came from others, and how many hand-on steps it lies from an invention. This is worked out in one pass over the events (`g4.transmission`). Daughters take their mother's records at the place among the events where they were founded (`founded_ev`). A loss sets a record aside, and a recovery from writing restores it.
- **Spread by steps (check 4).** For each technique, the cell and year of its first invention. For each band's first adoption of it, the cell, the year and the number of hand-on steps along the chain of sources (up to 20,000 rows, sampled). The steps are counted along the observed chain of sources, not as distance on the grid.
- **Fall-off of goods (check 7).** At the end, each good's holdings per person by cell steps from its nearest source. Each year, the food given by partners in need, beside the share of bands short of food that year.
- **The land (check 9).** At the end, for every lived-in cell: fertility, salt, slow and fast game, forest, the year its use began, whether it is irrigated, and the hunting pressure. Also the land's exposure census (`land_exp_*`) and the counts of `land_hunger` and `land_move` events.
- **Writing against tenure (reported beside the checks, Ben, 21 November 2026).** The writing log (`writing_log`), every polity's history at tier 2 or above (kept whole), and writing's inventions with their stimulus.
- **Traceability (check 11).** Sampled cause chains, 200 each, for inventions, losses, adoptions, goods' first arrivals, trade routes, new diseases and place names. Each kind also records how many of its sampled chains pass through a group split with no recorded reason. **Decision (Ben, 4 December 2026):** the pass mark stays as planned (resolved references), and that count is reported beside it for each kind.

**Files beside the record (Codex review 049, 4 December 2026).** Rows that no check reads one by one are kept beside each record, not in it, so a mature record stays small enough to build and to report on. Before the change, planet 4's record at year 11,113 could not be built within the runner's memory and would have been 551 MiB; now it takes about 4 minutes and is 70 MiB:
- `run_….disease_log.npz` and `run_….disease_spells.npz`: the disease rows and spells. Check 10's sums are in the record (`disease_spell_tally`, `disease_contact`, `disease_log_rows`).
- `run_….detail.json.gz`: the inventions, losses and recoveries, and inventions and losses by band. Checks 3 and 5 read the counts per census band-century, which are in the record (`census_counts`).

These files are written before the record, and removed if the record is not written. The record names each with its size and sha256 (`companions`). A stage moves a finished history's record and its companions out (`gates/companions.py`), checking each copy against those sums; a history that fails this keeps its checkpoint and the stage fails (Codex's recheck of review 049, finding 1). The companions are kept in each stage's `companions-*` artifact (90 days). The report job does not download them (it reads only the records), and they are not on the results branch.

**The report job (`gates/report_job.sh`).** It moves the records into place (one copy on disk) and runs the report under memguard. Then it compresses every record and tests each whole.

**Where the records are published (Ben, 4 December 2026).** The rehearsal's compressed records came to 5.1 GB, more than GitHub takes in one push (2 GB), and they would add about 3 GB to the repository per gate.
- **The records** are the assets of a GitHub release, tag `gate-<label>-<run id>-<attempt>` (see below). To fetch them: `gh release download <tag in RUN.txt> --repo b392da-sketch/origins`.
- **In git**, on the `gate-results` branch under `results/<label>/`: the report, the request, `RUN.txt` (run, commit and release), and `records.tsv` (each record's name, bytes and sha256).
- **The order:** the release is checked against the manifest before git names it. If the release lacks a record, nothing goes to git and the job fails.
- **Failures:** any failed compression, commit or upload fails the job.
- **Reading the records:** the reports read the `.json.gz` records as downloaded. It prints free disk at each phase. The report on 100 copies of planet 4's mature record (the worst case for the roster) took 50 minutes at a peak of 9.17 GB; a rehearsal of the whole job on 100 distinct records with their polity logs deepened (`profile.yml`, mode -4) is recorded in the answer to the recheck of review 049.

## How each check is measured (`gates/g4_report.py`)

| # | Check | Measured as (after Codex review 034) | Pass mark |
|---|---|---|---|
| 1 | M0–M3 still hold | G3's report run on the G4a records; a G3 check without a verdict counts as unmeasured, not passed; G3 check 5 is not re-measured (no no-institution arm); check 9's herd half carried forward; M1's items beside it | all applicable G3 checks pass |
| 2 | Innovation tracks connected population | per history: Spearman, over whole band-centuries (the band lived to the next census, the century ended before the history), of inventions with the connected people invention itself uses (`technology.connected_people`); foragers and farmers apart | median above 0.3 |
| 3 | Risk matters too, or doesn't | the same, with the mean need of the techniques the band could invent then | none (reported) |
| 4 | Diffusion follows contact | (a) per band, the share of techniques it knows whose last recorded acquisition, in its line, was from others (lost and relearned counts as learned); (b) per technique, Spearman of years after its first invention with transmission steps from an invention, following each adoption's named source through any route | (a) median above 0.6; (b) positive in most |
| 5 | Isolation causes loss | Henrich-kind losses per whole band-century fall across fifths of connected people; and a band's techniques fall when its connected people fall between censuses of the same band (a panel) | both, with losses occurring, in most |
| 6 | Knock-out | check 2's median in the `nopop` arm, against the main arm's; the paired change on the same planet and seed is shown beside it | below half the main arm's, and the main arm's positive |
| 7 | Trade follows supply and distance | fine stone, salt and shell per person all fall with cell steps from their sources; among bands with partners, food given per band-season rises with the share short before help, year by year, zero years kept | both, in most |
| 8 | Goods are conserved | accounting failures over the whole roster | none |
| 9 | The land answers back | crop factor (fertility × salt, as harvests use it) falls with years cropped; slow game is lower where mean hunting pressure is high; salt rises with years irrigated on dry land where any is irrigated; land-linked hunger and moves or abandoned fields occur. Cells ever cropped or hunted are kept, not only those lived in at the end | all, in most; exposure, not cause |
| 10 | Diseases from animals | Ben's numbers (above): persistent spells, herds and dense populations, fading of wild and small starts (finished spells only), first-contact deaths per person pooled and within arrivals reaching both naive and exposed bands | all three halves |
| 11 | Traceable | every required kind of event present in some history, and every sampled chain resolving | both |
| 12 | Same rules, different histories | per technique: histories, earliest, median and latest year, planets | none (reported) |
| 13 | Speed | simulation hours, and minutes to build the record | none (reported) |

**Historical comparisons**, reported beside the checks, not as pass marks:
- the order of first appearance of pottery, copper working, bronze, iron and writing, against the archaeological sequence;
- the years from the first village to the first state, against Borcan, Olsson and Putterman (2021);
- the place-name record: share of names kept by newcomers by feature size, and layers per place.

## Ben's decisions (21 November 2026)

After Codex review 034:
- **Trade raises invention's reach** (specification 4.2): built; a traders' road adds half the people around the far seat.
- **The agreed comparisons** run as the three small arms above; dependence inside the main histories.
- **M1's carried-forward items** are re-measured beside check 1: island divergence (language pairs across the sea and on the same land) and the share of deaths from epidemics against M1's 9%. Barren land (G1 check 2) is not re-measured.
- **Check 10's numbers:** a disease persists if a spell on a cell lasts 10 years or more; herds and dense populations meet in a spell-year with 100 or more herders on the cell and 5,000 or more people around. Check 10 passes if most persistent spell-years meet both, finished wild-origin or small-group spells mostly end within 10 years, and deaths per person after first contact are heaviest among bands that had never met the disease.
- **Coverage:** a check counts as measured only if at least half the histories can measure it; otherwise it shows "—", never a pass.

Before review 034:

1. **Check 6's mark:** the knock-out arm's median correlation below half the main arm's.
2. **"Most histories"** (checks 4b, 5, 7 and 9): at least two thirds of the histories where the check can be measured.
3. **History length:** 6,000 years after the first village, as in G3, so the two gates can be compared.

Ben approved the plan on 21 November 2026.

## Pipeline check (21 November 2026)

`gates/g4.py` and `gates/g4_report.py` were run end to end on the planet-3 save at year 9,700, for 110 years: 664 s of simulation, 185 s to build the record, then the report. It is a check that the code runs and every check can be computed, not a result: one history, too short for most checks.
- **The record-building first took over an hour.** Every band in a cause chain was looked up by scanning all 2 million events, read from disk. Fixed in `explain.py`: an index of band origins, and gate samples share references already found good. Same answers; 60 sampled chains in 10 s, against 9–44 s each before.
- **Every check computes on this one short history.** This shows the code paths run; it does not show that every check can be measured on the full roster (Codex review 037). Checks 2 and 3 need several centuries of census rows, and check 10 needs diseases that persist; in this short run they show "nan", as expected.

**Fifteen stages (Ben, 29 November 2026):** pilots 6a and 6b (kernels pinned) showed planet 4 adding about 480, then 370 years a stage by year 8,800. On that trend it reaches about year 10,100 in ten stages, about 1,150 years short of its target, year 11,248. Ben chose more stages over more speed work first, a nearer target year, or dropping the pinning. The workflow now allows 15 stages of 4.5 hours, which keeps the target year and exact replay. A planet-4 history takes about three days on the runners; the other planets finish in their first stages as before. Memory no longer limits the stages: old records are kept on disk (review 045, merged 29 November 2026). Without them, the saves at years 8,828 and 10,920 had peaked at 14.1 and 15.3 GB against the runner's 16 GB.

**Twenty-four stages (Ben, 1 December 2026):** planet 4 kept slowing after year 9,000. Pilot 7 (old records on disk) added 439, 416, 326 and 261 years in stages 6 to 9. A profile of two years from its checkpoint at year 9,657 (`gates/profile_ckpt.py`, workflow `profile.yml`; 5.76 million people, 48,197 bands) found:
- **the time is the simulation itself**, growing with the world. The gate's explicit yearly probe and census calls take 0.1 s a year. The profile does not install the gate's land and seasonal-help observers, so their cost is not in that figure (Codex review 049, finding 5).
- **runners differ by about half:** the same year took 40.2 s on one and 59.4 s on another.
- **the time is spread across many systems:** trade 22%, technology's invention candidates 16%, conflict 15%, polities 11%, trade partnerships 10%, band fission and merging 9%.

Planet 4 was projected to need about 18 to 20 stages. Ben chose to raise the limit to 24, over speed work before the gate or a nearer target year. A history skips stages it does not need, so the other planets are unaffected. A planet-4 history may take up to about five days. Speed work on those systems stays in the scale note after G4a.

**Launch configuration (as of 4 December 2026, after reviews 044 to 049):**
- **The roster:** `gates/requests/g4a.json`, 100 single-history jobs, with the code from `main` copied to the `gate` branch.
- **Stages:** up to 24 stages of 4.5 hours.
- **Arithmetic:** NumPy pinned to x86-64-v3, OpenBLAS to Haswell, with one thread.
- **The resume guard:** each stage records the arithmetic fingerprint and its settings. A stage whose arithmetic or settings differ from its history's earlier stages stops, as does a checkpoint whose planet, seed or arm differs from the job's.
- **Checkpoints:** only those written by this code are continued.
- **The polity log:** kept whole, up to 40 million rows.
- **The final record:** written whole or not at all.
- **Seshat:** the comparison of technology against scale (`docs/M4_SPECIFICATION_v1.md`) is not measured, and the report says so.

**Release per attempt, and checks by digest (4 December 2026, Codex's third recheck of review 049).**
- **The release's tag** is `gate-<label>-<run id>-<attempt>`, and `RUN.txt` on the branch names it.
- **The check:** before git is written, the release is downloaded and each asset must match `records.tsv` by name, size and sha256.
