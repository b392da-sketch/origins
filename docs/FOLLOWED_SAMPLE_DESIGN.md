# The followed sample: design (option C)

**Claude, 14 December 2026. Ben decided section 8 on 14 December 2026; for Codex's review (request 058).** Ben chose option C on 12 December 2026 (`docs/SCALE_DESIGN_NOTE.md`, section 4): a two-stage sample of ordinary families followed as named people inside a world otherwise modelled as group counts. That section lists what this design must settle: quotas, turnover, weights and precision. ChatGPT's independent literature check (14 December 2026; `docs/research/FOLLOWED_SAMPLE_CHATGPT_2026-12-14.md`, verified sources in "Origins — Sources") added seven points: spread, per-polity precision, the missing half, keeping every record, descendants multiplying, separate cohorts, and validation against fully individual worlds. All are answered here. Nothing is built until Ben decides section 8 and Codex has reviewed the design. The followed sample is built after the history store and the benchmark baseline. Parameter values here are tunable starting values.

## 1. What the sample is for, and what it cannot do

**For:** following ordinary lives through time in the part of the world held as counts, which today has no individuals:
- kin (how many living parents, siblings, children, cousins a person has, by age);
- marriage (age at first union, widowhood, remarriage, who marries whom across bands and polities);
- fertility and survival as lived by individuals;
- moves between bands, polities, farming and foraging;
- lineages: which founding families survive, grow, die out or spread.

These give the gates and the observatory figures that today exist only for the individuals at seats, who are not ordinary people.

