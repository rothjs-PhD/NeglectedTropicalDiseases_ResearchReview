# NTD therapeutic-pipeline evidence model (December 2026)

This atlas version distinguishes **program development stage**, **program status**, **organism versus indication scope**, **trial identity**, and **chemical identity**.

## Recommended research-development timeline

Target validation → Hit discovery → Hit-to-lead → Lead optimization → Candidate nomination → Preclinical/IND-enabling → Phase I → Phase IIa → Phase IIb → Phase III → Regulatory review → Approved → Access/implementation.

- The interface uses **13 milestones**, including a single **Preclinical** tile; the Preclinical label encompasses IND-enabling preparation.
- Phase II studies should be annotated **IIa** (early patient proof-of-concept) or **IIb** (dose selection/confirmatory efficacy exploration) only when the sponsor or protocol gives sufficient evidence. A published **Phase II** without that detail highlights the IIa/IIb region as *undifferentiated*, not both phases as completed.
- Research screening does not always depend on a previously validated molecular target. Early stages indicate the nature of the discovery work rather than a rigid mandatory sequence.
- **Program status** (active, preparing for Phase I, completed Phase II follow-up, terminated, on hold, approved) is a separate axis. A completed or terminated study must not be portrayed as an active candidate.
- Acoziborole is approved for **gambiense** HAT in the **DR Congo**; this is **not** general approval for rhodesiense HAT or across all jurisdictions.
- An investigational leishmaniasis trial may recruit patients diagnosed clinically with a disease syndrome and not establish efficacy for each named parasite species.

## Machine-readable datasets

- `data/ntd_therapeutic_pipeline.csv`: original organism–molecule records, coarse stage, indication, program source.
- `data/ntd_pipeline_enrichment.csv`: matching organism–molecule entries containing specific stage (including undifferentiated Phase II), separate status, registry IDs, mechanism/target, PubChem CID, evidence scope, source, checked date.
- `scripts/add_clinical_pipeline.py`: generates the detailed molecular-development panel on each organism page.

The build **requires one matching enrichment row per curated organism–molecule pair**, rejects duplicate rows or unrecognized stages, and links NCT numbers to ClinicalTrials.gov.

## Clinical trial ID examples

- **LXE408, visceral leishmaniasis:** NCT05593666 (India), NCT05957978 (Ethiopia), and CTRI/2022/03/040775 (Indian registry). These are disease-program trial identifiers, not independent species-specific efficacy trials.
- **Acoziborole, gambiense HAT:** NCT03087955 (pivotal clinical trial), NCT05256017 (seropositive participants). DRC approval was reported on **12 June 2026**.
- **AR102** and **DNDI-6174:** no human registry ID is assigned here because neither has a verified initiated first-in-human study in the reviewed sources.
- **DNDI-0690:** development terminated according to DNDi's March 2026 leishmaniasis report; shown as historical, not active.
- **DNDI-6899:** first-in-human program is verified, but a matching trial registry ID has not yet been curated. Do not manufacture one.

## Chemical structure policy

A structure is embedded by referencing the **PubChem CID**, which resolves to an official PubChem-generated 2D depiction. Confirm chemical identity, salt, stereochemistry, active ingredient and formulation before attaching a CID to a development code. A missing CID means **structure not verified**, not that the compound lacks a structure.

Verified public CID examples:
- LXE408: [118162630](https://pubchem.ncbi.nlm.nih.gov/compound/118162630)
- Acoziborole: [44178354](https://pubchem.ncbi.nlm.nih.gov/compound/44178354)
- DNDI-0690: [137634027](https://pubchem.ncbi.nlm.nih.gov/compound/137634027)
- Praziquantel: [4891](https://pubchem.ncbi.nlm.nih.gov/compound/4891)
- Benznidazole: [31593](https://pubchem.ncbi.nlm.nih.gov/compound/31593)
- Nifurtimox: [6842999](https://pubchem.ncbi.nlm.nih.gov/compound/6842999)
- Nitazoxanide: [41684](https://pubchem.ncbi.nlm.nih.gov/compound/41684)

Structures are loaded from PubChem as images, so network access is needed at viewing time. They must never be inferred from a similar-looking compound code or generated de novo without molecular structure provenance.

## Primary current sources

- DNDi program portfolio: https://dndi.org/research-development/portfolio/
- DNDi March 2026 leishmaniasis report: https://dndi.org/news/2026/2025-rd-programmes-in-review-leishmaniasis/
- DNDi October 2026 schistosomiasis AR102: https://dndi.org/research-development/portfolio/ar102/
- DNDi LXE408 VL study program: https://dndi.org/research-development/portfolio/lxe408-novartis-visceral-leishmaniasis/
- DNDi June 2026 DRC approval of acoziborole: https://dndi.org/press-releases/2026/drc-approves-use-acoziborole-breakthrough-one-day-oral-treatment-against-sleeping-sickness/
- ClinicalTrials.gov: https://clinicaltrials.gov/
- PubChem structure API documentation: https://pubchem.ncbi.nlm.nih.gov/docs/pug-rest
- WHO NTD pipeline monitoring: https://www.who.int/observatories/global-observatory-on-health-research-and-development/monitoring/who-review-of-the-drugs-pipeline-characteristics-for-neglected-tropical-diseases

## Systematic expansion plan

1. Generate per-pathogen discovery queues from DNDi, GHIT, MMV, WHO ICTRP, ClinicalTrials.gov, EU CTIS, and primary preclinical literature.
2. Resolve synonyms, code names, sponsors and indication-specific development programs.
3. For each program, validate stage, date, activity status, trial identifiers and evidence scope using primary sponsor/registry sources.
4. Confirm the exact molecular form using PubChem/ChEMBL/InChIKey, with `unknown` where the structural identity is undisclosed.
5. Require separate scientific review before publishing newly inferred target associations or transitioning a stage.

### Cross-journal discovery review

Therapeutic-development evidence can come from any journal, publication year, or author role. The separate PLOS NTD rankings retain their journal and authorship criteria. The Giardia and Cryptosporidium pilot reconciles compound records in the curated tables with original studies, researcher timelines, selected grant records, and trial evidence. Historical efficacy and failure milestones describe the study indication and model, while program status reflects separate evidence.

`data/ntd_therapeutic_milestones.csv` stores dated observations for selected pilot programs and links those histories on the organism pages. The existing stage, program-status, and target/resistance fields remain the canonical summary. For disease-wide trials, species pages report the evidence scope, and a historical clinical trial does not increment the dashboard's investigational count.

The monthly Europe PMC queue now searches older publication periods and includes Giardia and Cryptosporidium aliases. The workflow reports the query, number of matching and returned records, search date, and whether results were capped. Candidate files are review inputs. Reviewers can follow citations, investigator and compound aliases, grants, and trial records to expand a capped or sparse result. The organism pages show their review coverage, and the three pilot pages are the first to receive the cross-journal backfill.
