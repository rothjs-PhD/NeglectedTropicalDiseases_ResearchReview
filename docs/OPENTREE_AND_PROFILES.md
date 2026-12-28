# Open Tree phylogenies and evidence-linked species profiles

**Current project:** 50 taxon records in `data/ntd_taxa.csv`, four curated DOI-linked studies in `data/ntd_references.csv`. The ratings in `genetic_tools` and `model_system` were imported from our earlier exploratory atlas and remain **provisional**. An absent DOI indicates uncurated evidence, not absence of experimental methods.

## Automated CI render

`.github/workflows/render-atlas.yml` runs on relevant pull requests and when changes reach `main`.

1. Installs R and declared CRAN/Bioconductor dependencies.
2. Runs `scripts/check_data.R` for source table validation.
3. Runs `scripts/build_opentree.R`, which matches names with `rotl::tnrs_match_names`, retrieves **Open Tree of Life synthetic phylogenetic subtrees** with `rotl::tol_induced_subtree`, verifies tip identifiers, and draws trees using `ggtree` and `ggtreeExtra`.
4. Records OTT resolution and inclusion reports and Open Tree Newick trees in `outputs/`.
5. Runs `scripts/build_site.py` to generate virus classification, the full searchable species directory, and 50 clickable organism profiles. The website automatically uses validated Open Tree SVGs for cellular groups when present.
6. Confirms generated files and publishes HTML/PNG/PDF/Newick via GitHub Actions on `main`.

### Run locally

```r
# Install CRAN dependencies and Bioconductor packages:
install.packages(c("ape","rotl","ggplot2","readr","dplyr","tidyr",
                   "rmarkdown","knitr","BiocManager"))
BiocManager::install(c("ggtree","ggtreeExtra"), ask=FALSE, update=FALSE)
source("scripts/check_data.R")
source("scripts/build_opentree.R")
rmarkdown::render("NTD_ggtree.Rmd")
```

```bash
python -m pip install cairosvg==2.7.1
python scripts/build_site.py
```

The rendered web viewer lives in `docs/index.html` and can be hosted by GitHub Pages using the `main /docs` source.

### R validation policy

Any unrecognized or ambiguous taxon name must be reported, not automatically replaced with a guessed substitute. Species not placed in the synthetic tree are recorded in per-panel inclusion reports. The script fails rather than publishing if fewer than 75% of requested species resolve. Unresolved species remain visible in website profiles but are not drawn as if they had a known position.

The Open Tree is a synthesis of taxonomy and published phylogenetic estimates; **do not treat it as a sequence-inferred analysis or interpret its horizontal branch lengths as years or substitutions**.

### Sources

- rotl: https://docs.ropensci.org/rotl/
- ggtree: https://bioconductor.org/packages/release/bioc/html/ggtree.html
- ggtreeExtra: https://bioconductor.org/packages/release/bioc/html/ggtreeExtra.html
- DOI records: `data/ntd_references.csv`, linking directly to primary reports.
