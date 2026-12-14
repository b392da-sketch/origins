---
title: Sampling families in a large-scale civilisation simulator
revision: Source-checked export of the preceding research response
verification_date: 2026-12-14
status: Research and provisional engineering recommendations; not approved design decisions
format: UTF-8 Markdown with LaTeX equations
---

# Sampling families in a large-scale civilisation simulator

**Scope.** A hybrid civilisation simulator maintains millions of people as aggregate age–sex counts and follows a probability sample of named ordinary households over millennia. The proposed sampling design selects polities with known probabilities, then approximately 30 households per selected polity. This document retains the preceding response's substantive sections, equations, tables, and recommendations, with source checks and corrections. Stable DOI links and ordinary URLs are provided so another AI can retrieve sources without relying on chat-specific citations. Short quotations are exact excerpts where verified; other material is paraphrased. A study's sample size is not evidence that it is a universal minimum. Access statements specify what was checked, not a claim to have read every page.

## 1. Executive conclusion

The literature supports elements of the proposed architecture: representing most people through aggregate demographic counts while maintaining a longitudinal sample of individually represented families. It does not validate the complete architecture over millennia.

Distinguish three populations:

- **Observation population:** named individuals and families whose lives are followed.
- **Interaction population:** people with whom those individuals can marry, reproduce, exchange resources, inherit property and form social relationships.
- **Statistical population:** the entire population about which conclusions are drawn.

These populations need not be identical. Making them identical when following only 30 households per polity risks demographic distortions.

**Thirty founding households per sampled polity is a defensible starting point for a geographically distributed longitudinal panel. It is not a sufficient self-contained marriage market by default, nor sufficient for precise estimates of most polity-specific demographic characteristics.**

| Component | Proposed starting specification |
|---|---:|
| Founding households per sampled polity | 30 |
| Sampled polities or subdivisions per major analytical region, where available | 30–60 |
| Founding households per analytical region | 900–1,800 |
| Initial named individuals per region, assuming 4–6 per household | 3,600–10,800 |
| Founding households in an initial world-scale pilot | 3,000–6,000 |
| Marriage market | Entire eligible local and regional population |
| Initial kinship depth | 3–4 generations, where feasible |
| Descendant following | Both maternal and paternal |
| Geographic following | Permanent, independent of political boundaries |
| Sample replenishment | Probability-based supplementary cohorts |
| Historical records | Permanent, including extinct lineages |

These are **engineering recommendations informed by literature**, not published universal minimum sample sizes. Adoption should be conditional on convergence testing.

## 2. Demographic microsimulation literature

### 2.1. Hammel — Long-duration SOCSIM populations

**Citation:** Hammel, E. A. (2005). Demographic dynamics and kinship in anthropological populations. *Proceedings of the National Academy of Sciences*, 102(6), 2248–2253. https://doi.org/10.1073/pnas.0409762102. [Full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC548587/).

**Verified quotations (Methods):** “Each run began with the same starting population of 5,000 persons”; “Each run lasted 1,000 years”.

| Parameter | Specification |
|---|---:|
| Initial population | 5,000 people |
| Simulation duration | 1,000 years |
| Prior demographic history | 100 years |
| Replications per scenario | 100 |
| Demographic scenarios | 6 |
| Total runs | 600 |
| Kinship measurement interval | 25 years, beginning at year 500 |

**Measured:** Changes in surviving kin and kinship distributions under different fertility and mortality regimes and demographic shocks. **Small-sample issue:** Demographic stochasticity matters; the study does not establish 5,000 as a minimum through a sample-size experiment. **Outside individuals:** Linked simulated population, with marriage between agnates prohibited; not a sparse panel embedded in an anonymous population. **Relevance:** High; repeated millennium-long simulations provide a validation precedent. **Access:** Methods and metadata verified from indexed full text; not an exhaustive reading.

### 2.2. Calderón-Bernal, Alburez-Gutierrez and Zagheni — Genealogical survival and sampling bias

**Citation:** Calderón-Bernal, L. P., Alburez-Gutierrez, D., & Zagheni, E. (2025). Analysing biases in genealogies using demographic microsimulation. *European Journal of Population*, 41, Article 34. https://doi.org/10.1007/s10680-025-09756-4. [Full text](https://link.springer.com/article/10.1007/s10680-025-09756-4).

**Verified Methods excerpts:** “populations of about 15,000 individuals in 1751”; “approximately 100,000 individuals per simulation”; “we randomly selected 10% of individuals”. The last refers to those alive at the end of 2022.

| Parameter | Specification |
|---|---:|
| Population after initialization | Approximately 15,000 |
| Population in 2022 | Approximately 100,000 per run |
| Genealogist sample | 10% |
| Approximate sampled genealogists | 10,000 per run |
| Independent runs | 10 |
| Initialization period | 100 years |
| Historical observation period | 1751–2022 |
| Retrospective direct ancestry depth | Nine generations |

**Measured:** Effects of survivorship, incomplete collateral kin and selective omissions on demographic estimates.

| Genealogical recording method | Total fertility rate bias | Life expectancy at birth bias |
|---|---:|---:|
| Direct ancestors only | ≈ −42% | ≈ +33% |
| Direct ancestors and their offspring | ≈ +21% | ≈ +1.8% |

These reported relative differences demonstrate that large samples cannot compensate for systematically incomplete genealogy. **Outside individuals:** Complete SOCSIM populations provided the benchmark; family trees were extracted retrospectively, deduplicated in relevant experiments and compared against the benchmark. Partnerships were simulated by selecting single men when previously single women gave birth; this is not a complete historical marriage model. **Limitations:** Simplified partnerships, structural biases studied rather than all real-world biases, and no demonstration of a sparse aggregate-backed individual layer. **Implication:** Retain extinct families, unmarried people, childless adults, collateral relatives and early deaths; do not record only successful reproductive lines. **Access:** Published Methods and abstract/results checked.

