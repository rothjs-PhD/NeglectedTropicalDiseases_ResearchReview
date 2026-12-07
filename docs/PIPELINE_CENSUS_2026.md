# NTD therapeutic-program census — first expanded pass (7 December 2026)

## Atlas changes

- **Dashboard:** retains full 50-organism Capability Evidence Matrix.
- **Individual organism pages:** remove duplicate selected-organism heatmap row while preserving highlighted organism tree and detailed **Experimental capabilities** evidence cards.
- **Therapeutic pipeline:** expand the curated molecule–organism register from **17** to **52** records across **31** of 50 organisms. A program may be duplicated by pathogen for navigation, but is not an independent program in each species.
- **Coverage file:** `data/ntd_pipeline_coverage.csv` contains exactly one row for each organism; **19 entries have no curated named candidate**. This is a literature/inventory gap, **not evidence that the organism lacks drug research**.
- **Discovery queue:** the monthly Europe PMC candidate-harvester now adds therapeutic discovery and development queries in addition to genetics, model systems, and genome screening. New hits are *unreviewed leads* and are never automatically promoted to the validated drug table.

## Triage results (newly curated source-linked examples)

| Disease / organism | Molecule | Last verified milestone | Important scope limitation | Source |
|---|---|---|---|---|
| Cryptosporidiosis (C. parvum / C. hominis) | EDI048 | Phase II human challenge | Sponsor indication-level study NCT07249463, not separate species trials | https://www.novartis.com/clinicaltrials/study/nct07249463 |
| Cryptosporidiosis | KDU731 | Historical preclinical lead | Active advancement beyond the 2017 mouse/calf studies is not confirmed | https://www.nature.com/articles/nature22337 |
| Chronic Chagas (T. cruzi) | LXE408 | Phase II proof of concept | Distinct from leishmaniasis LXE408 protocols, NCT06632600 | https://www.novartis.com/clinicaltrials/study/nct06632600 |
| Chagas (T. cruzi) | DNDI-6148 | Phase I completed, **on hold** | Clinical-stage history must not be interpreted as active trial recruitment | https://dndi.org/news/2026/2025-rd-programmes-in-review-chagas-disease/ |
| Onchocerciasis (O. volvulus) | Emodepside | Phase II multipart trial | DNDi is assessing Part 2 after favorable Part 1 results | https://dndi.org/news/2026/2025-rd-programmes-in-review-parasitic-worms/ |
| Onchocerciasis (O. volvulus) | Oxfendazole | Phase II basket trial | eWHORM trial includes other parasites; trial identity must be checked by cohort | https://dndi.org/research-development/portfolio/oxfendazole-river-blindness/ |
| Lymphatic filariasis (W. bancrofti) | Oxfendazole | Phase IIa | Indian filariasis trial, species-specific efficacy not established by the sponsor summary | https://dndi.org/research-development/portfolio/oxfendazole-for-lymphatic-filariasis/ |
| STH (T. trichiura) | Emodepside | Phase III study | NCT06800248 studies whipworm with possible co-infections; do not infer separate efficacy programs for each co-infecting species | https://clinicaltrials.gov/study/NCT06800248 |
| Strongyloidiasis (S. stercoralis) | Emodepside | Phase IIa study published | Research indication differs from onchocerciasis and STH | https://pubmed.ncbi.nlm.nih.gov/40580974/ |
| Eumycetoma (M. mycetomatis) | Fosravuconazole | Phase II evidence; follow-on evaluation | Japanese onychomycosis approval is **not** eumycetoma approval | https://dndi.org/press-releases/2026/dndi-welcomes-ghit-support-registration-fosravuconazole-for-eumycetoma-collaboration-with-eisai/ |
| Buruli ulcer (M. ulcerans) | Telacebec | Phase II | NCT06481163 is separate from tuberculosis development | https://clinicaltrials.gov/study/NCT06481163 |
| Scabies (S. scabiei) | Moxidectin | Phase IIb dose-ranging evidence | Scabies remains an investigational indication; NCT05875441 | https://clinicaltrials.gov/study/NCT05875441 |
| Neurocysticercosis (T. solium) | Oxfendazole | Combined Phase II/III protocol | NCT06565507 is a combined-phase study; the current 13-stage UI shows undifferentiated Phase II with a scope note | https://clinicaltrials.gov/study/NCT06565507 |
| Dengue | EYU688 | Phase II | NCT06006559 | https://www.novartis.com/clinicaltrials/study/nct06006559 |
| Dengue | Mosnodenvir (JNJ-1802) | **Terminated** Phase II program | Historical entry; Janssen discontinued field trial in October 2024 | https://www.jnj.com/media-center/press-releases/johnson-johnson-to-discontinue-phase-2-field-study-evaluating-investigational-antiviral-for-the-prevention-of-dengue |
| Toxoplasmosis (T. gondii) | TgCDPK1 inhibitor 16c | Published preclinical candidate | 2026 J Med Chem lead-optimization work; no human trial evidence | https://pubmed.ncbi.nlm.nih.gov/42231809/ |
| Amoebiasis (E. histolytica) | Auranofin | Historic Phase I repurposing | Rheumatoid arthritis approval is **not** amoebiasis approval | https://pmc.ncbi.nlm.nih.gov/articles/PMC5192119/ |
| Melioidosis (B. pseudomallei) | Epetraborole | Mouse efficacy | 2026 preclinical protection; no verified human melioidosis trial | https://pubmed.ncbi.nlm.nih.gov/42748203/ |
| Chikungunya | SGC-NSP2PRO-1 | Hit discovery | Research probe, **not** a nominated clinical/preclinical development candidate | https://www.thesgc.org/chemical-probes/sgc-nsp2pro-1 |
| E. multilocularis | Isoalantolactone | Hit discovery | Laboratory efficacy reported 2026; no human therapeutic program substantiated | https://pubmed.ncbi.nlm.nih.gov/42909281/ |
| Giardiasis | Thienopyrrole carboxamide series | Hit discovery | In-vitro selective chemotype series, no nominated molecule or unique PubChem CID | https://pubmed.ncbi.nlm.nih.gov/37776606/ |
| Actinomycetoma (N. brasiliensis) | Dermaseptin DMS-DA6 | Hit discovery | Antimicrobial peptide research lead, not clinical candidate | https://pubmed.ncbi.nlm.nih.gov/42479333/ |
| Chromoblastomycosis (F. pedrosoi) | Phenanthroline metal complexes | Hit discovery | Chemical *class*, not one known molecule or active clinical project | https://pmc.ncbi.nlm.nih.gov/articles/PMC13188982/ |
| Malaria comparator (P. falciparum) | Ganaplacide + lumefantrine | Phase IIb pediatric study | Combined regimen; not one molecule | https://pubmed.ncbi.nlm.nih.gov/42994442/ |
| Rabies | Silevimig | Phase III trial published | Bispecific **biologic** for post-exposure prophylaxis; no PubChem small-molecule structure should be assigned | https://pubmed.ncbi.nlm.nih.gov/42764163/ |

