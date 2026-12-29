# Chagas disease drug development decisions

**Batch 6 · 29 December 2026 · [NTD Research Atlas](https://rothjs-phd.github.io/NeglectedTropicalDiseases_ResearchReview/organisms/trypanosoma-cruzi.html#development-pipeline)**

The seven baseline therapies represent two established drugs, one recruiting study, one hold, two documented monotherapy stops and one negative clinical program without a verified sponsor stop. The unit of analysis is the sponsor’s program for a particular indication and regimen. A patient withdrawal, a completed study and a discontinued program are different events.

| Baseline program | Last verified state | Manuscript classification |
|---|---|---|
| E1224 / fosravuconazole | Monotherapy discontinued, combination assessed separately | Documented stop after limited durability |
| Fexinidazole | Chagas monotherapy stopped | Documented stop following exposure-limiting toxicity and insufficient efficacy of shorter schedules |
| Posaconazole | Completed phase II studies with poor sustained response | Negative efficacy outcome. Formal decision unverified |
| DNDI-6148 | Phase I single-dose study completed, backup on hold | Pause with reproductive safety signal and competing candidate |
| LXE408 | Recruiting phase II study in December 2026 | Active at review |
| Benznidazole and nifurtimox | Established treatments with continuing regimen research | Retained comparators |

[Download the decision table](../data/ntd_chagas_program_decisions.csv) for the seven baseline entries and five additional sponsor or combination decisions. The table separates regimen changes from program stops.

## Reading the evidence

PCR detects circulating parasite DNA. A negative sample does not establish sterilization in tissue. Sustained negativity depends on the sampling schedule, analysis population and follow-up window. Do not pool these percentages as a head-to-head comparison. The [evidence register](../data/ntd_mechanism_evidence.csv) contains study-level records and the [review table](../data/ntd_molecular_mechanisms.csv) contains separate target, mechanism and resistance grades. This is a single-reviewer evidence synthesis without independent adjudication or access to confidential decision documents.

## E1224 and its active drug ravuconazole

**Before the decision.** In [2003](https://pubmed.ncbi.nlm.nih.gov/12507835/) sterol analysis supported blockade of parasite sterol demethylation. Animal activity depended on exposure and infection stage. In [2010](https://pubmed.ncbi.nlm.nih.gov/20404124/) dogs showed suppression without cure. A longer half-life in humans remained a plausible reason to test the prodrug. Evidence of activity against a target and evidence of durable clearance had already diverged.

**Clinical transition.** [Preliminary results in November 2013](https://dndi.org/press-releases/2013/e1224/) identified weak durability and safety concerns at high exposure. In the [full randomized study](https://pubmed.ncbi.nlm.nih.gov/29352704/), 12-month sustained response occurred in 13 high-dose recipients (29%), four placebo recipients (9%) and 37 benznidazole recipients (82%). Lower and shorter courses did not sustain the early effect. [DNDi explicitly records discontinuation of monotherapy](https://dndi.org/research-development/portfolio/azoles-e1224/). The public readout and the 2018 publication bound the evidence history. Neither supplies an exact internal decision date.

**What continued.** A [drug interaction study](https://pubmed.ncbi.nlm.nih.gov/33558286/) and [BENDITA](https://pubmed.ncbi.nlm.nih.gov/33836161/) addressed combinations with benznidazole. Active arms performed well, but the sponsor found no demonstrated improvement from adding fosravuconazole. Treat these as follow-on regimens within the same program family. Do not count a second discontinuation solely from the combination outcome.

**What became clearer later.** [Laboratory cross-resistance](https://pubmed.ncbi.nlm.nih.gov/32688218/) and [trial population genotyping](https://pubmed.ncbi.nlm.nih.gov/34865002/) do not show that acquired resistance explained the clinical outcome. Neither should be assigned retrospectively as the sponsor’s rationale.

## Fexinidazole

**Before the decision.** [Early mouse activity](https://pubmed.ncbi.nlm.nih.gov/6411009/), [renewed animal testing](https://pubmed.ncbi.nlm.nih.gov/23133682/), [active metabolite studies](https://pubmed.ncbi.nlm.nih.gov/24841257/) and [exposure experiments](https://pubmed.ncbi.nlm.nih.gov/27748443/) supported development. The sulfone’s prolonged exposure helped explain animal efficacy. The exact parasite activation pathway in T. cruzi was less certain than the pharmacology of the metabolites.

**Two separate events.** The [Bolivian proof-of-concept study](https://pubmed.ncbi.nlm.nih.gov/35925555/) was interrupted. Delayed neutropenia and elevated liver enzymes each occurred in eight treated participants, potentially overlapping groups. Early molecular responses encouraged retesting at lower exposure. A [pharmacokinetic analysis](https://pubmed.ncbi.nlm.nih.gov/30670439/) evaluated marrow and liver effects. Do not code the interruption as the final program stop.

In [FEXI-12](https://pubmed.ncbi.nlm.nih.gov/38218194/), 8/43 treated participants (19%) maintained PCR negativity from treatment end through four months versus 6/46 historical controls (13%). The historical controls were not a concurrent randomized placebo group. Lower exposure improved tolerability but left insufficient sustained activity. The 2024 publication explicitly records cessation of Chagas monotherapy. [DNDi’s history](https://dndi.org/research-development/portfolio/fexinidazole-chagas/) distinguishes the 2022 analysis from the eventual decision. Record the stop as documented by 2024, with the internal date unknown. Keep sleeping sickness separate.

## Posaconazole

**Before and during translation.** Early [sterol and growth studies](https://pubmed.ncbi.nlm.nih.gov/9661019/) and [mouse studies](https://pubmed.ncbi.nlm.nih.gov/10602737/) supported clinical evaluation. Two independent structural studies directly resolved ligand binding to T. cruzi CYP51 in 2010 ([study one](https://pubmed.ncbi.nlm.nih.gov/20386598/), [study two](https://pubmed.ncbi.nlm.nih.gov/20530488/)). That evidence supports the target assignment even though clinical monotherapy failed.

| Study | Endpoint | Findings |
|---|---|---|
| [CHAGASAZOL, 2014](https://pubmed.ncbi.nlm.nih.gov/24827034/) | PCR **positivity** during follow-up, intention to treat | 92% low-dose and 81% high-dose posaconazole versus 38% benznidazole |
| [STOP-CHAGAS, 2017](https://pubmed.ncbi.nlm.nih.gov/28231946/) | Persistent PCR **negativity** by day 180 | 13.3% posaconazole, 10% placebo, 80% combination, 86.7% benznidazole |
| [CHAGASAZOL follow-up, 2025](https://pubmed.ncbi.nlm.nih.gov/40157424/) | Any positive qPCR among returning posaconazole recipients | 43/45 positive. Subsequent benznidazole treatment complicates attribution of late outcomes |

**Interpretation.** The [registry](https://clinicaltrials.gov/study/NCT01377480) documents study completion. No separate formal sponsor termination was verified. Include this program in an analysis of negative clinical translation and exclude it from a strict count of documented stops unless additional decision evidence emerges. [Variable killing](https://pubmed.ncbi.nlm.nih.gov/24736467/), [residual infection on imaging](https://pubmed.ncbi.nlm.nih.gov/26014936/), [metabolic dependence](https://pubmed.ncbi.nlm.nih.gov/33258448/) and [stage-specific sterol requirements](https://pubmed.ncbi.nlm.nih.gov/35783434/) offer alternatives to an acquired resistance explanation.

## DNDI-6148 and LXE408

[DNDi’s candidate timeline](https://dndi.org/research-development/portfolio/dndi-6148-chagas/) places the DNDI-6148 pause in 2023 after a [healthy-volunteer study](https://pubmed.ncbi.nlm.nih.gov/41266275/). The [October 2026 portfolio update](https://dndi.org/research-development/portfolio/oxaborole/) identifies reproductive toxicity signals and a backup role behind AN2-502998, formerly AN15368. Single-dose tolerability cannot resolve that safety question. [December 2026 mouse pharmacology](https://doi.org/10.1002/psp4.70385) adds evidence for exposure-related activity without documenting a restart or a direct T. cruzi target experiment.

[Novartis lists LXE408 as recruiting](https://www.novartis.com/clinicaltrials/study/nct06632600) in the 10 December 2026 update. Distinguish the [Leishmania structural study](https://pubmed.ncbi.nlm.nih.gov/32667203/) from [GNF6702 mouse results](https://pubmed.ncbi.nlm.nih.gov/42062475/). Neither establishes efficacy of LXE408 in Chagas patients.

## Additional programs outside the seven-entry denominator

| Program | Evidence and adjudication |
|---|---|
| K777 / K11777 | [Dog cardiac protection](https://pubmed.ncbi.nlm.nih.gov/16304193/) supported cruzain inhibition. [DNDi](https://dndi.org/research-development/portfolio/k777/) reports stopping its project on a mid-2013 recommendation after low-dose tolerability findings in dogs and primates. The [European KINDReD report](https://cordis.europa.eu/project/id/602773/reporting) describes subsequent primate work with a favorable assessment. Count a sponsor-specific stop. The apparently discordant toxicology reports require comparison of protocols and underlying data. |
| Fenarimol series | [Lead optimization](https://pubmed.ncbi.nlm.nih.gov/22536986/), [piperazine analogues](https://pubmed.ncbi.nlm.nih.gov/23462713/) and [mouse cures](https://pubmed.ncbi.nlm.nih.gov/24304150/) supported advancement. [DNDi](https://dndi.org/research-development/portfolio/fenarimol-series-v15-1050/) reported a stop by September 2014 because of poor durability in other sterol-inhibitor trials. Code as a decision based on related clinical programs. No human efficacy failure of the fenarimol leads was demonstrated. |
| C205 series | [DNDi](https://dndi.org/research-development/portfolio/chagas-c205-series/) describes Chagas work on hold while a separate leishmaniasis candidate advanced. The 2020 record does not establish permanent cessation. |
| Allopurinol and itraconazole | [Historical series](https://pubmed.ncbi.nlm.nih.gov/9684641/), [sensitive follow-up](https://pubmed.ncbi.nlm.nih.gov/16402568/) and [negative allopurinol trial](https://pubmed.ncbi.nlm.nih.gov/17255230/) used different response definitions. No independent stop decision was verified for either. |

## Implications for Lost in Translation

The primary analysis should count the two documented baseline monotherapy decisions. Report the additional two sponsor-level stops separately pending expansion review. A sensitivity analysis may include posaconazole as a negative development outcome. Keep pauses and non-incremental combinations separate. The [BENEFIT trial](https://pubmed.ncbi.nlm.nih.gov/26323937/) illustrates another distinction. Reduced DNA detection did not significantly change the composite cardiovascular outcome in established cardiomyopathy. It did not terminate benznidazole treatment for Chagas disease.

Searches covered PubMed, PMC, sponsor portfolios, trial records, publisher pages and European project reporting. The additional cases are a targeted historical screen, not an exhaustive census of unreported industrial programs. Keep the absence of a verified decision date as missing data.