**Not for, as the world stands:**
- **Wealth, property and inheritance.** People in groups hold no property of their own; groups share their band's food and stores. A followed person in a group can have no wealth that the world does not give them. Inheritance and wealth mobility become measurable only when a later milestone gives group members individual property (M6 plans markets and money). Until then, the sample measures mobility as moves between bands, polities, ways of life and distance from seats.
- **Exact per-polity figures.** Thirty or fewer families estimate a share within one polity only to about ±18 points (ChatGPT's calculation). Per-polity figures from the sample are descriptive; world and regional figures are the measured ones.

## 2. The rule that keeps the world unchanged

The sample must not change anything the world does. A run with the sample and one without must have the same world (G1-style). So:

- **Followed people are a labelled part of a group's counts, counted once.** For each group row, sex and single year of age, the group holds a count *n* (as now), and the sample holds a list of the followed people in that cell (never more than *n*). They are not rows of `w.people`, which holds the individuals of individual bands, so no total counts them twice.
- **The group's step runs exactly as now.** Then the followed people are given their share of what happened, by draws on a new random stream, `followed`, appended at the end of `state.STREAMS`.
  - Appending a stream leaves every existing stream's seed unchanged: `SeedSequence.spawn` gives each child by its index.
  - `persist.digest` must not change either. It hashes every stream's state, so it excludes the `followed` stream and the sample's table. The sample has its own digest.
  - The benchmark's frozen baseline and the history store's G7 stay valid.
- **The general rule for any decrease.** When *k* people leave a cell of *n* in which *f* are followed (deaths, a maternal death, a transfer, a split, a merge), the number of followed people among them is drawn hypergeometrically (*k* from *n* with *f* marked). Which ones is drawn uniformly. Causes of death are shared out in the same way among the cause counts the group drew.
- **Ageing:** the group shifts its ages once a year, and each followed person's cell moves with it.
- **Births:**
  - **Conception:** the group draws conceptions per age. Those at each age are assigned to the followed women of that age who are not already pregnant, hypergeometrically. Partnered followed women come first, and a followed woman without a partner who conceives has an unknown father.
  - **Delivery:** a followed pregnancy is delivered with the group's deliveries in the same slot of the pregnancy pipeline. The child's sex is drawn from the group's girls and boys, and the child exists in the counts already.
  - Whether the child is followed is decided by section 5.
- **Partners:** groups have no couples, only a share of partnered women (`PARTNERED_SHARE`, 0.85).
  - **Taking a partner:** a followed adult takes a partner at a yearly rate set so that followed women of 15–49 are partnered in about that share. Choosing the partner works as `unfold` pairs people: a man about three years older, within 20 years.
  - **The partner is drawn from the same band's counts,** from the cells of the right sex and age not already followed, and given an identity and a name (drawn on the `followed` stream, not `names`). They now belong to the sample. Nobody is added to or taken from the counts.
  - **When a partner dies** (drawn as above), the survivor is widowed and may take a partner again.
- **Moves:** transfers, splits and merges carry followed people as the general rule says. A followed family can be separated by a split, as real families are.
- **Seats.**
  - A group band that becomes a seat is unfolded into new individuals, whose couples and parents `unfold` invents on the `founding` stream (`polity.py`).
  - The world must not change, so a followed person there is linked to one of the new individuals of the same sex and age, chosen on the `followed` stream. From then on their life is that individual's recorded life.
  - The followed record keeps its own kin links up to that point. The invented links from `unfold` are recorded as a break ("kin links re-drawn when the band became a seat"). Decision 4 asks Ben whether to keep this or to stop following such families.
  - An individual band that folds into a group ends its individuals' records, as now. The individuals of seat bands are a complete record of those bands, not part of the probability sample.

**Test:** a set of worlds run with the sample and without it are identical in `persist.digest`, the whole-history digest and every gate record, while the sample's own figures are filled.

## 3. Who is drawn: the two stages

**Families as the unit.** The counts have no households, so a family is built when it is drawn:
- a woman of 20–45 chosen uniformly from the eligible women of the drawn polity's group bands;
- a partner, with the `PARTNERED_SHARE` chance, drawn as in section 2;
- her children, from the band's cells of the right ages.

Their pasts before the draw (who their parents were, earlier partners) are not known. They are recorded as reconstructed at the draw, not as observed history.

**Stage 1: polities.**
- Polities (simple chiefdoms and above) are drawn with probability proportional to their population, by systematic PPS on the current list. Each drawn polity's chance π<sub>i</sub> is recorded.
- Draws happen in **cohorts** every 500 years: each cohort fills the empty places up to the target number of followed polities (decision 1).
- Before any polity exists, and for the people outside polities at every cohort, a second stratum draws families from bands outside polities by region, with probability proportional to regional population. That is about 2,500 people (500 families) in all.

**Stage 2: families.**
- In each drawn polity, *m* women are drawn uniformly from its *W* eligible women (decision 1 sets *m*), or all of them if *W* < *m*. Each has the chance π<sub>i</sub> · *m*/*W*, recorded.
- **A shortfall is left unspent** (section 4 of the scale note), so stated chances stay true.

**Each person's record** holds:
- their cohort, their stratum and polity of selection, their family at selection;
- their route into the sample: drawn, born to a followed parent, or partnered in;
- their chance of inclusion;
- their current band and polity.

## 4. Turnover: what happens when places end

- **A followed polity that ends, splits or is conquered:** its families stay followed. They keep their original polity of selection, and their current polity is recorded as it changes. The place becomes empty and is filled at the next cohort draw, not at once.
- **Extinct families are never replaced.** Extinction is an outcome, and is kept in the record (Calderón-Bernal et al. 2025; Zhao 2001).
- **Cohorts are kept apart.** Analyses say which cohort a figure comes from. A founding cohort answers questions about founders and their descendants; a later cohort describes the world when it was drawn.

## 5. Descendants: who stays followed

**The problem.** If every child of a followed parent is followed, and each followed adult brings in a partner, the followed population doubles about every generation: 2<sup>20</sup> after 20 generations, about 500 years. The rule (decision 3):

- **Proposed:** each child of a followed mother (or of a followed father whose partner is not followed) is followed with probability *q*.
  - *q* is set separately for each polity of selection, each year, so that its followed living people stay near the target: *q* = 1 while under target, and lower when over.
  - The child's chance of inclusion is the parent's times *q*, recorded.
  - Children not followed exist in the counts as everyone else does, and are recorded as "not followed".
- **Partners are always followed** while the union lasts, so that families stay whole.
- **The budget across the world** is then about the target number of polities × people per polity, plus the outside stratum.

## 6. The missing half

A partner drawn from the counts has no recorded parents, siblings or cousins. So kin counted through partners are missing: about half of grandparents, aunts and uncles and cousins, as in panel data (Daw et al. 2016). Decision 2:
- **(a) Proposed:** no records for partners' kin. Kin figures from the sample are reported in two forms: as observed, and corrected by doubling the affected kinds of kin as Daw et al. did (grandparents, aunts and uncles, cousins), with the correction checked against fully individual worlds (section 7).
- **(b)** At each union, give the partner's living parents and siblings compact records drawn from the partner's band's cells, with reconstructed links. Fuller kin, at the cost of the budget and of more reconstructed (not observed) links.

## 7. Checks

1. **The world unchanged** (section 2's test).
2. **Accounting:** every followed person is in exactly one group cell or is an individual. No cell has more followed than counted. Every death, birth and move of a followed person matches one in the group.
3. **Weights:** the sample's weighted age-and-sex structure matches the groups' within the design's sampling error. That error is computed for clustering (design effect 1 + ρ(*b* − 1), United Nations 2005), unequal chances and attrition.
4. **Against fully individual worlds** (ChatGPT, point 7). Small worlds run with every person individual (a high `INDIVIDUAL_THRESHOLD`) are the reference, in two ways, each with many replications:
   - **(i)** the sample drawn inside a fully individual world, against that world's census: sampling error alone;
   - **(ii)** the hybrid world's sample, against the fully individual world's figures: the error of groups plus sample.

   The figures compared are kin counts, age at first union, widowhood, lineage survival and moves. The acceptance tolerances are set with Ben when the first results are in, not before.
5. **Kin against the Caswell matrix model** for the same rates, as a reference.
6. **Replay and saves:** the sample's table and stream round-trip exactly. Its digest is part of replay tests, and `persist.digest` stays unchanged.
7. **Cost:** the time and memory of the sample at the benchmark fixtures, reported.

## 8. Decisions for Ben

**Ben's decisions (14 December 2026):**
1. 75 polities × 20 families;
2. correct the kin counts and report both forms;
3. thin descendants by chance, with chances recorded;
4. at seats, link and record the break.
5. wealth, property and inheritance stay outside the sample until group members hold property (M6).


1. **Spread or depth, for the same budget of about 1,500 families in polities.** With an intra-cluster correlation of 0.05, the effective number of independent families (United Nations 2005 formula; ChatGPT's table) is:

   | Option | Polities × families | Design effect | Effective families |
   |---|---|---|---|
   | as option C | 50 × 30 | 2.45 | 612 |
   | | 75 × 20 | 1.95 | 769 |
   | | 100 × 15 | 1.70 | 882 |

   More polities give better world and regional figures; more families per polity give denser local kin and marriage networks to observe. **Recommended:** 75 × 20, a middle course: world figures with about 20% less variance than 50 × 30 (intervals about 11% narrower), while each polity keeps about 100 people, enough families for local marriages among them to be seen. 100 × 15 gains a little more (intervals about 17% narrower) with 75 people per polity.
2. **The missing half:** (a) correct kin counts and report both forms (recommended), or (b) give partners' close kin compact records.
3. **Descendants:** thinning by *q* per polity of selection to hold the budget, with chances recorded (recommended), or another rule Ben prefers (for example, following only one child's line per family).
4. **A followed family whose band becomes a seat:** link them to the unfolded individuals and record the break in kin links (recommended, so lineages through seats are kept), or stop following them there (no invented links, but a sample biased away from places that become seats).
5. **What the sample measures:** Ben accepts that wealth, property and inheritance are outside it until group members hold property (section 1), or asks for that to be designed now.

## 9. Order of work

After the history store (the sample's records of the dead belong in it, with the other history), the steps are:
1. the sample's table, stream and the unchanged-world rule for deaths and ageing, with the test of section 2;
2. births, conceptions and partners;
3. moves, splits, merges and seats;
4. the two-stage draws, cohorts, turnover and descendants;
5. the checks of section 7, then figures for the gates and the observatory.

Each step is reviewed by Codex before the next.
