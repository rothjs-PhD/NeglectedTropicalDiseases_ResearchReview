# NTD Atlas evidence audit and clickable phylogeny

## Interaction

After R renders `docs/figures/ntd_eukaryota_opentree.svg` and `ntd_bacteria_opentree.svg`, the website builder generates organism profiles and `scripts/enrich_atlas.py` wraps exact-matching scientific-name SVG text nodes in accessible links.

- Click *Schistosoma mansoni* (or another labeled tip) in the embedded tree to navigate to `#profile-schistosoma-mansoni`.
- The selected organism profile is highlighted by the website's `:target` CSS.
- Direct SVG links point to the same page with a relative `../index.html#profile-...` anchor.
- If the Open Tree build fails, the production workflow fails: it cannot silently replace a synthetic phylogeny with a hand-built classification plot. An independent Python-only preview check uses the existing explicitly labeled curated diagrams.

## Evidence schema

All **50 taxa** are covered by `data/ntd_evidence_coverage.csv`. The current first-pass audit contains **19 primary-publication entries from 17 taxa**; the other 33 taxa remain `Not yet assessed` until individual primary studies are curated.

### Files

- `data/ntd_taxa.csv`: broad exploratory qualitative genetics and model ratings. These **are not validated capability scores**.
- `data/ntd_references.csv`: primary-publication claims, organism, experimental model, DOI, year, review note. Records should describe the actual manipulation and stage tested.
- `data/ntd_capability_evidence.csv`: **sparse positive-evidence table**; each row has a taxon, a capability, a demonstrated finding, and a DOI that must occur in `data/ntd_references.csv`.
- `data/ntd_evidence_coverage.csv`: one record per organism. A missing paper means *not yet assessed*, never a negative result.

### Capability definitions (initial taxonomy)

1. **Targeted editing**: direct locus-specific genomic editing or disruption, not merely transfection.
2. **Stable transgenesis / transformation**: stable genetic introduction or expression demonstrated in the cited organism and life-cycle stage; bacterial stable plasmid transformation does not imply parasite germline transmission.
3. **RNAi or CRISPRi**: gene-specific knockdown or transcriptional repression.
4. **Pooled screening**: multiplexed genetically perturbed libraries with pooled readout; does not imply genome-wide scale.
5. **Genome-scale screening**: assay covering a large fraction of genes, with method-specific biases and life-stage limitations.
6. **Host infection model**: experimentally demonstrated infection/propagation in vivo relevant to the cited manipulation.

**Do not interpret missing capabilities as absent.** No study should be generalized from one species to an untested related species, or from promastigotes to mammalian intracellular amastigotes, or from transient manipulation to stable inheritance.

## How we systematically expand the evidence

For each species:

1. Search PubMed/Europe PMC and primary papers using synonyms and strain names; record query, date, publication ID and assay stage.
2. Extract **paper-specific capabilities**: method, gene target, species/strain, developmental stage, expression/selection, culture/host system, reproducibility, and nature of perturbation.
3. Add DOI-backed claims as separate `ntd_references.csv` entries; then add only explicitly demonstrated capabilities to `ntd_capability_evidence.csv`.
4. Record evidence coverage without turning missing literature into a negative claim; retain reviewer/date and manuscript-level caveats.
5. Review species assignments and in-host versus in-vitro screening separately in pull requests.

This is an initial **literature expansion and evidence-tracking infrastructure**, not a completed systematic review of all NTD organisms.

## Scientific sources

- Vinayak et al., *Nature* (2015), https://doi.org/10.1038/nature14651
- Watson et al., *Nature Communications* (2025), https://doi.org/10.1038/s41467-025-63012-1
- Sidik et al., *Cell* (2016), https://doi.org/10.1016/j.cell.2016.08.019
- Alsford et al., *Nature* (2012), https://doi.org/10.1038/nature10771
- DeJesus et al., *mBio* (2017), https://doi.org/10.1128/mBio.02133-16

All 19 research studies are individually enumerated in the DOI table.
