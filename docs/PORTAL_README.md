# NTD Research Atlas — Navigable portal

This release prioritizes browsing and research evidence rather than reconstructing a perfect molecular phylogeny.

## User experience

**Homepage:** `docs/index.html`

- At-a-glance metrics: 50 organisms, evidence coverage, catalogued organism–DOI records, and DOI-linked methods.
- The existing **curated taxonomy diagrams** for eukaryotes, bacteria and viruses, embedded as clickable SVG. Every taxon label navigates to a dedicated species page.
- Zoom buttons and panel controls.
- Searchable, sortable capability matrix (six method types).
- Searchable primary-publication summary cards.

**Profiles:** `docs/organisms/<scientific-name>.html`

Each organism page provides associated disease, NTD context, broader taxonomic placement, the earlier *provisional* genetic and model-system maturity ratings, curated method-specific DOI evidence (if present), publication-level experimental systems, and links to related species.

Example: `docs/organisms/schistosoma-mansoni.html`.

### Biological caveat

Current diagrams are curated taxonomic hierarchy diagrams, not a molecular tree or calibrated evolutionary distances. This explicit choice avoids blocking the website on incomplete Open Tree placements, such as the previously documented bacterial taxa absent from that synthetic topology. The separate `scripts/build_opentree.R` remains available for phylogenetic research but is **not a publishing dependency**.

Evidence records are not exhaustive, and positive capability annotations only appear where the versioned evidence CSV has a corresponding primary-paper DOI. The earlier general genetic-tool maturity field remains exploratory. Unassessed is never treated as not feasible.

## Rebuild locally

```sh
python -m pip install cairosvg==2.7.1
python scripts/build_site.py
python scripts/build_portal.py
```

Open `docs/index.html` in a browser. The tree links open `docs/organisms/<name>.html` without needing a web server.

The primary GitHub Actions workflow `Build and publish NTD Research Atlas` automatically creates and commits generated HTML, SVG, PNG and PDF after merging changes to main. GitHub Pages may then publish from **main /docs**. The separate profile-check workflow validates all 50 pages and tip-to-profile navigation in pull requests.

## Future development

Add publication curation with per-paper quality review, screening-host-stage metadata, editable pathogen-specific summaries, and evidence-aware comparative plots. Improve clade navigation only when the scientific taxonomy warrants it.
