# Clinical pathways and drug-development timelines

Every organism page includes **Diagnosis**, **First-line therapy**, and **Therapeutic development pipeline** panels. These are generated from version-controlled data, not scraped live and not inferred from neighboring species.

## Sources of truth

- `data/ntd_clinical_evidence.csv`: organism, diagnostic pathway, treatment summary, clinical caveat, diagnostic guideline URL, therapeutic guideline URL, review date.
- `data/ntd_therapeutic_pipeline.csv`: organism, molecule, controlled milestone, established-treatment versus investigational program, indication, caveat on organism specificity, primary program source, date checked.
- `scripts/add_clinical_pipeline.py`: postprocessing build. Run after `build_site.py`, `build_portal.py`, `restructure_portal.py`.

We initially curated clinical guidance for **9 of 50 organisms** and **11 organism–drug timeline entries**. The remaining species have explicit "Not yet curated" panels.

## Stage definitions

The timeline shows exactly one of: **Lab → Preclinical → Phase I → Phase II → Phase III → Approved**.

- **Lab**: laboratory discovery/in vitro lead work.
- **Preclinical**: nonclinical efficacy, PK/PD or toxicology programs; not a human trial.
- **Phase I–III**: documented clinical development. A stage is program- and indication-specific and should be checked against dated sponsor reports and trial registries.
- **Approved**: existing marketed treatment benchmark where documented. Approval may be restricted to a jurisdiction, indication or age group, and does **not** imply an investigational pipeline or approval for each parasite species.

A milestone tile indicates the *reported stage*, not evidence that every earlier stage was successful. In a disease-wide clinical program (e.g., visceral leishmaniasis), linking a candidate to an organism page does **not** establish organism-specific efficacy.

## Curator rules

1. A first-line treatment requires a relevant official guideline; include clinical syndrome, species, geography, age, immune status and caveats when relevant.
2. A candidate requires a source establishing drug identity, program indication and stage; record date checked and whether the source is disease-wide or species-specific.
3. New candidates should not be promoted through stages without a new source. Historical or discontinued programs should be marked appropriately in a future richer schema.
4. Do not substitute "no candidates" or "no therapy" for "not yet curated."
5. This is a working research evidence atlas, not a comprehensive and continuously updated clinical guideline or pipeline registry.

## Representative official sources

- CDC Schistosomiasis diagnosis: https://www.cdc.gov/schistosomiasis/hcp/diagnosis-testing/
- CDC Schistosomiasis therapy: https://www.cdc.gov/schistosomiasis/hcp/treatment/
- CDC Leishmaniasis diagnosis: https://www.cdc.gov/leishmaniasis/hcp/diagnosis/
- CDC Leishmaniasis therapy: https://www.cdc.gov/leishmaniasis/hcp/clinical-care/
- CDC Chagas diagnosis: https://www.cdc.gov/chagas/hcp/diagnosis-testing/index.html
- CDC Chagas treatment: https://www.cdc.gov/chagas/treatment/index.html
- CDC Cryptosporidium diagnosis: https://www.cdc.gov/cryptosporidium/hcp/diagnosis-testing/index.html
- DNDi leishmaniasis 2025 program update (published in 2026): https://dndi.org/news/2026/2025-rd-programmes-in-review-leishmaniasis/
- DNDi DNDI-6899 program: https://dndi.org/research-development/portfolio/dndi-6899/
