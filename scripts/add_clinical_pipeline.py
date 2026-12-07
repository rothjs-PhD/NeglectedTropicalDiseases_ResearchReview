#!/usr/bin/env python3
"""Enhance tree-first organism profiles with source-linked clinical and R&D panels.

Run after build_site.py, build_portal.py, and restructure_portal.py.
A missing record must render 'Not yet curated', never an inferred therapy or
a fictional pipeline candidate. All stages come from controlled vocabulary.
"""
from collections import defaultdict
from html import escape
from pathlib import Path
import csv
import re

ROOT=Path(__file__).resolve().parents[1]
DOCS=ROOT/"docs"
PAGES=DOCS/"organisms"
STAGES=["Lab","Preclinical","Phase I","Phase II","Phase III","Approved"]

def readcsv(name):
    with (ROOT/"data"/name).open(encoding="utf-8",newline="") as handle:
        return list(csv.DictReader(handle))
def E(text):
    return escape(str(text or ""),quote=True)
def slug(text):
    return re.sub(r"[^a-z0-9]+","-",text.casefold()).strip("-")
taxa=[r for r in readcsv("ntd_taxa.csv") if r["include"].casefold()=="yes"]
clinical=readcsv("ntd_clinical_evidence.csv")
pipeline=readcsv("ntd_therapeutic_pipeline.csv")
names={r["taxon"] for r in taxa}
assert len(names)==len(taxa)==50
assert all(r["taxon"] in names for r in clinical+pipeline)
assert len({r["taxon"] for r in clinical})==len(clinical)
assert all(r["stage"] in STAGES for r in pipeline)
assert all(r["source_url"].startswith("https://") for r in pipeline)
assert all(r["diagnostic_source_url"].startswith("https://") and r["therapeutic_source_url"].startswith("https://") for r in clinical)
assert all(r["program_type"] in ("Investigational","Established treatment") for r in pipeline)
clinical_by={r["taxon"]:r for r in clinical}
pipeline_by=defaultdict(list)
for r in pipeline:
    pipeline_by[r["taxon"]].append(r)

css="""
/* All phylogeny labels visible at default fit; no nested scrollbar. */
#phylogeny .tree-frame{height:auto!important;max-height:none!important;min-height:0!important;
 overflow:visible!important;display:flex;justify-content:center;align-items:center}
#phylogeny .tree-frame svg{display:block;width:100%;height:auto;max-height:75vh;min-width:0!important}
#phylogeny .tree-tabs{margin-bottom:12px}
.return-to-tree{display:inline-flex;align-items:center;gap:7px;padding:8px 12px;
 border:1px solid #c7dcd6;border-radius:8px;background:#eff8f4;text-decoration:none;
 color:#17695e;font-weight:700;font-size:13px}
.return-to-tree:hover{background:#dff1e9}
.clinical-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px;margin:20px 0}
.clinical-panel{border:1px solid var(--edge);border-radius:12px;padding:22px;background:#fff;min-width:0}
.clinical-panel h2{font-size:21px;line-height:1.2}
.clinical-panel p{font-size:14px;line-height:1.65}
.clinical-panel .source{font-size:12px;overflow-wrap:anywhere}
.clinical-panel .review-date{font-size:11px;color:var(--muted)}
.clinical-empty{border-left:4px solid #d5b46f;background:#faf8ef;padding:12px;color:#735f30;font-size:13px}
.pipeline-panel{border:1px solid var(--edge);border-radius:12px;padding:22px;background:#fff;margin:20px 0}
.pipeline-head{display:flex;gap:18px;flex-wrap:wrap;justify-content:space-between;align-items:start}
.pipeline-stages{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:5px;margin:14px 0 6px}
.pipeline-stage{min-width:0;padding:11px 3px;text-align:center;font-size:11px;font-weight:650;
 background:#eef2f1;color:#687a75;border:1px solid #dfe6e3;border-radius:5px}
.pipeline-stage.current{background:#176d63;color:#fff;border-color:#176d63;
 box-shadow:0 0 0 2px #d6eae1;font-weight:800}
.pipeline-stage.approved.current{background:#255f89;border-color:#255f89}
.pipeline-candidate{padding:18px 0;border-bottom:1px solid var(--edge)}
.pipeline-candidate:last-child{border-bottom:0}
.pipeline-candidate h3{margin:0 0 5px;font-size:18px}
.pipeline-candidate p{margin:8px 0;color:#465955;font-size:13px}
.pipeline-candidate .stage-note{font-size:12px;color:var(--muted)}
.pipeline-pill{font-size:11px;font-weight:750;padding:4px 9px;border-radius:20px;
 background:#e5f1ed;color:#265c52;display:inline-block}
.pipeline-pill.established{background:#e5edf4;color:#315a7c}
.pipeline-scope{font-size:12px;background:#f4f7f6;border-radius:6px;padding:10px;margin:9px 0}
.pipeline-legend{font-size:12px;color:var(--muted)}
@media(max-width:820px){
 .clinical-grid{grid-template-columns:1fr}
 .pipeline-panel,.clinical-panel{padding:15px}
 .pipeline-stage{font-size:9px;padding:9px 2px}
}
"""
def panels(name):
    item=clinical_by.get(name)
    if item:
        diag=(
            f'<p>{E(item["diagnosis"])}</p>'
            f'<p class="source"><a href="{E(item["diagnostic_source_url"])}" target="_blank" rel="noopener noreferrer">Diagnostic guidance and source</a></p>'
            f'<p class="review-date">Reviewed in atlas: {E(item["reviewed_on"])}</p>')
        care=(
            f'<p>{E(item["first_line_therapy"])}</p>'
            f'<div class="pipeline-scope">{E(item["clinical_notes"])}</div>'
            f'<p class="source"><a href="{E(item["therapeutic_source_url"])}" target="_blank" rel="noopener noreferrer">Treatment guidance and source</a></p>')
    else:
        diag=('<p class="clinical-empty">Not yet curated for this organism. '
              'No diagnostic algorithm is inferred from related species.</p>')
        care=('<p class="clinical-empty">Not yet curated for this organism. '
              'First-line therapy depends on disease form, setting, and host; '
              'no treatment is assigned without a clinical source.</p>')
    return (
        '<div class="clinical-grid" id="clinical-pathway">'
        '<section class="clinical-panel" id="diagnostics"><span class="eyebrow">Clinical pathway</span>'
        '<h2>Diagnosis</h2>'+diag+'</section>'
        '<section class="clinical-panel" id="therapy"><span class="eyebrow">Clinical management</span>'
        '<h2>First-line therapy</h2>'+care+'</section></div>'
    )

