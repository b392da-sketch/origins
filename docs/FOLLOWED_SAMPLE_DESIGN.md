# The followed sample: design (option C)

**Claude, 18 December 2026. Version 5, revised after Codex's third recheck of 058 (version 4: after the second recheck (version 3: 14 December, after the first recheck). Version 2, revised after Codex's review 058 (`reviews/responses/058-followed-sample-design-codex.md`; answer in `058-followed-sample-design-claude.md`). Codex review 058 closed (967dc96); all decisions made by Ben. Settled for building after the history store.** Ben decided version 1's section 8 on 14 December 2026; those decisions stand and are in section 9. He decided the two more it raised (items 6 and 7) the same day. Nothing is built until Codex has rechecked. The followed sample is built after the history store and the benchmark baseline. Parameter values here are tunable starting values.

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
- **Conception** (Codex, recheck of 058, finding 1):
  - The risk set at age *a* is the *n*<sub>a</sub> − *l*<sub>a</sub> women there not carrying a labelled pregnancy (*l*<sub>a</sub> labelled), of whom *f*<sub>a</sub> are followed.
  - Of the group's *c*<sub>a</sub> conceptions at that age, *X* go to followed women. *X* is drawn hypergeometrically: min(*c*<sub>a</sub>, *n*<sub>a</sub> − *l*<sub>a</sub>) draws from *n*<sub>a</sub> − *l*<sub>a</sub>, with *f*<sub>a</sub> marked. *X* is fixed first.
  - Then the *X* women are chosen: partnered followed women uniformly first, then unpartnered.
  - The other *c*<sub>a</sub> − *X* conceptions are anonymous slots of the row. The accounting tallies separately those that went to anonymous women and those beyond the risk set ("anonymous by excess"). Neither is an ending.
- **A followed pregnancy is a label on one of the row's slots.**
  - **At a transfer**, for each due position *d*: of the labelled women whose person draw moved them (*M*<sub>d</sub>) and the slots the group moved (*S*<sub>d</sub>), min(*M*<sub>d</sub>, *S*<sub>d</sub>) labels move, chosen uniformly among the moved women. Likewise min(*R*<sub>d</sub>, *T*<sub>d</sub>) labels stay among those who stayed (*R*<sub>d</sub> women, *T*<sub>d</sub> slots).
  - **When deaths or the cap remove slots,** labelled slots go hypergeometrically among the row's slots at that position.
  - **Labels left unmatched end** as "not representable". An ending removes no group slot and is not a miscarriage or a death.
  - **A maternal death** assigns the cause "childbirth" to whoever the general rule picks in the group's chosen age bucket. It does not say that she had just delivered, and the sample records no such link.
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
- **The outside stratum** covers every eligible woman in a group band that belongs to no tier-1+ polity: in sub-chiefdom groupings (tier 0) or in no grouping at all. Such women are covered through the outside draw, with their own chances. They are not uncovered.
- **Uncovered** for a draw (Codex, second recheck of 058, finding 3):
  - polities of tier 1 and above with no eligible woman in their group bands;
  - individuals of individual bands (seats);
  - outside regions given no places in that draw.

  The report gives the covered eligible population of each stratum beside the whole population, and an estimate is called world-wide only for what the frame covered.

**Stage 1: polities.**
- Systematic PPS on population among the frame's polities.
- **Certainty units:** a polity whose size is at least the sampling interval is taken with π<sub>i</sub> = 1. The interval is recomputed on the rest until none qualifies, then the remaining places are drawn by PPS.
- **Shortfall:** when the frame holds no more polities than the draw's places (for example three chiefdoms against 15 places), every one is a certainty unit (π<sub>i</sub> = 1). The unused places are reported, not carried to another stratum or a later draw.
- Every π<sub>i</sub> is recorded.
- Draws follow the rotation of section 4 (decision 8).

