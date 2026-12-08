# NTD Research Publications: data contract and methods

## Cohorts (2000–2026)

**Do not merge the following as if they were the same publication cohort.**

- **PLOS Neglected Tropical Diseases, 2007–2026:** Exact PLOS journal cohort filtered by ISSN 1935-2735, which began publication in 2007. Years 2000–2006 are **not applicable**, not evidence of zero NTD research. PLOS publication records are source-counted by Europe PMC or OpenAlex, with the provider/source recorded in dated snapshots. The old draft 2016–2025 report cannot be treated as a validated author/institution census.
- **Cross-journal NTD research, 2000–2026:** Separate disease-keyword queries of OpenAlex or Europe PMC, linked to the Atlas's WHO disease categories. These are **search-based proxies**, not a complete or disease-exclusive systematic literature corpus. They include indexing bias, variant disease names, ambiguity between host/pathogen, reviews, and potentially false-positive mentions. A disease's publications must not be attributed directly to every organism that causes it.

Snapshots:
- `data/publications/europepmc_counts.json`: ISSN journal annual publication counts plus TITLE_ABS disease-keyword annual counts. **No API credential needed**. About 600 year/condition queries; expect a noninstant automated refresh.
- `data/publications/openalex_snapshot.json`: if the repository secret `OPENALEX_API_KEY` is available, add exact OpenAlex source identity, journal author and institution rankings, source citations, and researcher-author matched paper samples.

A scheduled/manual GitHub Action (`Refresh NTD bibliometric source snapshot`) generates these snapshots, commits them, and triggers the ordinary GitHub Pages regeneration. It also automatically runs on the first `main` push of that workflow after merge. **The PR preview does not imply live publication counts have already been fetched.**

## Researchers, profiles and publication history

Initial **six editorial NTD research profiles**, backed by institutional/lab pages:

- Wesley C. Van Voorhis — UW; parasitic drug discovery, disease-model translation. Institution https://aid.uw.edu/people/faculty/infectious-diseases/wesley-van-voorhis ; laboratory https://cerid.uw.edu/research/our-labs/van-voorhis-lab
- R. Kip Guy — University of Minnesota College of Pharmacy. https://www.pharmacy.umn.edu/our-faculty-staff/our-faculty/r-kip-guy
- Kayode K. Ojo — UW; target-based parasite drug discovery. https://cerid.uw.edu/people/kayode-ojo
- Choukri Ben Mamoun — Yale; parasite biology and therapeutics. https://medicine.yale.edu/profile/choukri-benmamoun/
- Dennis E. Kyle — University of Georgia; antiparasitic phenotypic screening and resistance. https://kylelab.franklinresearch.uga.edu/
- Rick L. Tarleton — UGA; Chagas disease genetics and therapeutics. https://ctegd.uga.edu/about/directory/rick-tarleton/

**Cutoff:** seed cohort independent of ranking, plus **at most 25** additional researchers among the top OpenAlex journal-cohort authors, provided each has at least **10 indexed PLOS NTD papers** and a stable disambiguated OpenAlex author identifier. This is a discoverability *threshold*, not a claim about scientific leadership or translational impact. Automatic candidates remain marked **identity needs manual verification** and their institutional/personal website fields remain blank until source-verified.

Research-history maps are composed of **five-year chronological bins**. `data/ntd_researcher_milestones.csv` seeds 19 dated and source-linked representative publication milestones across the six verified people. Additional bibliography can appear after OpenAlex author disambiguation. Milestones represent actual publications, **not** a reconstructed biography, inferred lab ownership, unique senior authorship or proof that a drug program was led by that investigator. Drug development entries on researcher pages are linked by organism interest, never automatically attributed as the researcher's discovery or clinical trial.

## Research neglect index

The *Research neglect index* is currently a **schema with intentionally unpopulated burden and funding**, not a completed score. `data/ntd_neglect_inputs.csv` includes 50 organism rows with explicit blank values for:

- WHO/GBD disease-level DALYs, year and source;
- Annual G-FINDER neglected-disease R&D funding, year and source.

Sources for harmonization:
- WHO 2026 NTD report: https://www.who.int/teams/control-of-neglected-tropical-diseases/global-report-on-neglected-tropical-diseases-2026
- WHO monitoring of neglected-disease funding: https://www.who.int/observatories/global-observatory-on-health-research-and-development/monitoring/r-d-funding-flows-for-neglected-diseases-by-disease--year-and-funding-category---oct-2024
- G-FINDER open data: https://gfinderdata.impactglobalhealth.org/

