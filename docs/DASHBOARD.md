# Research dashboard — interactive v1

The dashboard adds a responsive top-of-page overview to the existing evidence-linked Atlas. **No frontend framework, external charting CDN, or server is required**: GitHub Pages serves a standalone static `docs/index.html`.

## Features

- At-a-glance figures: organisms catalogued, organisms with curated literature, distinct organism–DOI records, and DOI-linked capability observations.
- Accessible CSS evidence coverage ring and capability counts, plus a histogram of curated publication years.
- Sortable heatmap across **50 organisms × six capabilities**: targeted editing, stable transformation, RNAi/CRISPRi, pooled screening, genome-scale screening, host infection model.
- Search and filters for organism/group and with-publication versus not-yet-assessed.
- Filled heatmap cells open primary-study DOI links; empty cells mean **not assessed**.
- Searchable publication summaries showing organism, experimental method, biological model, date, finding, and DOI.
- Inline Open Tree SVG panels retain clickable scientific-name tips linking to their organism profiles.

## Pipeline

```bash
python -m pip install cairosvg==2.7.1
python scripts/build_site.py
python scripts/enrich_atlas.py
python scripts/build_dashboard.py
```

The full main-branch action first runs `Rscript scripts/build_opentree.R`, then the three Python scripts. A Python-only PR check independently tests the dashboard without needing the R/Bioconductor package build.

### Open Tree coverage

The tree is an **Open Tree of Life synthetic topology**, not an aligned-sequence phylogeny or time-calibrated tree. Latest observed Open Tree runs placed 34/35 eukaryotes and 6/11 bacteria, with all excluded taxa recorded in `outputs/opentree_inclusion_*.csv`. Because the incomplete bacteria coverage is substantial, captions must state the number placed; missing organisms remain searchable on the site but are not given artificial branches.

### Data and provenance

The dashboard reports curated DOI records from `data/ntd_references.csv`, capability evidence from `data/ntd_capability_evidence.csv`, and all 50 organisms from `data/ntd_taxa.csv`. The genetic maturity fields from `ntd_taxa.csv` are still provisional and deliberately not used to infer heatmap positives. A dashboard zero is missing evidence, not biological absence.

## Suggested review

Inspect the website HTML artifact from the Python profile workflow, test sorting and filters, click the DOI-linked *Schistosoma mansoni* example, inspect the R build and excluded taxa list, then merge only when successful checks and output figures are confirmed.
