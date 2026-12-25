# NTD Review Heatmap and research-landscape dashboard

## Dashboard layout

Homepage research sections, in order:

1. **NTD Review Heatmap** — the original six-method capability matrix, with published literature, normalized visual evidence coverage, funding, burden, therapeutic records, and neglect score fields. All 50 organism rows navigate to their full **organism profile**, regardless of where clicked within the row; keyboard users can focus a row and use Enter/Space. The original DOI-linked evidence lives in that organism profile's experimental capability cards, assay studies, public screening datasets, first-line treatment, trial IDs, drug targets, resistance, and the new **Research evidence** navigation guide.
2. **NTD Research Review** — homepage publication time trend (when snapshot present), drug-program inventory bars, featured researcher directory, and an interactive *research readiness vs investigational program associations* scatterplot, all linking back to organism and researcher profiles.
3. **Interactive organism tree** — remains full-width, enlarged, and clickable.
4. Supporting organism directory.

### Heatmap visual semantics

- Orange ↔ off-white ↔ purple is a **within-column** normalized count/evidence scale among **observed entries**, not a validated, across-column weighted scientific-knowledge index.
- Demonstrated capabilities appear in purple with a check mark. Gray diagonal stripes indicate missing or unassessed evidence. Orange marks the low end of documented coverage and the high end of burden or neglect.
- Numeric columns are individually normalized based on the displayed curated records. Numbers are printed alongside color; colors are never the only information.
- A pipeline count of 0 means **zero curated program records**, not proof that a species lacks drug research. The experimental-assay and screening sections are also incomplete.
- Disease-level publication counts are keyword proxies, and must not be conflated with species-specific article counts.
- The **research neglect index** remains N/A when disease burden, funding or publication cohorts lack compatible data.
- Accessible row navigation supersedes any link in the numeric/DOI cells; all outgoing scientific source links remain available within the organism profile.

### Opportunity plot limitations

A validated burden-adjusted neglect plot cannot yet be generated because WHO/GBD burden and G-FINDER funding are not complete or harmonized across the 50 organisms. Instead, the homepage plots two **directly documented inventory dimensions**:
- x: number of documented genetic capabilities + curated assay examples + links to genomic/chemical screening datasets;
- y: number of investigational organism–drug associations, irrespective of drug status; separate active-program interpretation requires program-specific evaluation.

This exploratory scatterplot illustrates where research **infrastructure and therapeutic-program records differ**. It **must not** be interpreted as an epidemiologic unmet-need, market-size, clinical efficacy, or funding-prioritization score. Distinct organisms sharing one disease may share publications or clinical programs; they are not independent epidemiologic observations.

## Researcher genealogy figures

The uploaded single-page **Wesley Van Voorhis Research Tree Poster (1982–2026)** provides the visual/scientific template:

- parallel research branches, e.g. historical immunology and immune evasion, TprK syphilis immunity, enzyme/drug screening, MetRS/NMT, selective parasite kinases, cryptosporidiosis CDPK1 development, shared chemical screening, and structural/viral platforms;
- dated source-linked publication nodes, with solid chronological continuity **within the research theme**;
- visually marked 2025–2026 papers, and **last observed published endpoint** for each thematic branch;
- original published sources for the papers; no assertions that most recent paper equals an actively funded development program;
- a clear caution distinguishing *preclinical calf/mouse efficacy* from a *clinical trial*, and identifying the negative clofazimine cryptosporidiosis Phase IIa outcome as an actual negative result.

The current curated research genealogy CSV (`data/ntd_research_genealogy.csv`) contains **26 referenced Van Voorhis branch milestones** drawn from the uploaded poster's publication references. Other initial researchers use the curated `ntd_researcher_milestones.csv` evidence as a smaller, clearly preliminary research-theme diagram, rather than inventing a richer career history. `scripts/add_research_genealogy.py` builds the figures as **interactive SVG diagrams with clickable publication nodes** and responsive horizontal scrolling. References open on the original source site.

**Researcher inclusion** remains initial six editorial/therapeutic-research researchers, with a separate bibliography-based expansion threshold at ten indexed PLOS NTD papers (up to 25 additional authors, subject to human identity verification). A source-linked milestone is not proof of senior/sole authorship or that the person currently directs that program.

## Build

The existing site build, clinical panels and linked datasets should run first. The final steps:

```sh
python scripts/enrich_publication_matrix.py
python scripts/build_research_dashboard.py
python scripts/add_research_genealogy.py
```

All three new features are reproducible from CSV/JSON datasets, not manually patched static HTML. The GitHub Actions build and profile-validation workflows compile and test these additions. PLOS NTD publication counts and longitudinal author metadata remain dependent on successful published snapshot refresh.
