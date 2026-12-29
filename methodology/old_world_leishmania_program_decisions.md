# Old World Leishmania · development decisions

Batch 2A · 29 December 2026 · [Decision table](../data/ntd_old_world_leishmania_program_decisions.csv) · [Evidence records](../data/ntd_mechanism_evidence.csv) · [Review standard](molecular_mechanism_review.md)

The schedule groups species by name. L. infantum includes Brazilian visceral leishmaniasis (VL) and Mediterranean evidence. The 17 species–therapy records cover seven L. infantum, two L. major and eight L. tropica entries. They include shared drugs, products, study arms and regimens. Count decisions at the level where they occurred.

**Principal finding.** Two baseline entries had documented early stops in Brazil, one for safety and one for efficacy. Neither source establishes global withdrawal. A subsequent recruitment decision applied to the remaining arms of the Brazilian amphotericin trial. One separate sponsor exit was followed by renewed clinical development.

## L. infantum · Brazilian visceral disease

### Conventional amphotericin B · safety stop

[Romero and colleagues](https://pmc.ncbi.nlm.nih.gov/articles/PMC5507560/) randomized patients in a multicenter, open-label comparison of amphotericin B deoxycholate, liposomal amphotericin B, meglumine antimoniate and a liposomal amphotericin–meglumine combination.

- **September 2012.** Excess toxicity led to an unscheduled safety review. On the monitoring board’s recommendation, the trial stopped assigning patients to deoxycholate. Code an arm-level safety stop. Do not assign an efficacy failure or infer loss of parasite susceptibility.
- **April 2014.** A planned interim assessment found that maintaining 80% power with observed cure rates would require an impractical increase in sample size. Recruitment stopped across the remaining arms after 378 total randomizations. Follow-up continued. Count this once as a trial design and feasibility decision.
- **2017 publication.** Among 332 participants in the three remaining groups, intention-to-treat six-month cure was 77.5% with meglumine, 87.2% with liposomal amphotericin and 83.9% with the combination. Neither experimental comparison established superiority. These estimates exclude the discontinued arm.

**Mechanistic knowledge at the stop.** [Murine formulation comparisons](https://pubmed.ncbi.nlm.nih.gov/8944278/) and [direct membrane studies](https://pubmed.ncbi.nlm.nih.gov/11802270/) already supported formulation-dependent activity and sterol-sensitive disruption of membrane potential. Those data explain parasite effects more readily than human adverse events. [Human recurrence observations](https://pubmed.ncbi.nlm.nih.gov/19093811/) provided a competing explanation to acquired resistance. Later comparative genomics should stay outside the decision-time evidence.

### Oral miltefosine · early efficacy stop

[The clinical report](https://pmc.ncbi.nlm.nih.gov/articles/PMC6779219/) dates enrollment and treatment to 2005. Investigators explicitly describe stopping early on ethical grounds because of low efficacy. They enrolled 44 people. The two reported efficacy denominators total 42. The exact date of the stopping decision remains unresolved.

| Cohort | Six-month cure | Interpretation |
|---|---:|---|
| 28 days | 6/14 (42.9%) | First site, predominantly pediatric |
| 42 days | 19/28 (67.9%) | Second site, extended treatment |

Site, age mix and treatment duration changed together. The apparent improvement cannot identify a causal duration effect. Pediatric exposure is a plausible contributor. Baseline parasite susceptibility also differed by subsequent outcome, supporting pre-existing variation even before broad local use. The evidence cannot assign every individual failure to a parasite mechanism.

**Decision-time knowledge.** [Comparative susceptibility](https://pubmed.ncbi.nlm.nih.gov/11801222/) and [miltefosine uptake work](https://pubmed.ncbi.nlm.nih.gov/14514670/) were available in 2002–03. The investigators could not have based their 2005 treatment design on the later L. infantum genomic marker. The clinical report appeared in 2019.

**Subsequent mechanistic interpretation.** [Direct metabolomics](https://pubmed.ncbi.nlm.nih.gov/24596665/) and [transport studies](https://pubmed.ncbi.nlm.nih.gov/27123924/) support uptake-dependent lipid injury. The [2018 clinical association](https://pubmed.ncbi.nlm.nih.gov/30268832/) and [2022 functional study](https://pubmed.ncbi.nlm.nih.gov/36462405/) implicate the miltefosine sensitivity locus. A [73-strain study](https://pubmed.ncbi.nlm.nih.gov/34198947/) found no association with in vitro susceptibility. Clinical outcome, laboratory susceptibility and functional contribution are distinct endpoints. Retain the disagreement and avoid coding a universal susceptibility test.

## Investigational programs spanning species

| Candidate | Decision and mechanistic context | Classification |
|---|---|---|
| [DNDI-6899](https://dndi.org/research-development/portfolio/dndi-6899/) | [CRK12 evidence](https://pubmed.ncbi.nlm.nih.gov/30046105/) and [candidate selection](https://pubmed.ncbi.nlm.nih.gov/30570265/) preceded GSK ending work in 2021. Favorable UK regulatory feedback in 2023 enabled DNDi to resume. The [2025 program report](https://dndi.org/news/2026/2025-rd-programmes-in-review-leishmaniasis/) documents a food-effect and repeat-dose study. | Sponsor exit followed by restart. Original reason unresolved. |
| [LXE408](https://dndi.org/research-development/portfolio/lxe408-novartis-for-cutaneous-leishmaniasis/) | [2020 candidate data](https://pmc.ncbi.nlm.nih.gov/articles/PMC7549094/) include mouse L. major lesions and related-species proteasome evidence. VL studies in India and Ethiopia and cutaneous approvals in Brazil and Panama do not establish human efficacy in either Batch 2A species. | One molecule, two indications. No verified closure. |
| [DNDI-6174](https://dndi.org/research-development/portfolio/dndi-6174/) | [Direct activity](https://pmc.ncbi.nlm.nih.gov/articles/PMC7615677/) in L. infantum isolates and animal models supports preclinical progression. Cytochrome b attribution draws on the wider series. The [sponsor projection](https://dndi.org/news/2026/2025-rd-programmes-in-review-leishmaniasis/) puts initial clinical work in early 2027. | Preclinical at the review cutoff. L. major and L. tropica isolate findings queued separately. |

## Cutaneous disease · interpreting apparent failures

**L. major.** [Early experiments](https://pubmed.ncbi.nlm.nih.gov/6517557/) used active excipients. [Poor results in an Iranian ointment study](https://pubmed.ncbi.nlm.nih.gov/15701249/) and [positive Tunisian evidence](https://pubmed.ncbi.nlm.nih.gov/23388004/) should remain formulation-specific. The latter reported index-lesion cure of 82% with paromomycin, 81% with added gentamicin and 58% with vehicle. The trial supports both active creams versus vehicle. A distinct benefit from gentamicin was unproven. No sponsor termination was verified.

**L. tropica antimonials.** [Iranian patient isolates](https://pubmed.ncbi.nlm.nih.gov/16605301/) link treatment failure with parasite susceptibility. [Cross-resistance](https://pubmed.ncbi.nlm.nih.gov/17610079/) extended to sodium stibogluconate. One isolate also showed reduced amphotericin susceptibility, while [another series](https://pubmed.ncbi.nlm.nih.gov/32212583/) retained amphotericin sensitivity. [Systemic treatment comparisons](https://pubmed.ncbi.nlm.nih.gov/35229163/) and [pediatric findings](https://pubmed.ncbi.nlm.nih.gov/34716724/) suggest that route, tolerability and lesion location also matter. No class withdrawal was verified.

**L. tropica miltefosine and heat.** [Pakistani](https://pubmed.ncbi.nlm.nih.gov/33507944/) and [Iranian](https://pubmed.ncbi.nlm.nih.gov/33739976/) cohorts support activity in selected patients. In the separate [2026 Kandahar pilot](https://pubmed.ncbi.nlm.nih.gov/42736573/), six-month Kaplan–Meier cure estimates were 25.3% for partially supervised miltefosine, 65.0% for intralesional and 77.3% for intramuscular stibogluconate. This finding concerns the Afghan pilot. The completed [Pakistan trial](https://clinicaltrials.gov/study/NCT04268524) included combination therapy and a different local comparator. No verified arm-level outcomes were available to this review. A [Latin American subgroup result](https://dndi.org/news/2026/2025-rd-programmes-in-review-leishmaniasis/) cannot demonstrate benefit in Pakistan.

**Topical formulations.** The [Iranian pilot](https://clinicaltrials.gov/study/NCT01050777) describes topical liposomal meglumine or paromomycin with systemic meglumine. Independent topical benefit is unresolved. For topical amphotericin, [intracellular activity](https://pubmed.ncbi.nlm.nih.gov/31582344/), an [adjunct protocol](https://pubmed.ncbi.nlm.nih.gov/34900170/) and a [retrospective field series](https://pubmed.ncbi.nlm.nih.gov/38169758/) represent different levels of evidence. Verify formulation identity, typing and cointerventions before revising the existing monotherapy stage.

## Adjacent portfolio decisions · exclude from the 17-entry denominator

- [DNDI-0690](https://dndi.org/research-development/portfolio/dndi-0690/) progressed after a favorable single-dose study. Temporary biological abnormalities during repeated exposure and competing candidates with more favorable safety profiles led to termination in 2025. [Nitroreductase activation](https://pubmed.ncbi.nlm.nih.gov/27812217/) had been studied before closure. No direct link to the human signal was established.
- [GSK245](https://dndi.org/research-development/portfolio/gsk245/) underwent a 2022 pause for investigation of complex pharmacokinetics. The June 2025 account records failure to meet progression criteria. [Proteasome evidence](https://pubmed.ncbi.nlm.nih.gov/30962368/) preceded the decision, while the [volunteer paper](https://pubmed.ncbi.nlm.nih.gov/42127151/) appeared later. The precise limiting criterion remains unknown.
- [DNDI-6148](https://dndi.org/research-development/portfolio/dndi-6148/) remained on hold as more advanced candidates took priority. [CPSF3 evidence](https://pubmed.ncbi.nlm.nih.gov/34711050/) and later [clinical pharmacology](https://pubmed.ncbi.nlm.nih.gov/41266275/) do not establish a restart.
- [CpG-D35](https://dndi.org/research-development/portfolio/dndi-2319/) had a multiple-dose study stopped for futility after six participants. A subsequent proposal documents continuing interest. This host-directed oligonucleotide belongs outside a small-molecule attrition numerator.

## Reproducibility and limits

One reviewer cross-checked Atlas citations against indexed publications, abstracts, selected article passages, trial summaries and sponsor histories. Registry summaries were accessible for the Iranian topical pilot and Pakistan trial, with no independently verified results tables used. Internal sponsor records and full texts were not uniformly available. Publication dates indicate when evidence was public, not necessarily when sponsors learned it. Historical priority remains provisional. The 22 decision rows comprise the 17 baseline entries, one shared recruitment decision and four contextual programs. Reconcile the contextual programs with prior batches before calculating attrition.
