# The followed sample: design (option C)

**Claude, 14 December 2026. Version 2, revised after Codex's review 058 (`reviews/responses/058-followed-sample-design-codex.md`; answer in `058-followed-sample-design-claude.md`).** Ben decided version 1's section 8 on 14 December 2026; those decisions stand and are in section 9. He decided the two more it raised (items 6 and 7) the same day. Nothing is built until Codex has rechecked. The followed sample is built after the history store and the benchmark baseline. Parameter values here are tunable starting values.

Ben chose option C on 12 December 2026 (`docs/SCALE_DESIGN_NOTE.md`, section 4): a two-stage sample of ordinary families followed as named people inside a world otherwise modelled as group counts. ChatGPT's independent literature check (14 December 2026; `docs/research/FOLLOWED_SAMPLE_CHATGPT_2026-12-14.md`, verified sources in "Origins — Sources") is answered point by point here.

## 1. What the sample is for, and what it cannot do

**For:** following ordinary lives in the part of the world held as counts:
- kin (living parents, siblings, children, cousins by age);
- unions (age at first union, widowhood, remarriage);
- fertility and survival as lived;
- moves between bands, polities, farming and foraging, and nearer to or farther from seats;
- lineages: which founding families survive, grow, die out or spread.

**Not for, because the counts cannot represent it** (Codex, review 058, question 5):
- **Wealth, property and inheritance**, until group members hold property (Ben, 14 December 2026: deferred to M6).
- **Unions between bands or polities.** A group cannot move one person to another band without changing the world, so in group mode unions form within a band. Marriage across bands and residence after marriage are measured only where people are individuals (seats).
- **Separation, residence rules, fosterage, adoption, caregiving, and ties between siblings in different households.** Groups model none of these. The sample does not invent them.
- **Lives before the draw.** A family drawn at a cohort has no observed past: earlier unions and children, and children who had already left or died, are unknown. Age at first union and completed fertility need left-truncation treatment, and are reported only for people observed from the start of the relevant span: those born to followed parents.
- **Exact per-polity figures.** With 20 families, a share near 0.5 within one polity is estimated to about ±22 points before design effects. Per-polity figures are descriptive. World and regional figures are the measured ones.

## 2. The rule that keeps the world unchanged

The sample must not change anything the world does, or anything already recorded about it.

**Separate namespace.**
- The sample has its own table of people, its own log of what happens to them, its own numbering, its own random stream (`followed`, appended at the end of `state.STREAMS`), its own names drawn on that stream, and its own settings module (`origins/sample_params.py`).
- It writes nothing into `w.events`, `w.people`, the name allocator or `params.py`. So event numbers, causes, explanations, the gate's parameter digest and the benchmark's fingerprints are unchanged.
- `persist.digest` excludes the `followed` stream and the sample's state, and nothing else.
- The sample has its own digest, covering:
  - its configuration;
  - its live and past records and their links;
  - pending transitions (pregnancies, seat links);
  - cohort and quota state;
  - its stream.

  Appending a stream leaves the existing streams unchanged: Codex compared the initial states and 1,024 draws of all 20 streams with and without a 21st.

**Followed people are a labelled part of a group's counts, counted once.**
- For each group, sex and single year of age, the group holds a count *n* (as now), and the sample holds the followed people in that cell, never more than *n*.
- A followed person records their **band** (not a group row, since rows are compacted and remapped), and their cell is found through the band.
- They are not rows of `w.people`.

