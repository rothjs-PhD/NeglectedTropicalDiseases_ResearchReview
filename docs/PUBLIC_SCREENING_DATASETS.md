# Public HTS and genetic-screen resource links — 7 December 2026

## Scope and user-facing design

The research atlas retains all of the existing **Experimental capabilities** cards and biochemical/phenotypic *assay descriptions*. It adds a separate **Public screening datasets** section to each of the 50 organism profiles. The section contains **only outgoing URLs**; no hit lists, assay results, sequences, files or accession contents are imported or stored.

Two columns distinguish:

- **Genomic/genetic screens:** organism-level parasite CRISPR, transposon, RNAi or BarSeq experiments. A **host-genomic screen** is explicitly marked as host-cell genetics rather than pathogen gene essentiality.
- **Chemical HTS and phenotypic screens:** PubChem BioAssay (AID), archived chemical-activity collections, whole-cell/biochemical screening data, and original-paper supplementary screening datasets.

Every link is assigned an **access type**:

1. **Public accession** — a specific GEO GSE, NCBI BioProject PRJ, or other accession containing deposited data.
2. **PubChem BioAssay** — direct assay record with chemical activity measurements.
3. **Paper with supplemental screen data** — article landing page hosting supplemental tables/data (not a direct raw-data accession).
4. **Research database portal** — wider dataset search interface, not a single experiment.

Data live in `data/ntd_screening_datasets.csv` and `data/ntd_screening_coverage.csv` (one row per organism). The initial pass identifies **38 publicly linkable records over 12 organisms**; other 38 organism pages explicitly say **no direct accession curated**, which is *not* a claim that HTS/genomics screens do not exist.

## Verified example accessions

| Organism | Type | Dataset/source |
|---|---|---|
| *Toxoplasma gondii* | Parasite genomic | [GSE98227, genome-wide parasite CRISPR](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE98227) |
| *T. gondii* | Parasite genomic | [GSE153785, artemisinin susceptibility CRISPR](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE153785) |
| *T. gondii* | Chemical HTS | [PubChem AID 1259421](https://pubchem.ncbi.nlm.nih.gov/bioassay/1259421) |
| *Cryptosporidium parvum* | Parasite targeted CRISPR | [2025 host-infection screen publication and supplemental materials](https://www.nature.com/articles/s41467-025-63012-1) |
| *C. parvum* | **Host** genomic | [GSE185247, host-cell CRISPR screen](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE185247) |
| *Leishmania major* | Chemical HTS | [PubChem AID 1063, promastigote screen](https://pubchem.ncbi.nlm.nih.gov/bioassay/1063) |
| *Leishmania donovani* | Parasite genetic | [PRJNA994717, barcoded drug-resistant parasite sequencing](https://www.ncbi.nlm.nih.gov/bioproject/PRJNA994717) |
| *L. donovani* | In vivo BarSeq | [PRJNA1392034, infected mouse tissue barcode sequencing](https://www.ncbi.nlm.nih.gov/bioproject/PRJNA1392034) |
| *Trypanosoma brucei* | Parasite RNAi | [Genome-scale cell-cycle RIT-seq, article Supplementary Data 1](https://www.nature.com/articles/s41467-022-33109-y) |
| *T. cruzi* | Chemical HTS | [PubChem AID 2294, parasite infection screen](https://pubchem.ncbi.nlm.nih.gov/bioassay/2294) |
| *Schistosoma mansoni* | Biochemical qHTS | [PubChem AID 485364, peroxiredoxin/TGR inhibition](https://pubchem.ncbi.nlm.nih.gov/bioassay/485364) |
| *Giardia duodenalis* | Chemical HTS | [PubChem AID 540267](https://pubchem.ncbi.nlm.nih.gov/bioassay/540267) |
| *P. falciparum* | Parasite genomic | [PRJEB31716, piggyBac QIseq](https://www.ncbi.nlm.nih.gov/bioproject/PRJEB31716) |
| *Mycobacterium tuberculosis* | Bacterial TnSeq | [PRJNA341349, essentiality saturation](https://www.ncbi.nlm.nih.gov/bioproject/PRJNA341349) and [MtbTnDB](https://www.mtbtndb.app/) |
| Dengue virus | **Host** genomic | [GSE284379, DENV-2 replicon CRISPR](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE284379) |
| Dengue virus | Chemical HTS | [PubChem AID 540333, cytopathic-effect assay](https://pubchem.ncbi.nlm.nih.gov/bioassay/540333) |
| Chikungunya virus | Chemical HTS | [PubChem AID 1964107, nsP2 protease HTS](https://pubchem.ncbi.nlm.nih.gov/bioassay/1964107) |

## Larger dashboard tree

The homepage taxonomy diagram now has **larger 19-point SVG organism labels**, 34-unit vertical row spacing, larger disease annotations, and an expanded display container up to **1580 pixels wide**. The previous **75vh height cap is removed**: all tree tips fit in the document with **no inner vertical scrollbar**. This may make the page longer, which is intentional for readability. Existing user-controlled zoom remains available.

## Audit status and future enrichment

This is a reproducible first **verified-link pass**, not an exhaustive review of 50 organisms; the coverage CSV makes 38 outstanding organisms explicit. Search expansion should prioritize clinical infection and drug-discovery datasets for NTD organisms lacking public genome-wide parasite screens, as well as EBI BioStudies, EMBL-EBI ChEMBL-NTD, SRA/BioProject, VEuPathDB, PubChem and Zenodo.

Do not equate lack of a public screen accession with lack of a screen, publicly available data with freely reusable data, or host CRISPR screens with pathogen genetic fitness screens. Before adding a link, confirm exact taxon, stage, experimental perturbation and repository page identity.
