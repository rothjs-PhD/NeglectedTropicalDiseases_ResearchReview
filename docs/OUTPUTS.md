# View and rebuild the figures

The repository includes a **curated taxonomic overview** as a web-ready HTML page and SVG panels. These are not sequence-inferred phylogenies.

- Open `docs/index.html` in a browser after cloning.
- The HTML uses `docs/figures/*.svg` for scalable images.
- GitHub Actions **Render NTD atlas figures** runs `scripts/build_site.py` whenever source data or rendering code changes on `main`. It generates `outputs/*.png` and `outputs/*.pdf` and commits them to the repository.
- To render locally: `python -m pip install cairosvg==2.7.1`; `python scripts/build_site.py`.
- To publish a website, go to repository **Settings → Pages**, choose **Deploy from a branch**, `main`, and folder `/docs`, then Save.
- The public URL, if Pages is enabled and published, will typically be `https://rothjs-phd.github.io/NeglectedTropicalDiseases_ResearchReview/` (GitHub will display the canonical URL). **Note:** GitHub Pages may make the website publicly accessible even if the repository is private; check visibility options before enabling.

## Relationship to the R Markdown

`NTD_ggtree.Rmd` is a separate workflow for trying to retrieve an **Open Tree of Life topology**. It is not currently part of this automated renderer, and it must be tested in a working R environment. The PNG/PDF outputs here are transparently labeled as **curated taxonomy visualizations** rather than validated Open Tree results.

The source data include provisional biological annotations; review their classifications and references before scientific publication.