### 2.3. Zhao — CAMSIM and Chinese lineage survival

**Citation:** Zhao, Z. (2001). Chinese genealogies as a source for demographic research: A further assessment of their reliability and biases. *Population Studies*, 55(2), 181–193. https://doi.org/10.1080/00324720127690. [Accessible article copy](https://www.academia.edu/126051505/Chinese_genealogies_as_a_source_for_demographic_research_A_further_assessment_of_their_reliability_and_biases).

**Verified excerpt:** “3,000 males, their spouses, and their descendants of nine generations”. The indexed article also reports roughly 16 million people in 3,000 lineages across ten generations, including founders.

**Measured:** Whether surviving Chinese genealogies favour lineages with particular demographic experiences. **Model:** CAMSIM, an ego-centred microsimulator. **Bias:** Surviving patrilineages are not necessarily representative of the original population. **Outside individuals:** CAMSIM generates spouses of appropriate age and sex at marriage rather than selecting from an existing population; it does not establish a consistent shared external population or validate all pedigree overlap rules. **Implication:** Useful alternative to full-population SOCSIM for founder-centred family histories, and evidence that unrestricted descendants can be computationally substantial. **Access:** Publisher metadata and indexed article methods excerpts verified; not a complete implementation audit.

**Supplementary experiment:** Zhao, Z. (2014). *The survival of lineage populations in the past: A simulation study*. Australian National University, School of Demography seminar. [Seminar description](https://demography.cass.anu.edu.au/sod/events/survival-lineage-populations-past-simulation-study). Verified excerpt: “simulate 3000 male egos and their descendants of ten generations”. The description reports more than ten million simulated individuals. This is a seminar, not a verified peer-reviewed publication.

### 2.4. Zinn — Closed marriage markets

**Citation:** Zinn, S. (2012). A mate-matching algorithm for continuous-time microsimulation models. *International Journal of Microsimulation*, 5(1), 31–51. https://doi.org/10.34196/ijm.00066. [Full text](https://microsimulation.pub/articles/00066/).

**Verified excerpt:** “The initial population consisted of 139,048 males and 134,910 females”. The total was 273,958, representing 2% of the Netherlands population aged 0–63 on 1 January 2004.

**Measured:** Continuous-time marriage and cohabitation matching, including age and educational assortativity. **Small-pool issue:** Section 4.2.3 reports more difficulty matching older seekers because their eligible pools were thinner; approximately one tenth of seekers required extended search periods and 5,397 remained unmatched over 17 years. These are outcomes in the tested model, not a controlled experiment varying total population size. **Outside individuals:** Closed simulation, partners matched internally rather than generated from the unrepresented population. **Implication:** A 150-person panel of a 50,000-person polity should not artificially define the polity's full marriage market. **Access:** Full-text methods and results sections verified.

### 2.5. Spielauer and Zagheni — Open versus closed microsimulation

**Citations:**

- Spielauer, M. (n.d.). *Microsimulation approaches*. Statistics Canada, Modgen documentation, Chapter 2. [Chapter PDF](https://www.statcan.gc.ca/en/microsimulation/modgen/new/chap2-eng.pdf#page=6).
- Zagheni, E. (2015). Microsimulation in demographic research. In *International Encyclopedia of the Social & Behavioral Sciences* (2nd ed.). Elsevier. [Author's chapter PDF](https://zagheni.net/uploads/3/4/4/7/34477700/microsimulation_in_demographic_research.pdf#page=4).

**Verified excerpts:** Spielauer: “sample is too small, it becomes unlikely that reasonable matches can be found”. Zagheni: “Closed-population models require complex matching algorithms and fairly large population sizes”. Neither gives a universal numerical minimum.

| Closed population | Open population |
|---|---|
| Spouses already exist as individuals | Spouses can be generated when required |
| Explicit genealogical consistency is possible | Easier to operate at small sample sizes |
| Potentially computationally expensive | Potentially computationally economical |
| Vulnerable to artificial partner scarcity | Vulnerable to missing or inconsistent histories |
| Suitable for linked populations | Suitable for ego-centred samples |

An open model may introduce new spouses without full prior histories. The proposed simulator could instead promote a previously anonymous, existing population member. That solution is an engineering proposal, not a demonstrated result of these chapters. **Access:** Relevant indexed chapter excerpts verified; not read exhaustively.

## 3. Longitudinal household panel studies

### 3.1. Panel Study of Income Dynamics (PSID)

**Citation:** Schoeni, R. F., Bianchi, S. M., Hotz, V. J., Seltzer, J. A., & Wiemers, E. E. (2015). Intergenerational transfers and rosters of the extended family: A new substudy of the Panel Study of Income Dynamics. *Longitudinal and Life Course Studies*, 6(3), 319–330. https://doi.org/10.14301/llcs.v6i3.332. [Full text record](https://pmc.ncbi.nlm.nih.gov/articles/PMC4552399/).

**Verified excerpts:** “18,230 individuals living in 4,802 households”; “9,107 households containing nearly 25,000 individuals”; “the wave-to-wave response rate has been 91%–98%”.

| Characteristic | PSID |
|---|---:|
| Founding year | 1968 |
| Founding households | 4,802 |
| Founding individuals | 18,230 |
| Households in 2013 | 9,107 |
| Individuals in 2013 | Approximately 25,000 |
| Wave-to-wave response rates | 91–98% |

**Measured:** Household composition, income, wealth, intergenerational transfers, relationships, employment, migration and socioeconomic mobility. **Following rules:** Sample status is genealogical; sampled descendants establishing separate households are followed. Marriage-in household members may be observed without independent permanent sampling status.

| Event | Typical treatment |
|---|---|
| Sampled child grows up | Continues to be followed |
| Child establishes own household | Split-off followed |
| Sampled member migrates | Followed within survey scope |
| Sampled member marries | Spouse enters household observation |
| Non-sampled spouse leaves | Usually no independent follow-up |
| Sampled member has children | Children obtain genealogical sample status |

Additional extended-family rosters address gaps in information about family relationships and transfers. See also [Fitzgerald et al.](https://www.nber.org/papers/t0220) and [Daw et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC6711384/). **Access:** Baseline, 2013 counts, response-rate range and metadata verified from indexed article excerpts; direct PMC retrieval blocked during one recheck.

### 3.2. Daw, Verdery and Margolis — The missing-half problem

**Citation:** Daw, J., Verdery, A. M., & Margolis, R. (2016). Kin count(s): Educational and racial differences in extended kinship in the United States. *Population and Development Review*, 42(3), 491–517. https://doi.org/10.1111/j.1728-4457.2016.00150.x. [Full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC6711384/).

**Sample:** PSID genealogical panel, 73,251 individuals interviewed during 1968–2011; analytic subset of 7,186 people and 41,545 living kin ties. Verified Methods excerpt: “an analytic sample of 7,186 people reporting on 41,545 living ties of interest.” **Measured:** Extended kin counts by demographic and socioeconomic characteristics. **Verified excerpt:** “underestimates of certain kin ties (cousins, aunts/uncles, and grandparents) by approximately half”. This concerns the omitted side of the family, not all types of kin. The authors conditionally doubled observed counts of affected relationships under a missing-at-random assumption.

```text
Tracked grandparents       Untracked grandparents
        |                           |
   Tracked parent ------------ Incoming spouse
                    |
              Tracked children
```

| Relationship or mechanism | Potential distortion in simulator |
|---|---|
| Grandparents | Missing grandparents |
| Aunts and uncles | Underestimated availability |
| Cousins | Underestimated extended kin networks |
| Marriage restrictions | Unrecognised consanguinity |
| Inheritance | Missing potential heirs |
| Family alliances | Missing connections between households |
| Social mobility | Missing influence of incoming parent's family |

The last four are implications, not separately measured outcomes of the paper. **Outside individuals:** Incoming spouses observable; their extended families not comprehensively represented. **Access:** Missing-half methods section verified.

### 3.3. Fitzgerald, Gottschalk and Moffitt — Cumulative panel attrition

**Citation:** Fitzgerald, J., Gottschalk, P., & Moffitt, R. (1998). An analysis of sample attrition in panel data: The Michigan Panel Study of Income Dynamics. *Journal of Human Resources*, 33(2), 251–299. [NBER working-paper version](https://doi.org/10.3386/t0220).

**Verified excerpt:** “approximately 50 percent sample loss from cumulative attrition” from 1968 to 1989. **Measured:** Effects of nonrandom attrition on distributions and regression estimates. Attrition was concentrated among lower socioeconomic status and those with unstable earnings, marriage and migration histories, though the panel remained roughly representative in the analyses studied. **Outside individuals:** PSID genealogical following, with limited independent weighting of marriage-ins (see PSID sources above). **Implication:** Distinguish demographic disappearance from administrative loss; poverty, displacement and household disruption should not cause tracking loss merely because they are inconvenient. **Access:** Working-paper abstract verified; specific methods not exhaustively rechecked.

### 3.4. Indonesia Family Life Survey (IFLS) — Migration and household fission

**Citation:** Thomas, D., Witoelar, F., Frankenberg, E., Sikoki, B., Strauss, J., Sumantri, C., & Suriastini, W. (2012). Cutting the costs of attrition: Results from the Indonesia Family Life Survey. *Journal of Development Economics*, 98(1), 108–123. https://doi.org/10.1016/j.jdeveco.2010.08.015. [Full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC4332578/).

**Baseline documentation:** RAND and collaborators, *Indonesian Family Life Survey, 1993*, [ICPSR Study 6706](https://www.icpsr.umich.edu/web/NACDA/studies/6706). Verified excerpt: “A sample of 7,224 households was interviewed”. Thomas et al. report “at least one member from 19 out of every 20 target households has been re-contacted” in each follow-up. Over one-third of 2007 reinterviewed baseline respondents had moved from their original communities.

**Measured:** Selectivity of attrition, geographic mobility, tracing strategies and costs. **Bias:** Movers are not a random subset; geographically restricted follow-up biases the panel. **Outside individuals:** Eligible movers were traced into split-off households; new household members could be interviewed. Survey coverage and eligibility were bounded, unlike an ideal world simulator. **Historical relevance:** Survey spans economic and political upheaval and displacement following the 2004 tsunami. **Implication:** Follow persons when communities disappear, fragment or are abandoned. **Access:** Published results excerpts and baseline archive verified.

### 3.5. Schonlau, Watson and Kroh — Following rules

**Citation:** Schonlau, M., Watson, N., & Kroh, M. (2011). Household survey panels: How much do following rules affect sample size? *Survey Research Methods*, 5(2), 53–61. https://doi.org/10.18148/srm/2011.v5i2.4665. [Article](https://ojs.ub.uni-konstanz.de/srm/article/view/4665/0).

**Verified excerpt:** “Even after 25 years, the rule ‘follow only wave 1 respondents’ still captures 85% of the respondents” relative to following everyone traceable through household living arrangements in the German SOEP. **Measured:** Impact of following rules on panel size; original sample denominators not independently established here. **Outside individuals:** Alternative rules include only baseline members, descendants, former spouses or household-connected people. **Implication:** Rules have persistent consequences; ordinary survey attrition limits expansion in ways a simulated population may not experience. Unrestricted multigenerational expansion is potentially much more important over millennia. **Access:** Publisher abstract verified.

## 4. Historical population reconstruction

### 4.1. Cambridge Group English parish reconstitutions

**Citations:**

- Wrigley, E. A., Davies, R. S., Oeppen, J. E., & Schofield, R. S. (1997). *English Population History from Family Reconstitution, 1580–1837*. Cambridge University Press.
- Alter, G., Newton, G., & Oeppen, J. (2020). Re-introducing the Cambridge Group Family Reconstitutions. *Historical Life Course Studies*, 9, 24–48. https://doi.org/10.51964/hlcs9311. [Full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC10923557/).

**Verified excerpt:** “26 parishes carefully selected to represent 250 years of English demographic history.” Total reconstructed households not verified. **Measured:** Fertility, mortality, marriage and reproductive histories through parish register linkage. **Coverage problems:** Migration and registration gaps truncate biographies; rules for selecting fully observed histories change denominators and estimates. **Outside individuals:** External histories often incomplete unless linked to records. **Implication:** Preserve observed migration and follow identities across political and geographic boundaries. **Access:** 1997 book not read in full; 2020 article abstract and indexed methods checked.

### 4.2. Adermon, Lindahl and Waldenström — Inheritance and wealth mobility

**Citation:** Adermon, A., Lindahl, M., & Waldenström, D. (2018). Intergenerational wealth mobility and the role of inheritance: Evidence from multiple generations. *Economic Journal*, 128(612), F482–F513. https://doi.org/10.1111/ecoj.12535. [Working-paper text](https://www.econstor.eu/bitstream/10419/201446/1/1023532875.pdf#page=11); [published article copy](https://milescorak.com/wp-content/uploads/2018/10/adermon-lindahl-waldenstrom-2018-ej-intergenerational-wealth-mobility.pdf).

**Verified working-paper excerpt:** “Our dataset is based on 1,542 individuals in the ‘index generation’”. The preceding response reported 1,491 with at least one represented parent; that secondary denominator has not been independently rechecked here. **Measured:** Wealth correlations across up to four generations, bequests, earnings and education. **Coverage limitations:** Local Swedish cohort, uneven older-generation data, incomplete observation of some inheritance events. **Outside individuals:** Linked relatives through archival and administrative sources; does not establish exhaustive collateral and unrelated transfer networks. **Implication:** Representative samples do not ensure complete property-holder and heir networks. **Access:** Journal abstract and indexed working-paper sample excerpt verified; full article not exhaustively read.

## 5. Agent-based modelling

### 5.1. Saqalli et al. — Household economies, marriage and inheritance

**Citation:** Saqalli, M., Bielders, C. L., Gérard, B., & Defourny, P. (2010). Simulating rural environmentally and socio-economically constrained multi-activity and multi-decision societies in a low-data context: A challenge through empirical agent-based modeling. *Journal of Artificial Societies and Social Simulation*, 13(2), 1. [Full text](https://jasss.soc.surrey.ac.uk/13/2/1.html). https://doi.org/10.18564/jasss.1547.

**Verified excerpt (§2.19):** “At the model initialization, fifty villager agents are created in the virtual environment.” **Measured/modelled:** Rural Niger household economies, marriage, kinship, land ownership, inheritance and activity allocation. **Small-sample limitation:** The example shows a stylised local model can run with 50 initial agents, not that 50 reliably estimate population-level kinship. **Outside individuals:** No independent aggregate marriage reservoir verified. **Access:** Article implementation section verified.

### 5.2. Hybrid aggregate–individual modelling

- Ye, P. J., Wang, X., Chen, C., Lin, Y. T., & Wang, F. Y. (2016). Hybrid agent modeling in population simulation: Current approaches and future directions. *Journal of Artificial Societies and Social Simulation*, 19(1), 12. [Full text](https://www.jasss.org/19/1/12.html).
- Namazi-Rad, M.-R., Mokhtarian, P., & Perez, P. (2014). Generating a dynamic synthetic population – Using an age-structured two-sex model for household dynamics. *PLOS ONE*, 9(4), e94761. https://doi.org/10.1371/journal.pone.0094761. [Correction](https://doi.org/10.1371/journal.pone.0104138).

These studies support population synthesis from aggregate inputs and dynamic individual/household simulation. They do not establish a numerical minimum for the proposed sparse sample or prove that a small individually represented layer can coexist consistently with an evolving anonymous population over thousands of years. **Access:** Article metadata, hybrid modelling procedure and abstract checked. **Research gap:** No verified exact precedent for the full proposed architecture; treat it as a synthesis requiring validation.

## 6. Two-stage cluster sampling: are 30 families per polity enough?

### 6.1. Published recommendations

**Citations:** Aliaga, A., & Ren, R. (2006). *Optimal sample sizes for two-stage cluster sampling in Demographic and Health Surveys*. DHS Working Papers No. 30. [Report](https://www.dhsprogram.com/pubs/pdf/WP30/WP30.pdf). ICF International (2012). *Demographic and Health Survey Sampling and Household Listing Manual*. MEASURE DHS. [Manual, PDF p. 26](https://www.dhsprogram.com/pubs/pdf/DHSM4/DHS6_Sampling_Manual_Sept2012_DHSM4.pdf#page=26).

**Verified manual excerpt:** “a sample take of 20-30 households per cluster is within the acceptable range in most surveys.” The manual's context is typical clusters of approximately 250 households, specified DHS indicators, and fieldwork cost tradeoffs. Aliaga and Ren's research evaluates household-survey cluster takes, not independent ancient kinship networks. Hancioglu, A., & Arnold, F. (2013). Measuring coverage in MNCH: Tracking progress in health for women and children using DHS and MICS household surveys. *PLOS Medicine*, 10(5), e1001391. https://doi.org/10.1371/journal.pmed.1001391. Verified excerpt: “MICS recommends 15–30 households per cluster”.

Thirty therefore has a practical survey precedent, not a universal optimality guarantee. Simulations may have low geographic travel costs, making more clusters and fewer households per cluster preferable. **Access:** Indexed manual excerpts and conference paper summary verified; full DHS report not exhaustively read.

### 6.2. Design effects

**Citation:** United Nations, Department of Economic and Social Affairs, Statistics Division. (2005). *Household Sample Surveys in Developing and Transition Countries*. Studies in Methods, Series F, No. 96. [Handbook, PDF p. 55](https://unstats.un.org/unsd/demographic-social/Standards-and-Methods/files/Handbooks/surveys/seriesf_96-E.pdf#page=55).

The approximate clustering design effect for equal-sized clusters and a common within-cluster ICC is:

$$DEFF=1+(m-1)\rho$$

| Symbol | Meaning |
|---|---|
| $m$ | Sampled households per cluster |
| $\rho$ | Intracluster correlation coefficient (ICC) |
| $DEFF$ | Variance inflation relative to simple random sampling |

Illustration: for 20 households and ICC 0.05, DEFF = 1.95. The formula is verified from the UN handbook; the illustration is calculated here, not presented as a verified verbatim quotation. For 30 families:

| ICC | Design effect | Effective independent households per 30 sampled |
|---:|---:|---:|
| 0.00 | 1.00 | 30.0 |
| 0.01 | 1.29 | 23.3 |
| 0.02 | 1.58 | 19.0 |
| 0.05 | 2.45 | 12.2 |
| 0.10 | 3.90 | 7.7 |
| 0.20 | 6.80 | 4.4 |
| 0.30 | 9.70 | 3.1 |

Calculated sensitivity values, not measured ICCs in ancient populations. Polity-level laws, institutions, inheritance customs, epidemics, wars and economic or environmental shocks may create substantial dependence. Unequal cluster sizes, weights and additional household/lineage correlation require more general variance estimation.

### 6.3. Precision at different sample sizes

Assume 30 households per polity, ICC 0.05, equal weights, and a population proportion near 50%.

| Sampled polities | Actual households | Effective sample size | Approximate 95% margin of error |
|---:|---:|---:|---:|
| 10 | 300 | 122 | ±8.9 percentage points |
| 20 | 600 | 245 | ±6.3 pp |
| 30 | 900 | 367 | ±5.1 pp |
| 50 | 1,500 | 612 | ±4.0 pp |
| 100 | 3,000 | 1,224 | ±2.8 pp |
| 200 | 6,000 | 2,449 | ±2.0 pp |
| 300 | 9,000 | 3,673 | ±1.6 pp |

Calculated normal approximations, excluding unequal weights, finite-population corrections, low PSU degrees of freedom, relatedness and longitudinal dependence. For few clusters use design-based degrees of freedom rather than treating these intervals as exact.

**Within a polity:** A simple random sample of 30 households from a large polity has a worst-case approximate 95% margin of error:

$$1.96\sqrt{\frac{0.5(1-0.5)}{30}}\approx17.9\%.$$

Thirty is useful for observation, weak for precise local inference.

**More clusters versus more households:** Fixed budget of 3,000 households, ICC 0.05.

| Sampling configuration | Households | Design effect | Effective sample |
|---|---:|---:|---:|
| 30 polities × 100 | 3,000 | 5.95 | 504 |
| 50 polities × 60 | 3,000 | 3.95 | 759 |
| 100 polities × 30 | 3,000 | 2.45 | 1,224 |
| 150 polities × 20 | 3,000 | 1.95 | 1,538 |
| 300 polities × 10 | 3,000 | 1.45 | 2,069 |

For world-level inference, spread the sample; for observing specific local networks, deeper local sampling can be useful. Balance both objectives. These calculations describe sampling precision, not model fidelity.

## 7. How many families are needed for each measurement?

No universal sample size applies to all outcomes. The following are planning calculations and provisional engineering targets, not minimums established by the cited studies.

### 7.1. Common demographic proportions

$$n_{\mathrm{eff}}=\frac{z^2p(1-p)}{e^2}$$

Here $e$ is absolute margin of error; use $z=1.96$, $p=0.5$ for illustrative worst-case 95% precision. The table uses the ceiling of the rounded-up effective requirement times 2.45, a slightly conservative calculation.

| Desired 95% precision | Effective independent observations (ceiling) | Actual observations at DEFF 2.45 (conservative ceiling) |
|---|---:|---:|
| ±10 percentage points | 97 | 238 |
| ±5 percentage points | 385 | 944 |
| ±3 percentage points | 1,068 | 2,617 |
| ±2 percentage points | 2,401 | 5,883 |
| ±1 percentage point | 9,604 | 23,530 |

Applicable to multigenerational household shares, marriage prevalence and common property categories.

### 7.2. Rare events

For independent opportunities with event probability $p$:

$$P(X\geq1)=1-(1-p)^n$$

$$n_{95}=\left\lceil\frac{\ln(0.05)}{\ln(1-p)}\right\rceil.$$

| Event frequency | Observations for 95% chance of ≥1 event | Observations for 20 expected events |
|---:|---:|---:|
| 10% | 29 | 200 |
| 5% | 59 | 400 |
| 1% | 299 | 2,000 |
| 0.1% | 2,995 | 20,000 |
| 0.01% | 29,956 | 200,000 |

One observed event does not establish reliable frequency; even 20 events give limited precision. Correlation invalidates the simple independence calculation. Small panels may miss extreme mobility, unusual inheritances and exceptional lineage growth.

### 7.3. Recommended analytical targets

| Measurement | Unit | Suggested effective sample target |
|---|---|---:|
| Mean household size | Households | 300–500 |
| Household composition distribution | Households | 500–1,000 |
| Mean number of living close kin | Individuals | 500–1,000 |
| Marriage age distribution | Marriage events | 500–1,000 |
| Assortative marriage patterns | Couples | 1,000–3,000 |
| Inheritance distribution | Completed estates | 1,000–3,000 |
| Parent–child mobility | Linked parent–child pairs | 1,000–3,000 |
| Multigenerational mobility | Linked multigenerational pedigrees | 1,000+ |
| Lineage extinction probability | Founding lineages | 1,000+ |
| Exceptional lineage growth | Founding lineages | 5,000+ |
| Rare social transitions | Eligible people or events | 10,000+ |

Unvalidated pilot targets, conditional on outcome variance, tolerance, subgroup counts, event frequency and dependence. Ten thousand individual-years from 100 related people are not 10,000 independent people. For a mean use $n_{eff}\approx (z\sigma/e)^2$; for correlations, quantiles and rare events use outcome-specific power or simulation rather than these generic targets.

## 8. Sampling polities

A two-stage design is appropriate if the sampling frame, inclusion probabilities and analysis weights are correct. DHS manual cited in §6.1 describes stratified two-stage sampling and PPS.

**Stage 1:** Select polities, potentially with probability proportional to household count (PPS).

$$H_i=\text{number of households in polity }i$$
$$\pi_i=\text{first-stage inclusion probability of polity }i$$

**Stage 2:** Draw $m_i=\min(30,H_i)$ households uniformly without replacement from a valid household frame.

$$\pi_{ij}=\pi_i\frac{m_i}{H_i}$$
$$w_{ij}=\frac{1}{\pi_{ij}}$$

With suitable PPS and fixed household take, weights can be approximately equal (handle certainty PSUs, small clusters and actual selection probabilities explicitly).

| Polity | Population | Approximate households | Sampled households |
|---|---:|---:|---:|
| A | 1,000 | 200 | 30 |
| B | 100,000 | 20,000 | 30 |

If polity selection probabilities are equal, a household in A is 100 times as likely to be sampled as in B. This can be useful for polity-level representation, but requires weights for population-wide estimates.

| Stratification dimension | Purpose |
|---|---|
| Geographic region | Spatial coverage |
| Population size | Small communities through major states |
| Subsistence economy | Agricultural, pastoral, commercial, etc. |
| Urbanisation | Rural and urban differences |
| Political organisation | Tribal, municipal, monarchical, imperial |
| Kinship institutions | Different descent and marriage systems |
| Inheritance institutions | Different property transmission systems |

Recommended: stratification plus PPS, minimum representation of distinctive small polities, internal geographic sampling in large empires. If only age–sex counts exist, household selection requires a synthetic household frame or a valid probability-generating equivalent; merely selecting people does not implement household sampling.

## 9. How individuals enter and leave the sample

Separate permanent sampling membership from temporary observation.

| Category | Representation | Statistical function |
|---|---|---|
| A. Founding sample members | Full individual | Probability-sampled baseline |
| B. Descendants | Full or compact individual | Genealogical continuity |
| C. Connected individuals | Variable-detail individual | Marriage, inheritance and kinship completeness |
| D. Supplementary sample members | Full individual | Contemporary representativeness |

### 9.1. Entry rules

| Event | Proposed response |
|---|---|
| Initial household selected | Instantiate all members |
| Sampled person has a child | Record child and parentage |
| Sampled person marries an anonymous person | Promote spouse from aggregate population |
| Spouse has existing children | Materialise relevant child records |
| Spouse has living parents | Record or instantiate parents where feasible |
| Outside individual becomes heir | Create persistent identity and relevant property record |
| New household forms | Retain identities |
| Supplementary probability sample drawn | Promote independently selected households |

**Entry into observation is not entry into existence.** The spouse already belongs to the aggregate population; promotion preserves accounting. Reconstructed historical kin are model-generated, not exact prior biographies unless previously recorded.

### 9.2. Exit rules

| Event | Recommended treatment |
|---|---|
| Death | Archive permanently |
| Migration | Continue following |
| Divorce | Preserve historical relationships |
| Household dissolution | Preserve person-level membership |
| Polity collapse | Follow survivors |
| Polity division | Follow into successor polities |
| Lineage extinction | Record permanently |
| Individual exceeds active detail budget | Reduce detail without erasing past |
| Descendant no longer selected for detailed tracking | Record observation censoring |

Sampling decisions should not alter fertility, mortality, marital opportunities or inheritance chances. Test this as a model invariant rather than assume it.

## 10. Marriage with anonymous individuals

Proposed architecture: **persistent identity promotion**.

```text
Aggregate population
    |
    +-- Eligible anonymous spouse pool
    +-- Existing individually represented candidates
    |
    v
Marriage-selection mechanism
    |
    v
Successful match
    +-- Existing named individual -> link identities
    +-- Anonymous individual -> instantiate persistent identity
```

| Attribute | Relevance |
|---|---|
| Age | Compatibility |
| Sex | Eligibility under applicable institutions |
| Marital status | Availability |
| Location | Geographic accessibility |
| Social status | Assortative marriage |
| Wealth | Marriage negotiations |
| Culture | Endogamy/exogamy |
| Religion | Marriage restrictions |
| Kinship | Consanguinity rules |
| Occupation | Social/economic matching |
| Legal status | Institutional eligibility |

Age–sex counts alone cannot identify how many people are eligible or available, nor determine exact previously anonymous pedigrees. Additional conditional joint distributions, a lightweight household/kinship representation or an explicitly approximate generative mechanism are needed. Avoid contradictory repeated reconstruction of the same previously anonymous person.

**Population accounting:**

$$N_{\mathrm{total}}=N_{\mathrm{anonymous}}+N_{\mathrm{individual}}$$
$$N'_{\mathrm{anonymous}}=N_{\mathrm{anonymous}}-1$$
$$N'_{\mathrm{individual}}=N_{\mathrm{individual}}+1$$

Total population is unchanged. Apply the same principle to wealth, land, household assets and class membership. These equations assume mutually exclusive compartments; if named people are also included in aggregate totals, use a different accounting convention and do not add them twice.

## 11. Lineage growth over thousands of years

If every branch splits into two descendant branches per generation, ignoring pedigree overlap:

| Generations | Nominal branches per founder ($2^g$) |
|---:|---:|
| 5 | 32 |
| 10 | 1,024 |
| 15 | 32,768 |
| 20 | 1,048,576 |
| 30 | 1,073,741,824 |

This is an illustration of branch growth, not a forecast of unique descendants or population size. Pedigree overlap, mortality, fertility and population structure change actual counts. Long-lived successful bilateral lineages may connect to a large share of a population. Zhao's CAMSIM results (§2.3) show why the computational issue deserves testing.

| Level | Detail | Function |
|---|---|---|
| Full agent | Complete biography, household, property, social behaviour | Active followed individuals |
| Compact individual | Identity, vital events, parents, spouses, location, basic socioeconomic data | Extended genealogy |
| Anonymous demographic representation | Group counts and distributions | Remaining population |

Example compact record:

```text
PersonID
BirthDate
DeathDate
MotherID
FatherID
BirthPolityID
CurrentGroupID
HouseholdID
MarriageReferences
SocialClass
OccupationCategory
PropertySummary
SamplingMembership
ObservationStatus
```

Global unique identifiers must be shared across pedigrees, preventing duplicates on intermarriage. Compact records may still become expensive if every descendant must be retained. Branches returned to aggregate representation no longer have fully observed biographies. Preserve that distinction and record censoring rather than presenting reconstructed histories as exact.

## 12. Maintaining representativeness over centuries

A founding-family panel answers questions about founders and descendants, not necessarily contemporary population distributions after migration, colonisation, political unification or new settlements.

| Sample | Purpose |
|---|---|
| Historical founding panel | Original family histories and lineage survival |
| Contemporary probability panel | Current population characteristics |
| Event-specific supplementary sample | Rare or analytically important processes |

Do not silently replace extinct founding families: extinction is an outcome. Add separately identified probability cohorts from current populations, including new polities. Oversample classes or transitions if needed, retaining inclusion probabilities and weights.

For example, 30 households selected in 100 BC may have thousands of living descendants by AD 1000, some elsewhere and some extinct. Replacing extinct families as if the original cohort were unchanged conceals survival differences. Do not copy original household weights onto every descendant as contemporary population weights. Descendants can have overlapping inclusion pathways; use proper inclusion probabilities, or independent contemporary samples. Founding-lineage estimates can retain founding weights but must handle overlap and clarify whether the estimand counts lineages, persons or relationships.

## 13. What happens when a community ends or splits?

Longitudinal evidence (particularly IFLS, §3.4) supports following movers rather than restricting follow-up to original clusters. Political succession is a proposed simulator extension, not directly tested by IFLS.

```text
Year 100: Polity A -- 30 founding sampled households
Year 150: Political division
    +-- Successor polity B -- 18 illustrative surviving households
    +-- Successor polity C -- 9 illustrative surviving households
    +-- Migration elsewhere -- 3 illustrative surviving households
Year 200: Continue all surviving family histories
```

| Identifier | Function |
|---|---|
| Original sampling polity | Historical sample design |
| Current polity | Current political membership |
| Current settlement | Geographic analysis |
| Founding household | Original membership |
| Current household | Present domestic arrangement |
| Sampling cohort | Entry date and selection method |

Original PSU remains relevant to longitudinal design even after political dissolution. Current residence defines contemporary domains; inference about those domains still requires appropriate sampling and variance methods. Household counts need not remain unchanged through real splits and mergers; the example is illustrative only.

## 14. Attrition over millennia

Unlike surveys, simulations need not experience refusal or loss of contact. Distinguish:

| Attrition type | Interpretation |
|---|---|
| Individual mortality | Real demographic outcome |
| Lineage extinction | Real genealogical outcome |
| Household dissolution | Real social outcome |
| Migration | Location change, not administrative attrition |
| Political disappearance | Institutional change |
| Detail-budget reduction | Administrative censoring |
| Missing ancestry | Incomplete information |
| Deliberate subsampling | Statistical design choice |

For hypothetical fixed records with independent annual administrative retention $r$:

$$n_t=n_0r^t$$

| Annual administrative retention | After 100 years | After 500 years | After 1,000 years |
|---|---:|---:|---:|
| 99.9% | 90.5% | 60.6% | 36.8% |
| 99.5% | 60.6% | 8.2% | 0.665% |
| 99% | 36.6% | 0.657% | 0.00432% |

This is expected administrative record retention only, not biological survival or replenishment. Even small yearly loss compounds dramatically, motivating durable archival storage.

## 15. Recommended sample sizes by simulation scale

Avoid a single population percentage as the sole rule. Consider a universal 0.1% person sample:

| Polity population | Expected sampled people |
|---:|---:|
| 100 | 0.1 |
| 1,000 | 1 |
| 10,000 | 10 |
| 100,000 | 100 |
| 1,000,000 | 1,000 |
| 10,000,000 | 10,000 |

The fractional value is an expectation, not a literal person. Small polities may be poorly represented; large ones may absorb resources. Begin with cluster allocation and regional stratification.

| World population | Suggested founding households | Initial named people at 5 per household |
|---:|---:|---:|
| 100,000 | 300–900 | 1,500–4,500 |
| 1 million | 1,500–3,000 | 7,500–15,000 |
| 10 million | 3,000–6,000 | 15,000–30,000 |
| 100 million | 6,000–15,000 | 30,000–75,000 |
| 1 billion | 15,000–30,000 | 75,000–150,000 |

Exploratory engineering budgets, not established thresholds or statistically required scaling with population. Number of meaningful regions, institutions and regimes may matter more than total population. Use finite-population corrections for substantial sampling fractions and respect the available number of households and clusters.

## 16. Validation experiment to determine the actual minimum

Construct fully individualised reference worlds, then compare hybrid models at different sample densities. Hammel's replicated long-duration runs provide a methodological precedent, not a validation of the proposed hybrid design.

| Parameter | Test values |
|---|---|
| Reference population | 5,000; 20,000; 100,000 |
| Families per sampled polity | 10; 20; 30; 60; 120 |
| Polity sample coverage | 10%; 25%; 50%; 100% |
| Simulation duration | 100; 500; 1,000; 3,000 years |
| Independent replications | 30–100 per configuration |
| Marriage model | Closed, open, aggregate-backed |
| Descendant following | Unrestricted, compact, probability-subsampled |
| Migration | Low, moderate, high |
| Political instability | Stable, fragmentation, periodic collapse |

These are candidate experimental factors, not a requirement to run a computationally excessive complete factorial. Start with staged screening and use replication counts based on Monte Carlo uncertainty. Compare (1) a sample extracted from the full reference simulation to its census, isolating sampling error, and (2) a hybrid simulation to the reference, measuring structural error separately.

| Measurement | Provisional acceptance criterion |
|---|---|
| Mean household size | Relative error below 5% |
| Household composition | Major category errors below 5 percentage points |
| Mean close-kin counts | Relative error below 5% |
| Mean marriage age | Error below 0.5 years |
| Marriage prevalence | Error below 3 percentage points |
| Fertility rates | Relative error below 5% |
| Inheritance shares | Relative error below 5% for common categories |
| Intergenerational mobility correlation | Absolute error below 0.05 |
| Lineage extinction probability | Error below 5 percentage points |
| Migration rates | Relative error below 5% |
| Aggregate population conservation | Exact reconciliation of births, deaths, net migration and promotion |
| Duplicate individual identities | Zero |
| Inheritance asset conservation | Exact reconciliation including modelled costs/transfers |

Thresholds are proposed, not literature-derived; use absolute tolerances for near-zero quantities. Evaluate distributional agreement, confidence interval coverage, tails, demographic feedbacks and error drift over time. Track computational costs and active/archived identity counts as well.

## 17. Final recommended architecture

| Design decision | Proposed approach |
|---|---|
| Sampling unit | Household |
| Primary sampling unit | Polity or stable geographic subdivision |
| First-stage selection | Stratified PPS |
| Second-stage selection | Approximately 30 randomly selected households |
| World-scale pilot | 3,000 founding households |
| Initial named population | Approximately 15,000 people |
| Marriage market | Entire eligible population |
| Anonymous spouses | Persistent identity promotion |
| Extended kin | Compact records with conditional reconstruction |
| Genealogical descent | Bilateral |
| Household splits | Follow people into new households |
| Political collapse | No automatic termination of tracking |
| Dead individuals | Permanent archives |
| Extinct lineages | Preserved as observed outcomes |
| Contemporary sampling | Separate supplementary probability cohorts |
| Statistical analysis | Design weights, cluster-aware uncertainty |
| Final sample size | Convergence against fully individualised reference worlds |

### Overall assessment of evidence

| Proposition | Evidential assessment |
|---|---|
| 30 households is a reasonable cluster sample size | Strong for typical DHS context; indirect for simulator |
| 30 households accurately represent an entire large polity | Not established; weak precision for many outcomes |
| Closed marriage markets require sufficiently rich eligible pools | Strong methodological support |
| Outside spouses must be represented meaningfully | Strong methodological support |
| Missing collateral kin biases genealogical analysis | Strong |
| Surviving lineages need not represent all founders | Strong |
| Migration should not terminate longitudinal tracking | Strong in relevant panel studies |
| Several thousand founders are a reasonable pilot | Provisional engineering judgment, not empirical minimum |
| A fixed population percentage is universally optimal | Unsupported |
| Hybrid architecture is accurate over 3,000 years | Not established |

**Sample size and genealogical completeness are distinct.** A panel of 100,000 may still yield incorrect kinship estimates if marriages, external relatives or extinct lineages are mishandled. A smaller panel can provide useful histories if its wider interaction population is realistically represented. Retain the 30-family rule as an initial allocation, not a permanent cap on individually represented people.

## 18. Verification and limitations of this export

This is a source-checked revision, not a verbatim transcript. All 17 substantive sections, core equations, diagrams and tables from the previous response have been retained or reconstructed. Stable references were checked against publisher, repository or official archive records and indexed methods excerpts. No claim is made to have exhaustively read every full text. Some direct PMC retrievals were blocked. Specifically, the secondary Adermon parent denominator and original parish household denominator remain unverified in this pass; these are flagged or omitted as evidence. The 2013 PSID totals and response-rate range, Daw analytic sample size, MICS range and Saqalli DOI were independently rechecked in indexed sources. The quotations for accessible source passages have been shortened; numeric study details for which an exact excerpt could not be reverified are paraphrased or flagged. Calculated values and engineering targets are explicitly distinguished from published findings. Corrections include the Hammel census starting year, Zinn's actual thin-pool evidence rather than an asserted population-size experiment, Zhao's generated spouses and published approximate 16-million-person model, the precision-table rounding, and clarification of genealogical selection, scope and aggregate conservation.

No universal minimum for inheritance, mobility, lineage growth or multi-millennial hybrid fidelity has been established. The regional allocations, representation tiers, numerical validation tolerances and sampling rules are recommendations, not user-approved project decisions. No project files, repository contents or Notion documents have been changed.
