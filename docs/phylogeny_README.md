# NTD research phylogeny: first imported analysis

This is the first proposed analysis in the NTD Research Review repository. The data tables are **provisional**, not yet a publication-ready evidence assessment.

## What is included

- `data/ntd_taxa.csv`: 50 taxa, their NTD status, classifications, and preliminary ratings for genetics/model systems.
- `data/ntd_exceptions.csv`: conditions without single-pathogen phylogenetic placements.
- `NTD_ggtree.Rmd`: auditable Open Tree of Life (`rotl`) extraction, tree visualization (`ggtree`), and reproducible exports.
- `scripts/check_data.R`: simple taxon-table validation.

## Run locally in RStudio

Install R and packages:

```r
install.packages(c("ape", "rotl", "ggplot2", "dplyr", "readr",
                   "knitr", "rmarkdown"))
if (!requireNamespace("BiocManager", quietly=TRUE)) {
  install.packages("BiocManager")
}
BiocManager::install(c("ggtree", "ggtreeExtra"), ask=FALSE, update=FALSE)
```

Clone this repository, open its root in RStudio, and run:

```r
source("scripts/check_data.R")
rmarkdown::render("NTD_ggtree.Rmd")
```

R Markdown requires an internet connection on first successful `rotl` tree retrieval, and caches resulting Newick trees in `outputs/`. The source metadata is maintained in Git; regenerated figures and caches are deliberately excluded until explicitly reviewed for a release.

## Scientific limitations and review checklist

1. The Open Tree of Life synthetic topology is not a molecular phylogeny or time-scaled evolutionary distance estimate.
2. WHO NTD status is a property of the disease; listed pathogen names are representative taxa, not an exhaustive inventory of all etiologic agents.
3. Viruses are listed separately by RNA genome/family, not embedded in the cellular tree.
4. Noma is polymicrobial; podoconiosis is noninfectious; snakebite involves a venom source, not an infectious agent.
5. The values in `genetic_tools` and `model_system` were imported from our earlier exploratory atlas and require primary references before they should be considered validated.
6. `rotl` name resolution may fail for certain taxa; inspect output CSV reports and document taxonomic synonyms and missing IDs. Do not substitute unsupported taxonomic placements.

**No CI and no R runtime verification have yet been completed for this first import.** Next PR should lock dependencies with `renv`, validate `rotl` API behavior, and implement an automated render test.

## Key upstream references

- Open Tree of Life R interface: https://docs.ropensci.org/rotl/
- ggtree: https://bioconductor.org/packages/release/bioc/html/ggtree.html
- ggtreeExtra: https://bioconductor.org/packages/release/bioc/html/ggtreeExtra.html
- WHO NTD diseases: https://www.who.int/health-topics/neglected-tropical-diseases

## Collaboration

Use feature branches and draft pull requests. Scientific rating changes should include PMID/DOI citations and be reviewed before merge. Keep `main` as the reviewed baseline.
