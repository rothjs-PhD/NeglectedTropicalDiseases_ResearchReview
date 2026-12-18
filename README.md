# Neglected Tropical Diseases — Research Atlas

A browsable, version-controlled research resource for neglected tropical diseases, related comparison organisms, experimental genetics, diagnostics, treatment, and therapeutic development.

## Open the interactive research website

### **<a href="https://rothjs-phd.github.io/NeglectedTropicalDiseases_ResearchReview/" target="_blank" rel="noopener noreferrer"><strong>View the NTD Research Atlas website</strong></a>**

Browse the interactive organism tree, compare DOI-linked experimental capabilities, and open a dedicated evidence-linked profile for each organism.

- <a href="https://rothjs-phd.github.io/NeglectedTropicalDiseases_ResearchReview/#phylogeny" target="_blank" rel="noopener noreferrer"><strong>Interactive organism tree</strong></a>
- <a href="https://rothjs-phd.github.io/NeglectedTropicalDiseases_ResearchReview/#capabilities" target="_blank" rel="noopener noreferrer"><strong>NTD Review Heatmap</strong></a>
- <a href="https://rothjs-phd.github.io/NeglectedTropicalDiseases_ResearchReview/publications/index.html" target="_blank" rel="noopener noreferrer"><strong>NTD Research Publications — 2000 onward</strong></a>
- <a href="https://rothjs-phd.github.io/NeglectedTropicalDiseases_ResearchReview/researchers/index.html" target="_blank" rel="noopener noreferrer"><strong>NTD researcher profiles and research-history maps</strong></a>
- <a href="https://rothjs-phd.github.io/NeglectedTropicalDiseases_ResearchReview/#directory" target="_blank" rel="noopener noreferrer"><strong>Organism directory</strong></a>
- <a href="https://rothjs-phd.github.io/NeglectedTropicalDiseases_ResearchReview/organisms/schistosoma-mansoni.html" target="_blank" rel="noopener noreferrer"><strong>Example: Schistosoma mansoni profile</strong></a>

If the published site hasn't updated after a merge, inspect [GitHub Actions](https://github.com/rothjs-PhD/NeglectedTropicalDiseases_ResearchReview/actions) and confirm the publishing workflow passed. GitHub Pages should deploy from **main /docs**, configured in [Pages settings](https://github.com/rothjs-PhD/NeglectedTropicalDiseases_ResearchReview/settings/pages).

## Complete PLOS NTD journal corpus (2007–present)

The [article-level journal explorer](docs/publications/corpus.html) searches the publisher DOI census. The [PLOS NTD Research Landscape](docs/publications/landscape.html) classifies the current corpus, shows an organism-by-year heatmap, and connects labels to their DOI records and abstract excerpts. See the [classification and validation methods](docs/PLOS_LANDSCAPE.md) for coverage and author identity status.

The [corpus acquisition and data model instructions](docs/PLOS_CORPUS.md) explain how to use the PLOS allofplos bulk archive, import JATS into a DOI-deduplicated SQLite database, audit it against the publisher DOI index, and regenerate the interactive article explorer. The historical aggregate Europe PMC/OpenAlex workflow is a separate, optional analysis and is **not** required for publisher XML ingestion.

## Rebuilding the website

The primary website is built without R from version-controlled data. Run in this order:

```bash
python -m pip install "cairosvg==2.7.1"
python scripts/build_site.py
python scripts/build_portal.py
python scripts/restructure_portal.py
python scripts/add_clinical_pipeline.py
python scripts/add_screening_dataset_links.py
python scripts/build_researcher_profiles.py
python scripts/build_publication_dashboard.py
python scripts/build_plos_corpus_dashboard.py
python scripts/enrich_publication_matrix.py
python scripts/build_research_dashboard.py
python scripts/build_organism_research.py
python scripts/add_research_genealogy.py
```