def timeline(stage):
    return (
        '<div class="pipeline-stages" role="img" aria-label="Development timeline: '
        +E(stage)+'; other stages are not asserted">'
        +''.join(
            f'<div class="pipeline-stage{" current" if st==stage else ""}{" approved" if st=="Approved" else ""}">'
            f'{E(st)}</div>' for st in STAGES
        )+'</div>'
    )

def development(name):
    items=pipeline_by.get(name,[])
    if not items:
        content=(
            '<div class="clinical-empty">No pipeline molecules have been curated for this organism yet. '
            'This does not establish an absence of ongoing drug development. '
            'Stage assignment requires a source and a dated evidence review.</div>'
            +timeline("not-assessed")
        )
    else:
        content=''
        for r in items:
            established=r["program_type"]=="Established treatment"
            pill="Approved treatment benchmark" if established else "Investigational program"
            content+=(
                '<article class="pipeline-candidate">'
                f'<h3>{E(r["molecule"])}</h3>'
                f'<span class="pipeline-pill{" established" if established else ""}">{pill}</span>'
                f'<p><strong>Indication/program:</strong> {E(r["indication"])}</p>'
                +timeline(r["stage"])
                +f'<p><strong>Current catalogued milestone:</strong> {E(r["stage"])}</p>'
                f'<div class="pipeline-scope">{E(r["evidence_scope_notes"])}</div>'
                f'<p class="source"><a href="{E(r["source_url"])}" target="_blank" rel="noopener noreferrer">'
                'View stage evidence or program source</a>'
                f' · <span class="review-date">Stage checked {E(r["status_checked_on"])}</span></p>'
                '</article>'
            )
    return (
        '<section class="pipeline-panel" id="development-pipeline">'
        '<div class="pipeline-head"><div><span class="eyebrow">Research and development</span>'
        '<h2>Therapeutic development pipeline</h2>'
        '<p class="subtitle">Molecules mapped to the most recently documented stage in our curated source set.</p>'
        '</div></div>'
        +content+
        '<p class="pipeline-legend">Stages indicate the reported program milestone, '
        'not a guarantee that preceding stages were successfully completed. '
        'An approved medicine is a treatment benchmark, not necessarily an active new drug program. '
        'Disease-wide programs do not imply demonstrated efficacy against every named species.</p>'
        '</section>'
    )

# Main page: no internal scroll, entire tree visible at the fitted default zoom.
index=DOCS/"index.html"
site=index.read_text(encoding="utf-8")
if 'id="phylogeny"' not in site or 'id="capabilities"' not in site:
    raise RuntimeError("Tree-first homepage not found; run restructure_portal.py first")
site=site.replace("</style>",css+"</style>",1)
# Avoid old JS forcing width >100% by default; explicitly retain zoom-on-demand.
assert 'let current=' in site and "zoom=1" in site
index.write_text(site,encoding="utf-8")

# Organism pages: add return link above the profile, preserve existing bottom return.
updated=0
for r in taxa:
    name=r["taxon"]
    path=PAGES/(slug(name)+".html")
    source=path.read_text(encoding="utf-8")
    if 'id="phylogeny-context"' not in source or 'id="selected-capabilities"' not in source:
        raise RuntimeError(f"Expected highlighted tree and evidence row for {name}")
    opening='<div class="profile-header">'
    if opening not in source:
        raise RuntimeError(f"Missing top profile section: {name}")
    source=source.replace(
        opening,
        '<div style="padding-top:23px"><a class="return-to-tree" href="../index.html#phylogeny">'
        '← Return to organism tree</a></div>'+opening,1
    )
    anchor='<section class="card"><h2>Primary literature and experimental systems</h2>'
    if anchor not in source:
        raise RuntimeError(f"Missing reference section for {name}")
    source=source.replace(anchor,panels(name)+development(name)+anchor,1)
    if "← Return to organism tree" not in source:
        raise RuntimeError(f"Lost bottom return link for {name}")
    source=source.replace("</style>",css+"</style>",1)
    path.write_text(source,encoding="utf-8")
    updated+=1
print(f"Enhanced 1 homepage and {updated} organism profiles. Clinical summaries: {len(clinical)}; pipeline observations: {len(pipeline)}.")
