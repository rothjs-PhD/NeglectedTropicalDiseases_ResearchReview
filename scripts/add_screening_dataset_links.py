#!/usr/bin/env python3
"""Add outgoing links to public screening resources to each generated organism page.

This is a link catalog, not a downloaded dataset mirror. All 50 taxa have a
coverage state; links reference validated accessions or study supplemental data.
Run after build_site.py, build_portal.py, restructure_portal.py and add_clinical_pipeline.py.
"""
from pathlib import Path
from html import escape
import csv
import re
from collections import defaultdict

ROOT=Path(__file__).resolve().parents[1]
DOCS=ROOT/"docs"
PAGES=DOCS/"organisms"
def rows(file):
    with (ROOT/"data"/file).open(newline="",encoding="utf-8") as f:
        return list(csv.DictReader(f))
def E(s):
    return escape(str(s or ""),quote=True)
def slug(s):
    return re.sub(r"[^a-z0-9]+","-",s.casefold()).strip("-")
taxa=[r for r in rows("ntd_taxa.csv") if r["include"].lower()=="yes"]
datasets=rows("ntd_screening_datasets.csv")
names={r["taxon"] for r in taxa}
assert len(names)==len(taxa)==50
allowed={"Genomic screen","Host-genomic screen","HTS"}
assert all(r["screen_type"] in allowed and r["taxon"] in names and r["url"].startswith("https://") for r in datasets)
assert len({(r["taxon"],r["url"]) for r in datasets})==len(datasets),"Duplicate organism-resource link"
by_taxon=defaultdict(list)
for r in datasets:by_taxon[r["taxon"]].append(r)
style="""
.screen-datasets{border:1px solid var(--edge);background:white;border-radius:12px;padding:22px;margin:20px 0}
.screen-datasets .dataset-groups{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}
.screen-datasets h3{font-size:15px;margin:12px 0}
.screen-datasets .dataset-item{border:1px solid var(--edge);border-radius:8px;padding:13px;margin:10px 0;background:#f7faf9}
.screen-datasets .dataset-item p{margin:6px 0;font-size:12px;color:#405552}
.screen-datasets .dataset-item a{font-size:13px;font-weight:700;overflow-wrap:anywhere}
.screen-datasets .dataset-label{font-size:11px;color:#55716c}
.screen-datasets .dataset-access{display:inline-block;font-size:10px;border-radius:4px;padding:3px 7px;background:#e6f1ee;color:#235f57;margin:5px 0}
.screen-datasets .empty-dataset{background:#faf8f1;border-left:3px solid #d0b26b;padding:10px;font-size:12px;color:#675b3e}
@media(max-width:800px){.screen-datasets .dataset-groups{grid-template-columns:1fr}.screen-datasets{padding:15px}}
"""
def group_html(group,entries):
    output='<div><h3>'+group+'</h3>'
    if not entries:
        output+='<div class="empty-dataset">No direct public screen dataset curated for this organism in this category yet. This is not evidence of absence.</div>'
    for r in entries:
        output+='<article class="dataset-item">'
        output+='<a target="_blank" rel="noopener noreferrer" href="'+E(r["url"])+'">'+E(r["title"])+' ↗</a>'
        output+='<p class="dataset-label">'+E(r["method"])+'</p>'
        output+='<span class="dataset-access">'+E(r["access_type"])+'</span>'
        if r["accession"]:
            output+='<p><strong>Accession:</strong> '+E(r["accession"])+'</p>'
        output+='<p><strong>Scope:</strong> '+E(r["scope"])+'</p>'
        output+='</article>'
    return output+'</div>'
for t in taxa:
    name=t["taxon"]
    file=PAGES/(slug(name)+".html")
    html=file.read_text(encoding="utf-8")
    assert 'id="organism-assays"' in html
    items=by_taxon.get(name,[])
    genomic=[r for r in items if r["screen_type"] in ("Genomic screen","Host-genomic screen")]
    chemistry=[r for r in items if r["screen_type"]=="HTS"]
    section=('<section class="screen-datasets" id="screening-datasets">'
             '<span class="eyebrow">External research resources</span>'
             '<h2>Public screening datasets</h2>'
             '<p class="subtitle">Outgoing links only: datasets and supplementary screening resources '
             'remain at their source repositories. A host-cell CRISPR screen is not a parasite '
             'genetic screen. Accession links identify the deposited data; other links may lead '
             'to article supplementary material or a wider searchable database.</p>'
             '<div class="dataset-groups">'
             +group_html("Genomic and genetic screens",genomic)
             +group_html("Chemical HTS and phenotypic screens",chemistry)
             +'</div></section>')
    # Insert directly after Experimental capabilities / Organism overview paired section,
    # ahead of clinical panels. The screen links remain distinct from assay protocols.
    anchor='<section class="clinical-panel" id="therapy">'
    if anchor not in html:
        raise RuntimeError("Therapy section missing for "+name)
    html=html.replace(anchor,section+anchor,1)
    html=html.replace('</style>',style+'</style>',1)
    file.write_text(html,encoding="utf-8")
# Adjust only homepage tree size, not the scale of contextual profile trees.
main=DOCS/"index.html"
html=main.read_text(encoding="utf-8")
assert 'id="phylogeny"' in html
css="""
#phylogeny{max-width:1580px;width:min(1580px,calc(100vw - 28px));position:relative;
left:50%;transform:translateX(-50%)}
#phylogeny .tree-frame{max-height:none!important;height:auto!important;overflow:visible!important}
#phylogeny .tree-frame svg{width:100%!important;height:auto!important;max-height:none!important;min-width:0!important}
#phylogeny .tree-tabs{margin-bottom:15px}
#phylogeny .tree-note{font-size:13px}
@media(max-width:650px){#phylogeny{width:calc(100vw - 20px)}}
"""
html=html.replace('</style>',css+'</style>',1)
main.write_text(html,encoding="utf-8")
print(f"Added public external screening links for {len(by_taxon)} organisms, all {len(taxa)} profiles, with {len(datasets)} total screen references.")