**Stage 2: anchor women.** In each drawn polity, min(20, *W*) women are drawn uniformly from its *W* eligible women. Each has the chance π<sub>i</sub> · min(20, *W*)/*W*. When all are taken, that is π<sub>i</sub>: one given that the polity was drawn.

**The outside stratum** (the people in no tier-1+ polity):
1. The draw's anchor women are allocated to the planet's regions in proportion to their eligible women outside polities, by largest remainder, never giving a region more places than it has eligible women. Places that cannot be filled are left unfilled and reported.
2. In each region, its *n*<sub>r</sub> anchors are drawn uniformly from its *W*<sub>r</sub> eligible women, each with the chance *n*<sub>r</sub>/*W*<sub>r</sub> (at most 1).
3. A region with no places in a draw is reported as uncovered for that draw's estimates.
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
1. **Contemporary, cross-sectional:** from one rotation group's anchors at their draw date, with design weights, for the frame of that draw (the polities and regions that had a chance, with the uncovered population stated). This is the only population-weighted kind.
2. **Founding-lineage:** what happens to the families of a cohort's anchors, weighted by the anchors' chances; descendants count within their founding family.
3. **Conditional descendant:** among followed descendants, given who was kept. Unweighted, or with the conditional 1/*q* factor for totals over the children at risk at each draw. Labelled as conditional.

**Precision** is computed for the actual design: PPS with certainty units, unequal chances, repeated cohorts, overlapping families and attrition. Cluster-robust (between-polity) variance is used; the simple design effect 1 + ρ(*b* − 1) (United Nations 2005) is only for planning.

## 4. Rotation, turnover and the budget

**Rotation** (Codex, recheck of 058, finding 3; decision 8). A sample that only refills empty places gives polities already in it no chance in later draws, so no later cohort would be a probability sample of its world.
- **The proposal:** a rotating panel, as household surveys use. Every 100 years, one rotation group is drawn from the whole frame of that date:
  - 15 polities by stage 1 (PPS, certainty units), including polities already in the sample;
  - 20 anchors in each by stage 2;
  - 100 anchors from the outside stratum.
- **Each group stays active for 500 years** (five rotations), so about 75 polity slots are active at a time.
- **Retiring:** when a group's time ends, or its polity ends, its families become retired: still followed while they live. A polity drawn again in a new group gets new anchors there, flagged where they are already followed.
- **What each group gives:** a probability sample of the world at its draw date. Contemporary estimates are made per group at that date; nothing in the design makes an older group represent a later world.
- Extinct families are never replaced, and groups are kept apart in every analysis.
- A polity that loses bands to a split, a secession or a partial conquest is still the polity of selection. Its families who now live elsewhere stay followed, with their current polity recorded.

**The budget** (Codex, recheck of 058, finding 4). The live sample counts every followed person alive: active groups, retired families, the outside stratum, and individuals linked at seats.
- **The target** is 12,000 (Ben, 14 December 2026): about 7,500 active in polities, 2,500 outside, 2,000 retired. It is a target held by feedback, not a bound: rotations and partners can add people when no births are followed. Overshoot is reported as such.
- **Each live person counts once, in one part** (Codex, second recheck of 058, finding 4): the part of their newest route that is still active (an active polity slot, or an outside region of an active group). If none is active, they belong to the retired pool. A person reached by several routes is listed under all of them, but counted only in that one part.
- **Each part's target *T*** (Codex, third recheck of 058, finding 4) is five people per anchor drawn into it. That is the 100 people per 20 families of an active polity slot.
  - An active polity slot: *T* = 5 × its anchors (100 when all 20 were drawn).
  - An outside region of an active group: *T* = 5 × that region's anchors in that group. With 100 outside anchors a group and five active groups, that sums to 2,500.
  - The retired pool: *T* = 2,000.
- **The feedback rule**, reproducible: at the start of each year, for each part (each active polity slot, each outside region of an active group, the retired pool), with live count *L* and target *T*:

  *q* = 1 if *L* = 0; otherwise *q* = min(1, max(*q*<sub>min</sub>, (*T*/*L*)<sup>4</sup>)), with *q*<sub>min</sub> = 0.05.

  *q* never reaches 0, so every birth at risk has a positive chance, and the conditional 1/*q* totals stay defined.
- **The *q* that governs a birth** is that of the mother's part at the start of the year, or the father's part when the mother is not followed. The child's record names that part and *q* as its risk set.
- **The rotation threshold** of 15,000 live followed people (Ben, decision 9). It governs when rotations are admitted; it is not a cap on the population.
  - Rotations are kept in a queue in order of their due dates. A rotation due when the live count is 15,000 or more stays in the queue.
  - **At each yearly check, at most one rotation is admitted:** the oldest in the queue, if the live count at that check (start of year, after the previous year's changes) is below 15,000. It is drawn from that year's frame. Its 500 active years count from its admission, and its due and admission dates are both recorded. Any others wait for later checks, each against the count of its own year.
  - **The queue** (due dates, postponements and admissions) is part of the sample's saved state and digest, so a restored world admits the same rotations in the same years.
  - Partners are still taken in and births still followed by thinning, so the count can pass 15,000 without any rotation (for example from 14,999 by two partners). That is recorded as overshoot, apart from the admission decision.
- **Reported:** the live count by part over time, the overshoot against 12,000 (as overshoot, not breach), any postponement, and the operating range on the benchmark fixtures and long test runs.

## 5. Descendants: who stays followed

Ben, 14 December 2026: thinning by chance.
- Each child of a followed mother (or of a followed father whose partner is not followed) is followed with probability *q*.
- *q* is set each year per part by the feedback rule of section 4, never below *q*<sub>min</sub> = 0.05. A birth uses the *q* of its mother's part (or the father's, when the mother is not followed).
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
5. the frame, the two stages, rotation, routes, turnover, budget and thinning;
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

**Raised by Codex's recheck of 058; Ben decided both on 14 December 2026, choosing (a) in each:**

8. **Cohorts:**
   - **(a) Recommended:** a rotating panel. Every 100 years, 15 polities (from the whole frame, occupied ones included) with 20 anchors each, plus 100 outside anchors; each group active for 500 years, then retired. Each group is a probability sample of the world at its date.
   - **(b)** As in version 2: cohorts every 500 years refill only empty places. Simpler, but only the first cohort is a probability sample of its world; later ones describe vacancy-filling, not the population.
9. **The live count:**
   - **(a) Recommended:** 12,000 is a target held by the feedback rule (*q* never below 0.05), with a threshold of 15,000 at or above which new rotation groups are postponed (a rule for admitting rotations, not a population cap).
   - **(b)** Another limit Ben prefers.
