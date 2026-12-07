# Neglected Tropical Diseases — Research Atlas

A browsable, version-controlled research resource for neglected tropical diseases, related comparison organisms, experimental genetics, diagnostics, treatment, and therapeutic development.

## Open the interactive research website

### **<a href="https://rothjs-phd.github.io/NeglectedTropicalDiseases_ResearchReview/" target="_blank" rel="noopener noreferrer"><strong>View the NTD Research Atlas website</strong></a>**

Browse the interactive organism tree, compare DOI-linked experimental capabilities, and open a dedicated evidence-linked profile for each organism.

- <a href="https://rothjs-phd.github.io/NeglectedTropicalDiseases_ResearchReview/#phylogeny" target="_blank" rel="noopener noreferrer"><strong>Interactive organism tree</strong></a>
- <a href="https://rothjs-phd.github.io/NeglectedTropicalDiseases_ResearchReview/#capabilities" target="_blank" rel="noopener noreferrer"><strong>Capability evidence matrix</strong></a>
- <a href="https://rothjs-phd.github.io/NeglectedTropicalDiseases_ResearchReview/#directory" target="_blank" rel="noopener noreferrer"><strong>Organism directory</strong></a>
- <a href="https://rothjs-phd.github.io/NeglectedTropicalDiseases_ResearchReview/organisms/schistosoma-mansoni.html" target="_blank" rel="noopener noreferrer"><strong>Example: Schistosoma mansoni profile</strong></a>

If the published site hasn't updated after a merge, inspect [GitHub Actions](https://github.com/rothjs-PhD/NeglectedTropicalDiseases_ResearchReview/actions) and confirm the publishing workflow passed. GitHub Pages should deploy from **main /docs**, configured in [Pages settings](https://github.com/rothjs-PhD/NeglectedTropicalDiseases_ResearchReview/settings/pages).

## Rebuilding the website

The primary website is built without R from version-controlled data. Run in this order:

```bash
python -m pip install "cairosvg==2.7.1"
python scripts/build_site.py
python scripts/build_portal.py
python scripts/restructure_portal.py
python scripts/add_clinical_pipeline.py
```

The generated website is saved to `docs/index.html`, and each organism page is at `docs/organisms/<scientific-name>.html`. Static figures are generated to `outputs/`.

## Scientific review policy

- The interactive tree is a **curated taxonomy diagram**, not a sequence-inferred molecular phylogeny.
- Experimental capabilities require linked primary research; unassessed does not mean unavailable.
- Diagnostic, first-line treatment, and therapeutic-pipeline records have individual evidence sources and review dates where curated. Many organism profiles are incomplete.
- The separate Open Tree R workflow remains available for scientific analysis without blocking website publishing.

Contributions and proposed updates can be reviewed in [pull requests](https://github.com/rothjs-PhD/NeglectedTropicalDiseases_ResearchReview/pulls).