The generated homepage is saved to `docs/index.html`, organism pages are at `docs/organisms/<scientific-name>.html`, publication analytics at `docs/publications/index.html`, and researcher pages at `docs/researchers/`. Static figures are generated to `outputs/`.

Publication counts can be refreshed from **Actions → Refresh NTD bibliometric source snapshot**. Europe PMC counts are key-free; OpenAlex author and institution rankings require the repository secret `OPENALEX_API_KEY`. See [publication methods](docs/RESEARCH_PUBLICATIONS.md).

The dashboard is organized as **NTD Review Heatmap → NTD Research Review → Interactive organism tree**. Click any heatmap organism row for its full source-linked evidence profile. Researcher pages contain publication genealogy diagrams with cited milestones and the most recently observed *published* endpoint; recent publication is not proof of an active program. See [research dashboard methods](docs/HEATMAP_RESEARCH_DASHBOARD.md).

## Scientific review policy

- The interactive trees use **sequence-derived distances**. See the marker analysis below for scope and limitations.
- Experimental capabilities require linked primary research; unassessed does not mean unavailable.
- Diagnostic, first-line treatment, and therapeutic-pipeline records have individual evidence sources and review dates where curated. Many organism profiles are incomplete.
- The separate Open Tree R workflow remains available for scientific analysis without blocking website publishing.

Contributions and proposed updates can be reviewed in [pull requests](https://github.com/rothjs-PhD/NeglectedTropicalDiseases_ResearchReview/pulls).

## Marker analysis

The dashboard and profile trees read the same snapshots in `data/phylogeny/`. The main site build runs offline. Each panel provides a Newick file, NCBI accession table and pairwise CSV in `docs/figures/`. The viral panel compares four dengue serotypes with yellow fever. Other viruses remain separate. Profiles without a vetted marker appear below the tree.

The December 2026 review selected individual GenBank or RefSeq records, including partial SSU records. Giardia intestinalis represents Giardia duodenalis. T. brucei and T. pallidum use rhodesiense and pertenue records, respectively. Representative records cannot measure variation within a species. The comparison uses nuclear 18S, bacterial 16S or translated flavivirus NS5. Each panel uses its own alignment and scale. A zero distance or tied marker provides no evidence for a species-level split. Deep joins can reflect saturation or lineage-specific rates, even with high support.

### Reproducing a snapshot

1. Read the records in JSON order. Each row specifies the Atlas name, versioned NCBI accession and source interval. Use the full record unless a zero-based half-open interval is listed. NS5 intervals represent the annotated mature protein in genomic coordinates. Use standard translation. The alignment FASTA identifiers are the accession strings.
2. Align each panel separately with MAFFT 7.505, L-INS-i (`--auto` at these sizes). Nucleotide alignments used `--adjustdirectionaccurately`, including `--thread 4` for Eukaryota. Virus proteins used `--amino`. Preserve record order.
3. Write the three record fields separated by pipes without a header. Run `python scripts/infer_marker_tree.py Eukaryota alignment.fa records.map` (also Bacteria or Viruses). The offline refresh uses Biopython 1.89 and NumPy 2.3.5. JSON pairs are zero-based input indices, compared sites and mismatches. Tree nodes store branch length followed by leaf accession or bootstrap percentage and children.
4. The analysis retains columns with at least 90% unambiguous residues, then excludes missing or ambiguous sites per pair. It fits a neighbor-joining tree from uncorrected p-distances. Support measures recovery of each unrooted split in 200 resamples of retained columns (seed 42). Negative lengths are set to zero before midpoint display. Internal Newick labels give support. The midpoint has no inferred ancestral meaning.
5. Rebuild the site as described above. The dropdown uses observed pairwise counts, not distances calculated by summing fitted branches.

[MAFFT](https://pubmed.ncbi.nlm.nih.gov/23329690/) · [Neighbor joining](https://pubmed.ncbi.nlm.nih.gov/3447015/)