## What *not* to overinterpret

1. Program dates reflect sources checked through **7 December 2026**; recruiting or terminated status may change without an automatic update to validated CSVs.
2. A clinical trial indexed by **disease** does not establish **species-specific** efficacy. The database reproduces disease-level program entries on relevant species pages only for discovery/navigation, with caveats.
3. **Research lead** is explicitly different from **Investigational program**. Demonstrating in-vitro growth inhibition is not equivalent to optimizing a lead, nominating a preclinical candidate, or obtaining an IND.
4. Two drugs in a combination are not one novel chemical entity. Biologics and antivenoms do not have simple PubChem 2D structures.
5. For drug codes lacking verified structural identity, do not fabricate a molecular structure; missing PubChem CID remains blank.
6. Studies involving co-infections should not automatically be assigned a disease indication for every possible co-infecting species.
7. Discontinued or paused historical programs are retained with their last documented stage **and** a separate status field.

## Remaining work

The organisms without curated entries remain available in `data/ntd_pipeline_coverage.csv`. Next review should prioritize **cestodes, fungal NTDs without named candidates, ectoparasites, trachoma/yaws, filarial species, and rare bacterial NTDs**; source-check sponsor programs, GHIT, WHO, CT.gov, Europe PMC and original medicinal chemistry literature.

Each newly published drug–organism entry must add an exactly matching row to both `ntd_therapeutic_pipeline.csv` and `ntd_pipeline_enrichment.csv` (stage/status/registry/structure metadata), then update the 50-organism coverage table. Automated searches provide leads, **not** valid stage assignments.