**Do not distribute disease-level DALYs or funding across organisms by simply duplicating values and then calling the species independent measurements.** Diseases such as leishmaniasis include several species, and funding categories may aggregate research across diagnosis/therapeutic modalities and patient populations. Standardize year, disease ontology, geography, and currency/inflation adjustments before comparisons.

When all inputs align and the row is a WHO NTD organism, the current code computes an **explicitly provisional mathematical pressure proxy**, not a validated policy index:

`100 * ln(1 + burden_DALYs) / (1 + ln(1 + publication_count) + ln(1 + funding_USD / 1e6) + ln(1 + curated_organism_pipeline_records))`

This proxy has known problems (arbitrary log weights, indexing/coverage bias, raw counts vs research impact, approved-vs-investigational program conflation). It must **not** be used for investment/funding decisions without sensitivity analysis, robust disease ontology alignment, a defined disease cohort and a separately validated score. Missing values yield **N/A**, not zero; no unmeasured disease is assigned a false score.

The homepage's original six-method Capability Evidence Matrix remains intact; additional **sortable columns** show publication proxy counts, burden, R&D funding, molecule record count and score (only when measured). When the source snapshot is missing, disease-publication counts also remain **unmeasured**.

## Rebuilding

```sh
python -m pip install "cairosvg==2.7.1"
python scripts/build_site.py
python scripts/build_portal.py
python scripts/restructure_portal.py
python scripts/add_clinical_pipeline.py
python scripts/add_screening_dataset_links.py
python scripts/build_researcher_profiles.py
python scripts/build_publication_dashboard.py
python scripts/enrich_publication_matrix.py
```

The collector needs network access. Manual refresh on GitHub: **Actions → Refresh NTD bibliometric source snapshot → Run workflow → main**. An optional, free OpenAlex API key in repo Settings → Secrets and variables → Actions → `OPENALEX_API_KEY` enables disambiguated author and institutional rankings.


## Full-corpus author, drug-topic and collaboration rankings

The OpenAlex collector now scans the **entire indexed PLOS NTD journal cohort** rather than extrapolating author productivity from a top-cited sample. Its added `plos.author_metrics` record provides:

- **All papers per author:** one full credit for each unique OpenAlex author ID on a journal-indexed work, not fractionalized.
- **First and last byline position:** distinct counts from `authorships.author_position`. Last byline position is not proof of corresponding authorship, senior authorship, principal-investigator identity or research leadership.
- **Drug-discovery title keyword proxy:** explicit case-insensitive keyword matching of publication titles (drug, inhibitor, compound, small molecule, drug discovery, target validation, phenotypic screening, etc.). This is a *screening indicator*, with false positives and false negatives, NOT verified drug discovery or proven therapeutic pipelines.
- **Coauthorship network:** pairs of author IDs sharing at least two journal works, with a displayed subset restricted to the 200 highest-output authors. Joint papers do not establish formal lab collaboration or joint drug-development programs.

All four investigator rankings are separate views, not an arbitrary weighted score. Follow the OpenAlex author-ID links for identity verification. The collector records the indexed-work count, retrieval timestamp, methods and limitations in the JSON snapshot.

## Reliability and current configuration

The previous single GitHub Actions job used a **45-minute timeout**, running nearly 600 Europe PMC year/disease queries *before* considering OpenAlex. Its initial run was cancelled at that time limit, before any snapshots were committed. The log also showed an empty `OPENALEX_API_KEY`.

The refresh workflow now has **independent OpenAlex and Europe PMC jobs**. The Europe PMC job has a 180-minute budget, and the OpenAlex job a 90-minute budget, with each committing its own snapshot as soon as it completes. If the API key is missing, OpenAlex emits a clear workflow warning and the dashboard continues to display missing rankings rather than estimated counts.

Configure `OPENALEX_API_KEY` in repository **Settings → Secrets and variables → Actions**, then manually run **Actions → Refresh NTD bibliometric source snapshot → Run workflow**. Check that both JSON files under `data/publications/` are committed. The site build is triggered by those data commits.

## Future improvements

- Curate OpenAlex author identity using ORCID and affiliation corroboration; detect duplicate author identities.
- Count first/last/corresponding author contribution **only where metadata support it** and use fractional institutional counting as an optional mode.
- Disease–researcher/institution network visualization and coauthorship networks.
- Use explicit literature classifications (primary research, clinical trial, epidemiology, drug development, genomics).
- Disease-ontology mapping and GBD/G-FINDER harmonization, uncertainty intervals and sensitivity analysis for the neglect index.
