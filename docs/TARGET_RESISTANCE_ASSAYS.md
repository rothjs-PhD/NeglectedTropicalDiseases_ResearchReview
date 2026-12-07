# Molecular targets, resistance mechanisms, and experimental assay evidence

## Research goals

The NTD Research Atlas distinguishes *experimental evidence* from *hypothesis or related-species extrapolation*.

The source-of-truth datasets are:

- `data/ntd_molecular_resistance.csv` — **52 organism–compound records** matching the therapeutic-pipeline registry; drug target and mechanism, separately graded target evidence, resistance mechanisms and separate resistance-evidence level, primary sources, species/compound scope limitations, and review date.
- `data/ntd_assays.csv` — **23 source-linked experimental assays across 13 organisms**, including biochemical assays, heterologously expressed target-functional assays, whole-cell phenotypic screens, and drug-susceptibility methods.
- `data/ntd_assay_coverage.csv` — **50 organism-level coverage rows**, making gaps visible without asserting absence.
- `data/ntd_therapeutic_pipeline.csv` and `data/ntd_pipeline_enrichment.csv` — existing stage, trial, chemistry and program records.

### Important distinctions

1. **Drug target vs activation enzyme:** TcNTR activates benznidazole and nifurtimox; it is *not necessarily* the direct downstream lethal target.
2. **Target evidence vs resistance evidence:** Knowing that a compound inhibits an enzyme does not demonstrate a clinically relevant resistant strain.
3. **Species-specific vs related-species:** LXE408 proteasome resistance mutations β4 F24L (*L. tarentolae*) and β5 Y113F (*T. brucei*) are experimentally informative but are not demonstrated clinical resistance in *L. donovani*, *L. infantum* or *T. cruzi*.
4. **Mutant biochemical IC50 vs clinical resistance:** CpPI4K Y705A/Y907A affects EDI048/KDU731 enzymatic sensitivity. These are engineered constructs and should never be presented as clinical resistance markers.
5. **Screening assay vs genetic screen:** A compound-library phenotypic screen is not equivalent to pooled genetic essentiality screening. In *Experimental capabilities*, both are separately described.
6. **Heterologous target function vs whole-organism screening:** O. volvulus SLO-1A electrophysiology in HEK293 cells directly measures parasite channel properties, but is not an ex vivo adult-worm screen.
7. **Missing data:** “Not curated” is an evidence-inventory state, never a negative assertion about the existence of assays, resistance, or published studies.

## Selected primary sources

| Organism | Drug or assay | Primary evidence | Reference |
|---|---|---|---|
| *Schistosoma mansoni* | Praziquantel; Sm.TRPM_PZQ | Drug-activated ion channel and genotype-dependent response | https://pubmed.ncbi.nlm.nih.gov/31653697/ ; https://pubmed.ncbi.nlm.nih.gov/34936381/ |
| *S. mansoni* | SmTGR biochemical HTS | Recombinant thioredoxin glutathione reductase, miniaturized kinetic assay in 1536 wells | https://pubmed.ncbi.nlm.nih.gov/18665782/ |
| *S. mansoni* | Larval motility HCS | Time-lapse multidimensional schistosomulum phenotyping | https://pmc.ncbi.nlm.nih.gov/articles/PMC7752906/ |
| *T. cruzi* | Benznidazole/nifurtimox | Type I nitroreductase activation and laboratory cross-resistance | https://pubmed.ncbi.nlm.nih.gov/18367671/ ; https://pubmed.ncbi.nlm.nih.gov/22551809/ |
| *T. cruzi* | Intracellular amastigote HCS | Automated parasite/host quantification without requiring transgenic lines | https://pubmed.ncbi.nlm.nih.gov/20547819/ |
| *Leishmania* | LXE408 | Selective 20S proteasome inhibition, cross-species β4/β5 resistance | https://pmc.ncbi.nlm.nih.gov/articles/PMC7549094/ |
| *L. donovani* | Intramacrophage imaging HTS | Phenotypic compound screening in intracellular amastigotes | https://pubmed.ncbi.nlm.nih.gov/22720099/ |
| *L. donovani* | DNDI-6174 | Cytochrome b/complex III inhibitor with drug-selected mutant studies | https://pmc.ncbi.nlm.nih.gov/articles/PMC7615677/ |
| *Cryptosporidium parvum* | EDI048/KDU731 | Recombinant PI4K kinase inhibition and engineered Y705/Y907 mutations | https://www.nature.com/articles/s41564-024-01810-x |
| *C. parvum* | HCT-8 cell-based phenotypic HTS | Intracellular parasite inhibition and host cell counterscreen | https://pmc.ncbi.nlm.nih.gov/articles/PMC5310922/ |
| *Onchocerca volvulus* | Emodepside | SLO-1A channel single-channel patch-clamp in HEK293 | https://pubmed.ncbi.nlm.nih.gov/40799743/ |
| *Toxoplasma gondii* | TgCDPK1 | Enzyme phosphorylation ELISA, compared with parasite growth | https://pmc.ncbi.nlm.nih.gov/articles/PMC13339196/ |
| *Dengue virus* | Antiviral HTS | Reporter replicon and infection luciferase assays | https://pubmed.ncbi.nlm.nih.gov/31678478/ |
| *Madurella mycetomatis* | Ravuconazole/fosravuconazole | Clinical-isolate antifungal MIC assay and CYP51 sequence evaluation; not definitive CYP51-mediated resistance in high-MIC isolates | https://pmc.ncbi.nlm.nih.gov/articles/PMC9804462/ |
| *Mycobacterium ulcerans* | Telacebec (Q203) | QcrB respiratory targeting and experimental selection of mutants | https://pmc.ncbi.nlm.nih.gov/articles/PMC6299076/ |

## Website layout

- Homepage: **Capability evidence matrix remains intact**.
- Organism pages: **Highlighted organism tree → Organism overview + Experimental capabilities**.
- The Experimental capabilities panel retains the original six genetic methods and appends two separate subsections: **Biochemical and target-functional assays**, and **Phenotypic screening and susceptibility assays**. Entries specify actual organism/stage, readout, screening scale, and study link.
- Therapeutic-development cards append **Molecular target, mode of action, resistance mechanism, independent evidence levels, experimental source and interpretation limitations** to each catalogued molecule.

## Next iteration / systematic review

A fully exhaustive systematic assay inventory still requires dedicated searches for each of the 50 species, including synonym names, clinical disease syndromes, genetic strains and host systems. Candidate-discovery workflows are not treated as validated scientific evidence. Useful future enhancements include target UniProt/VEuPathDB IDs, PDB structures and homologs, biochemical IC50 / cellular EC50 values, stage-specific phenotypic potency, known resistance substitutions with coordinates, and citation-quality audits.