**Changes are captured at their source, before counts are combined.** Each function that changes group counts gives the sample the change it made: which cell, how many, the cause or destination. The sample then assigns its share by a draw on its own stream:
- **Decreases:** when *k* people leave a cell of *n* with *f* followed, the number of followed among them is hypergeometric (*k* from *n* with *f* marked), and which ones is uniform. Causes and destinations are shared out the same way among the counts the group drew. This covers:
  - group deaths;
  - hazard, disease and war deaths;
  - maternal deaths (the group's chosen age bucket);
  - transfers, splits and mixed merges.
- **Ageing:** each followed person moves with their cell, including into the open oldest cell.
- **Whole-band moves** (foraging, pastoral, sea crossing) change the band's cell and carry everyone; they are recorded as moves.
- **Same-cell consolidation** merges groups without anyone travelling. It is recorded as a change of group, **not** as mobility.
- **Changes of polity without a move** (conquest, secession) are recorded as such.
- **A band that ends** has no followed people left when it ends; a check asserts it.

**Pregnancies, where exact assignment can fail** (Codex, review 058, finding 1). The group's pregnancy state is a row-wide pipeline of due slots, not tied to women's ages or identities. Its draws can make an exact assignment to named women impossible:
- conceptions at one age can exceed the women of that age (only the row total is capped);
- a transfer draws people by age and pregnancies by slot, independently;
- deaths and capping can cancel slots;
- a maternal death falls on an age bucket chosen apart from who delivered.

The rule, which never changes the group's draws:
- **Conception:** a followed woman not already pregnant conceives with the share the group's draw gives her age: min(conceptions at that age, women there) out of the women there, drawn hypergeometrically. Partnered followed women are drawn first within that number. A conception beyond the women at an age belongs to the row and to no one.
- **A followed pregnancy is a label on one of the row's slots.** When a transfer, death or cap removes slots, the labelled ones go hypergeometrically with them, and a labelled woman who moves keeps her label only if a slot moved with her.
- **Where they cannot be matched, the pregnancy ends in the record as "not representable"** (decision 6). The woman is then not pregnant in the sample, and the slot stays with the row. The births the group delivers are exact: a followed child is born in the band where the group delivers it, to a followed mother whose labelled slot was due.
- **The rate of "not representable" endings is measured and reported** (section 7).

**Partners.** Groups have no couples, only a share of partnered women (`PARTNERED_SHARE`, 0.85).
- A followed adult takes a partner at a yearly rate set so that followed women of 15–49 are partnered in about that share.
- The partner is chosen as `unfold` pairs people (a man about three years older, within 20 years), from the same band's cells not already followed, and given an identity in the sample.
- When a partner dies, the survivor is widowed and may partner again.

**Seats.** A group band that becomes a seat is unfolded into new individuals, with invented couples, parents, ages within the year and pregnancies (`groups.unfold`, called from `polity.py` for up to `NOTABLE_SEATS` polities).
- **Linking:** each followed person there is linked to a different new individual of the same sex and age (without replacement), chosen on the `followed` stream.
- **The recorded break** covers kin links, union and pregnancy. From then on the person's life is the individual's recorded life (their record holds the individual's identifier).
- **An individual band that folds** back into counts, alone or in a mixed merge, returns its linked followed people to the counts in their new cells, with identity continuous and the return recorded.
- Each followed person carries **observation intervals**: in counts, as an individual, ended, with the reason for each change.
- The individuals of seat bands are a complete record of those bands, not part of the probability sample.

**Test:** worlds run with the sample and without it are identical in `persist.digest`, the whole-history digest, every event and cause, and every gate record (measured fields such as `record_seconds` excluded), while the sample's own figures are filled.

## 3. Who is drawn, and with what chance

**The frame.**
- The polity stratum covers polities of tier 1 and above with at least one eligible woman (20–45) in their group bands.
- Polities with no eligible woman are outside the frame for that cohort. So are sub-chiefdom groupings (in the outside stratum) and individual bands. Their population is reported as uncovered.

**Stage 1: polities.**
- Systematic PPS on population among the frame's polities.
- **Certainty units:** a polity whose size is at least the sampling interval is taken with π<sub>i</sub> = 1. The interval is recomputed on the rest until none qualifies, then the remaining places are drawn by PPS.
- Every π<sub>i</sub> is recorded.
- Cohorts every 500 years fill only the places that are empty (section 4).

**Stage 2: anchor women.** In each drawn polity, min(20, *W*) women are drawn uniformly from its *W* eligible women. Each has the chance π<sub>i</sub> · min(20, *W*)/*W*: one when all are taken.

**The outside stratum** (the people in no tier-1+ polity):
1. 500 anchor women a cohort (about 2,500 people) are allocated to the planet's regions in proportion to their eligible women outside polities, by largest remainder.
2. In each region, its *n*<sub>r</sub> anchors are drawn uniformly from its *W*<sub>r</sub> eligible women, each with the chance *n*<sub>r</sub>/*W*<sub>r</sub>.
3. Before any polity exists, the whole draw is this stratum.

**Routes into the sample, and what each record holds** (Codex, review 058, finding 3). A single "chance of inclusion" is not defined for everyone, so each person records their **route**:
- **Anchor:** drawn with a stated chance, as above. Only anchors carry design weights.
- **Attached at the draw:** the anchor's partner and her children are built from the band's cells, with reconstructed links. Their roster rule is fixed:
  - a partner with the partnered share;
  - children allocated from the band's child cells by the group's fertility schedule.

  They have no defined chance of their own, carry no population weight, and are labelled.
- **Partner taken in later:** recorded with the conditions of the choice (age preference, availability). No population weight.
- **Followed descendant:** born to a followed parent and kept by thinning (section 5). Records the conditional chance *q* at that birth, with its risk set (the polity of selection, cohort, year). No marginal chance is claimed.
- **One identity per person.** A child of two followed parents, or an anchor drawn in a later cohort who is already followed, keeps one record, with every route that reached it listed. An already-followed woman drawn as an anchor counts in that cohort's anchor set, flagged.

**Three kinds of estimate**, each stated with its figures:
1. **Contemporary, cross-sectional:** from a cohort's anchors at their draw, with design weights. This is the only population-weighted kind.
2. **Founding-lineage:** what happens to the families of a cohort's anchors, weighted by the anchors' chances; descendants count within their founding family.
3. **Conditional descendant:** among followed descendants, given who was kept. Unweighted, or with the conditional 1/*q* factor for totals over the children at risk at each draw. Labelled as conditional.

**Precision** is computed for the actual design: PPS with certainty units, unequal chances, repeated cohorts, overlapping families and attrition. Cluster-robust (between-polity) variance is used; the simple design effect 1 + ρ(*b* − 1) (United Nations 2005) is only for planning.

## 4. Turnover and the budget

- **A place (slot) is the polity of selection.** It is vacated only when that polity ends. A polity that loses bands to a split, a secession or a partial conquest keeps its slot. Its families who now live elsewhere stay followed, with their current polity recorded.
- **Families of a vacated slot become retired:** still followed while they live. The slot is filled at the next cohort.
- **Extinct families are never replaced.** Extinction is an outcome.
- **Cohorts are kept apart** in every analysis.

**The budget** (Codex, review 058, finding 4; decision 7). The live sample counts every followed person alive: active slots, retired families, the outside stratum, and individuals linked at seats. It is bounded as follows:
- **Total live target:** 12,000 people. Recommended split:
  - 75 active slots × about 100 people;
  - about 2,500 in the outside stratum;
  - about 2,000 shared by retired families.
- **Thinning holds each part to its share** (section 5). Partners are always taken in, so the bound works through births: a part over its share has *q* lowered towards 0 until deaths bring it back.
- **Operating range:** measured on the benchmark fixtures and on long test runs, reported as live followed people by part over time. If it is exceeded for more than a generation, that is reported to Ben.

## 5. Descendants: who stays followed

Ben, 14 December 2026: thinning by chance.
- Each child of a followed mother (or of a followed father whose partner is not followed) is followed with probability *q*.
- *q* is set each year per part (each active slot, the retired pool, each outside region) to hold its share of the budget: 1 when under the share, lower when over.
- The child records *q* and the risk set at that birth (section 3). As Codex shows, the product of a parent's chance and a realised *q* is not a marginal chance, and none is claimed.
- Children not followed exist in the counts as everyone else does.
- Partners are followed while the union lasts.

## 6. The missing half

Ben, 14 December 2026: correct the counts and report both forms.
- A partner taken in from the counts has no recorded parents, siblings or cousins, so kin through partners are missing: about half of grandparents, aunts and uncles and cousins, in panel data (Daw et al. 2016).
- Kin figures are reported as observed, and corrected by doubling the affected kinds.
- **The correction is validated, not assumed** (Codex, review 058). Daw et al.'s result depends on how kin go missing, and a new partner, an ended line, a seat link or a thinned descendant can each make the missing side differ. So the correction is checked against the reference (section 7, comparison ii) by kin type, age, cohort and observation status. The report says where it holds and where the counts stay partial. An observed zero stays zero.

## 7. Checks

1. **The world unchanged** (section 2's test).
2. **Accounting at every transition** (Codex, review 058, finding 6). Each transition is reconciled by band, sex, age and cause, destination or due slot. At each checkpoint:
   - identities are unique;
   - every followed person in counts is in one cell, with no cell over its count;
   - partner links are reciprocal;
   - parent and newborn links agree;
   - labelled pregnancies are within the row's slots;
   - observation intervals do not overlap.
3. **A census overlay:** a run in which every person of some bands is followed must use up every count and every change exactly, wherever the counts allow an exact assignment. The "not representable" endings are counted where they do not.
4. **Three comparisons with fully individual worlds** (small worlds with a high `INDIVIDUAL_THRESHOLD`; the test asserts no group exists in them), with the estimands and error measures fixed before any result is used for acceptance:
   - **(i) Sampling error alone:** a reference sampler draws anchors from the real individuals of a fully individual run by the same two-stage rules and reads their actual links, compared with that run's census.
   - **(ii) Reconstruction error:** the same known history seen as counts (an aggregate view), with the overlay run on it, compared with the true links. This is where the kin correction and the "not representable" rate are validated.
   - **(iii) Modelling difference:** replicated hybrid runs against replicated fully individual runs.
5. **Kin against the Caswell matrix model** for matched rates, as a check on expected biological kin only.
6. **Replay and saves:** a save and reopen in the middle of a cohort, with pregnancies and seat links open, gives the same sample digest, live and past records, configuration, pending transitions, cohort and quota state, and stream. The world's digests and the benchmark fingerprints stay unchanged.
7. **Cost:** the sample's time and memory at the benchmark fixtures.

## 8. Order of work

After the history store (the sample's past records belong in it):
1. the sample's namespace, table, stream, digest, and the unchanged-world test;
2. deaths in all systems, ageing and whole-band moves, with the accounting checks;
3. conceptions, pregnancies, deliveries and partners;
4. transfers, splits, merges, consolidation, seats and folds;
5. the frame, the two stages, cohorts, routes, turnover, budget and thinning;
6. the comparisons of section 7, then figures for the gates and the observatory.

Each step is reviewed by Codex before the next.

## 9. Decisions

**Ben's decisions (14 December 2026):**
1. 75 polities × 20 families;
2. correct the kin counts and report both forms (now validated as section 6 says);
3. thin descendants by chance (with conditional chances recorded, section 5);
4. at seats, link and record the break (now without replacement, with returns to the counts at a fold, section 2);
5. wealth, property and inheritance stay outside the sample until group members hold property (M6).

**Raised by review 058; Ben decided both on 14 December 2026, choosing (a) in each:**

6. **Pregnancies the counts cannot match:**
   - **(a) Recommended:** end them in the record as "not representable", measure how often it happens, and report it. The world is unchanged.
   - **(b)** Change the group model so pregnancies are tracked by the mother's age. That changes the world, so it would be a model change with its own review and gate reruns, not part of the sample.
7. **The live budget:**
   - **(a) Recommended:** a total of 12,000 live followed people: about 7,500 in active slots, 2,500 outside polities and 2,000 for retired families, each held by thinning.
   - **(b)** Retired families recruit no more descendants (their *q* is 0), so their lines end within a generation: a tighter budget, but lineages through ended polities are lost.
