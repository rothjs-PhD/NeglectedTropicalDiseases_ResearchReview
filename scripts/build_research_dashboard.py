#!/usr/bin/env python3
"""Homepage research-landscape redesign; evidence-preserving and offline.

Run after enrich_publication_matrix.py. Heatmap rows navigate to organism
profiles; no cell opens an unrelated external DOI. Missing metadata is never
recoded as "little known". Diverging palette: orange to purple,
with neutral missing-state hatching and printed values.
"""
import csv,json,re,math
from collections import Counter
from html import escape
from pathlib import Path
from heatmap_matrix import COLUMN_GROUPS, load_genome_assemblies, render_genome_audit, render_matrix
ROOT=Path(__file__).resolve().parents[1]; DOCS=ROOT/"docs"
PAGE=DOCS/"index.html"
def read(path):
 with (ROOT/"data"/path).open(newline="",encoding="utf-8") as f:return list(csv.DictReader(f))
def E(s):return escape(str(s if s is not None else ""),quote=True)
def slug(s):return re.sub(r"[^a-z0-9]+","-",s.lower()).strip("-")
def section(html,identifier):
 """Extract a top-level section by correctly balancing nested section tags."""
 marker='<section class="card" id="'+identifier+'"'
 start=html.index(marker)
 depth=0
 for m in re.finditer(r"<section\b[^>]*>|</section\s*>",html[start:],re.I):
  if m.group().startswith("</"):depth-=1
  else:depth+=1
  if depth==0:return start,start+m.end()
 raise RuntimeError("Unclosed section: "+identifier)
taxa=read("ntd_taxa.csv")
assays=Counter(r["taxon"] for r in read("ntd_assays.csv"))
genomic=Counter(r["taxon"] for r in read("ntd_screening_datasets.csv") if r["screen_type"]!="HTS")
hts=Counter(r["taxon"] for r in read("ntd_screening_datasets.csv") if r["screen_type"]=="HTS")
pipeline=read("ntd_therapeutic_pipeline.csv")
pipeline_count=Counter(r["taxon"] for r in pipeline)
pipeline_active=Counter(r["taxon"] for r in pipeline if r["program_type"]=="Investigational")
researchers=read("ntd_researcher_seeds.csv")
corpus_path=DOCS/"publications/corpus-index.json"
corpus=json.loads(corpus_path.read_text(encoding="utf-8")) if corpus_path.exists() else {}
journal_records=corpus.get("records",[])
journal_counts=Counter(row["y"] for row in journal_records if row["y"])
journal_summary=(f'<p><strong>{len(journal_records):,} publisher-indexed records</strong> · '
 f'{min(journal_counts)}–{max(journal_counts)} (latest year may be partial)</p>'
 if journal_counts else "")

html=PAGE.read_text(encoding="utf-8")
ranges={k:section(html,k) for k in ("capabilities","research-publications","phylogeny")}
matrix=html[slice(*ranges["capabilities"])]
tree=html[slice(*ranges["phylogeny"])]
# Leave the original marker, dataset fields, and class semantics intact for
# existing search and sorting JS. The table remains a real accessible table.
intro = (
 '<div class="heatmap-intro"><h1>NTD Review Heatmap</h1>'
 '<a href="#heatmap-settings">Filter and sort ↓</a></div>'
 '<p class="guide">Select a row for its profile or a heading to sort. '
 '<strong>Bold names</strong> indicate WHO neglected tropical diseases.</p>'
 '<div class="heatmap-legend" role="group" aria-label="Heatmap legend">'
 '<div><span class="swatch orange"></span><div><strong>Lower research coverage</strong><br>or higher burden or neglect</div></div>'
 '<div><span class="swatch purple"></span><div><strong>Higher research coverage</strong><br>or lower burden or neglect</div></div>'
 '<div><span class="swatch missing"></span><div><strong>Missing data (—)</strong><br>Unassessed or unavailable</div></div></div>'
 '<div class="heatmap-jumps" aria-label="Jump to heatmap columns">'
 + "".join(f'<button type="button" data-column-jump="{E(columns[0])}">{E(label)}</button>'
           for label, columns in COLUMN_GROUPS)
 + '<details id="row-picker"><summary>Filter rows</summary><div class="row-tools"><input type="search" id="row-query" placeholder="Organism or disease" aria-label="Filter rows by organism or disease"><button type="button" id="row-all">Select all</button><button type="button" id="row-none">Clear selection</button><button type="button" id="row-show">Show all rows</button></div><div id="row-options" role="group" aria-label="Organisms"></div></details>'
 + '<details id="column-picker"><summary>Choose columns</summary>'
 '<div id="column-options"></div><button type="button" id="show-columns">Show all columns</button></details>'
 '<p id="matrix-count" class="subtitle" aria-live="polite"></p></div>'
)
header_start = matrix.index('<div class="card-header">')
toolbar_start = matrix.index('<div class="toolbar">')
toolbar_end = matrix.index('</div>', toolbar_start) + len('</div>')
matrix = (matrix[:header_start] + intro + matrix[toolbar_start:toolbar_end]
          + matrix[matrix.index('<div class="table-wrap">'):])
genome_assemblies = load_genome_assemblies(ROOT/"data", taxa)
matrix, method_scores, scored_diseases = render_matrix(
 matrix, taxa, ROOT/"data", pipeline_active, assays, genomic + hts, genome_assemblies
)
(DOCS/"genome-assemblies.html").write_text(render_genome_audit(genome_assemblies), encoding="utf-8")
matrix=matrix.replace('<option value="publications">', '<option value="authors">Most first or corresponding authors</option><option value="publications">',1)
# Retain the existing input IDs and live handlers directly below the table.
toolbar_start = matrix.index('<div class="toolbar"><input id="species-search"')
toolbar_end = matrix.index('</div>', toolbar_start) + len('</div>')
settings = (
 '<section class="card" id="heatmap-settings" aria-labelledby="settings-title">'
 '<h2 id="settings-title">Filter and sort organisms</h2>'
 + matrix[toolbar_start:toolbar_end] +
 '<div class="heatmap-filters"><label for="min-method">Documented capabilities ≥ '
 '<output id="min-method-label">0</output></label><input type="range" min="0" max="6" value="0" id="min-method">'
 '<label for="min-pipeline">Pipeline records ≥</label><input id="min-pipeline" type="number" min="0" step="1" value="0">'
 '<label for="heatmap-column-filter">Filter column</label><select id="heatmap-column-filter"><option value="">No column filter</option></select>'
 '<label for="heatmap-value-state">Evidence state</label><select id="heatmap-value-state"><option value="all">Any</option><option value="documented">Documented</option><option value="unassessed">Unassessed</option></select>'
 '<label for="heatmap-value-min">Min</label><input type="number" id="heatmap-value-min" step="any" placeholder="—" style="max-width:78px">'
 '<label for="heatmap-value-max">Max</label><input type="number" id="heatmap-value-max" step="any" placeholder="—" style="max-width:78px">'
 '<label for="research-stage-filter">Research stage</label><select id="research-stage-filter"><option value="">All stages</option>'
 '<option value="active">Investigational programs present</option>'
 '<option value="screen">Public HTS or genetic-screen record present</option>'
 '<option value="assay">Documented biochemical or phenotypic assay</option></select>'
 '<button type="button" id="clear-heatmap-filters">Reset filters</button></div>'
 '<p id="filter-count" aria-live="polite"></p>'
 '<a href="#capabilities">↑ Return to NTD Review Heatmap</a>'
 '<details><summary>How to interpret the data</summary>'
 '<p>Compare colors within each column. Milestones count programs at each reported stage. Burden and R&amp;D funding use 2023 disease estimates. '
 '<a href="heatmap-methods.html">Sources and comparisons</a></p>'
 '<p>Genome assembly reflects the best documented reference for a representative isolate. '
 '<a href="genome-assemblies.html">Assembly evidence and research gaps</a></p></details></section>'
)
matrix = matrix[:toolbar_start] + matrix[toolbar_end:]
dashboard=( '<section class="card" id="research-publications">'
 '<div class="card-header"><div><span class="eyebrow">Research landscape · 2000–present</span>'
 '<h2>NTD Research Review</h2>'
 '<p>Measured research activity, investigators, and therapeutic progress. Explore the full source-linked data by organism.</p>'
 '</div><a href="publications/landscape.html">PLOS NTD analysis ↗</a></div>'
 '<div class="research-summary" id="research-summary-stats">'
 '<div><strong>'+str(len(taxa))+'</strong><span>Organisms in Atlas</span></div>'
 '<div><strong>'+str(sum(assays.values()))+'</strong><span>Curated assay examples</span></div>'
 '<div><strong>'+str(len(pipeline))+'</strong><span>Organism–drug associations</span></div>'
 '<div><strong>'+str(len(researchers))+'</strong><span>Featured investigators</span></div></div>'
 '<div class="review-layout">'
 '<div class="review-block"><h3>Publication landscape</h3><p class="tree-note">Annual counts from the PLOS NTD publisher census.</p>'+journal_summary+
 '<div class="review-mini-chart" id="home-publications-chart" role="img" aria-label="Annual published NTD journal counts"></div>'
 '<a href="publications/landscape.html">Compare organisms, study types, and institutions →</a></div>'
 '<div class="review-block"><h3>Therapeutic development</h3>'
 '<p class="tree-note">Source-linked programs by organism. Research leads and established therapies are not equivalent to active clinical trials.</p>'
 '<div class="review-drug-bars" id="home-pipeline-bars"></div>'
 '<p class="tree-note">Click an organism name to inspect molecules, phases and resistance evidence.</p></div>'
 '</div>'
 '<div class="review-block"><h3>NTD researchers — research history and contributions</h3>'
 '<p class="tree-note">The journal ranking covers the top 25 positions and ties. The featured therapeutic investigators below have curated research histories.</p>'
 '<div class="featured-people">'+''.join(
 '<a href="researchers/'+E(p["slug"])+'.html"><strong>'+E(p["name"])+'</strong><small>'+E(p["institution"])+'</small></a>'
 for p in researchers)+'</div>'
 '<a href="researchers/index.html#plos-ranked">Explore the top 25 journal authors and cutoff ties →</a></div>'
 '<div class="review-block" id="opportunity-landscape"><h3>Research neglect and scientific opportunity</h3>'
 '<p class="tree-note">This scatterplot compares <strong>experimental research readiness</strong> with <strong>curated therapeutic program activity</strong>. Use the heatmap for the burden-adjusted comparison.</p>'
 '<div class="opportunity-controls"><label for="opp-category">Organism group</label><select id="opp-category">'
 '<option value="">All groups</option><option>Eukaryota</option><option>Bacteria</option><option>Viruses</option></select>'
 '<label><input id="opp-label" type="checkbox"> Show labels</label></div>'
 '<div id="opportunity-plot"></div><p id="opportunity-detail" class="tree-note" aria-live="polite">'
 'Each point links to the organism evidence profile; point size indicates number of curated screening datasets.</p>'
 f'<p class="tree-note">The heatmap reports a 2023 neglect index for {scored_diseases} comparable disease categories. '
 'See <a href="heatmap-methods.html">the index methods and source coverage</a>.</p></div>'
 '</section>')
# Dashboard plotting dataset uses actual existing curated evidence inventory.
pub_years=[{"year":year,"count":count} for year,count in sorted(journal_counts.items())]
plot_data=[{"taxon":r["taxon"],"slug":slug(r["taxon"]),"group":r["panel"],
 "methods":0, # filled below from original data-score attributes in matrix
 "assays":assays[r["taxon"]],"screen":genomic[r["taxon"]]+hts[r["taxon"]],
 "pipeline":pipeline_count[r["taxon"]],"active":pipeline_active[r["taxon"]],
 "disease":r["disease"]} for r in taxa]
for d in plot_data:
 d["methods"]=method_scores[d["taxon"]]
js_data=json.dumps({"organisms":plot_data,"annual":pub_years},ensure_ascii=False).replace("</","<\\/")
# New app-scoped styles avoid changing organism pages or other layouts.
css=r"""
#capabilities .matrix{width:max-content;min-width:100%}
#capabilities .matrix :is(th,td){padding-inline:.4rem}
#capabilities .matrix tbody tr{cursor:pointer}
#capabilities .matrix :is(.heatmap-columns,tbody tr) th:first-child{position:sticky;left:0;background:#fafafb;z-index:2;min-width:11.75rem}
#capabilities .matrix tbody th:first-child{max-width:13rem}
#capabilities .matrix thead{position:sticky;top:0;z-index:3}
#capabilities .matrix thead th{position:relative;top:auto;z-index:auto;vertical-align:bottom;text-align:left}
#capabilities .matrix .heatmap-columns th:first-child{background:#eef0f2}
#capabilities .matrix .heatmap-groups > *{background:#eef0f2;color:#41474f;text-align:center;padding-block:.45rem}
#capabilities .matrix th:has(.angled-heading){height:9.5rem;min-width:2.2rem}
#capabilities .matrix td.method{min-width:2.2rem}
#capabilities .matrix td.funding-coverage{width:5rem;white-space:normal}
#capabilities .matrix .angled-heading{
 position:absolute;left:50%;bottom:.8rem;z-index:1;text-align:left;
 width:max-content;max-width:9rem;line-height:1.15;
 transform:translateY(50%) rotate(-90deg);transform-origin:left center
}
#capabilities .matrix th:has(.angled-heading)::after{position:absolute;right:.2rem;bottom:.15rem}
#capabilities .matrix td small{display:block;font-size:.68rem;opacity:.85}
#capabilities .matrix th[data-green="lower"]{background:#fff0da}
#capabilities .matrix td[data-value]{text-align:right}
#capabilities .matrix td.genome-assembly{text-align:center;white-space:nowrap}
#capabilities .matrix td.genome-assembly[data-value="0"]{background:#b35806;color:#fff}
#capabilities .matrix td.genome-assembly[data-value="1"]{background:#fee0b6}
#capabilities .matrix td.genome-assembly[data-value="2"]{background:#d8daeb}
#capabilities .matrix td.genome-assembly[data-value="3"]{background:#542788;color:#fff}
#capabilities .matrix .heatmap-groups th + th,
#capabilities .matrix :is(.heatmap-columns,tbody tr) > :is(:nth-child(12),:nth-child(26)){border-left:1px solid #dfe1e5}
.heatmap-jumps{display:flex;gap:8px;flex-wrap:wrap;margin:.7rem 0}
.heatmap-jumps button{background:#f2f3f5;color:#41474f;border:1px solid #cdd0d5;border-radius:6px;padding:.4rem .65rem;cursor:pointer}
#capabilities .matrix tbody tr:hover td,#capabilities .matrix tbody tr:hover th{outline:1px solid #41474f;outline-offset:-1px}
#capabilities .matrix tbody tr:focus-visible{outline:3px solid #163f78;outline-offset:-3px}
#capabilities .matrix tbody tr a{pointer-events:none;text-decoration:none;color:inherit}
#capabilities .matrix tbody th a{font-weight:400}
#capabilities .matrix tbody .who-ntd{font-weight:700}
#capabilities .matrix tbody td.evidence-level.high{background:#542788;color:#fff;font-weight:800}
#capabilities .matrix tbody td.evidence-missing{background:repeating-linear-gradient(135deg,#f2f3f5,#f2f3f5 5px,#e8eaed 5px,#e8eaed 10px);color:#4b515a}
#capabilities .matrix tbody td[data-evidence]{font-variant-numeric:tabular-nums}
#capabilities .matrix tbody td.evidence-level.high a{color:inherit}
.atlas-overview{font-size:18px;line-height:1.55;margin:20px 0;color:#41474f}
#capabilities .table-wrap{position:relative;contain:paint;max-height:none}
#capabilities .matrix td.method.reviewed{font-size:11px;padding-inline:3px}
#capabilities .matrix [hidden]{display:none!important}
#capabilities .matrix thead{background:#f2f3f5;will-change:transform}
#capabilities .matrix .heatmap-groups th{overflow-wrap:anywhere}
#row-picker summary{cursor:pointer;padding:.4rem .65rem;font-weight:650;border-radius:6px;border:1px solid #cdd0d5}
#row-picker[open]{flex-basis:100%;grid-column:1/-1;min-width:0}
.row-tools{display:flex;flex-wrap:wrap;gap:.5rem;margin:.75rem 0}
#row-query{min-width:0;flex:1 1 14rem;padding:.5rem;border:1px solid #adb3bf;border-radius:6px;font:inherit}
#row-options{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(235px,100%),1fr));max-height:15rem;overflow:auto;gap:.35rem .75rem}
#row-options label{display:flex;align-items:center;gap:.45rem;padding:.3rem;cursor:pointer}
#row-options label[hidden],#capabilities .matrix tbody tr[hidden]{display:none}
#row-options input{accent-color:#623d81;width:1rem;height:1rem;flex:none}
#row-options label:hover{background:#f2e9fc}
#capabilities .matrix th:has(.angled-heading){min-width:2.45rem}
#capabilities .matrix .angled-heading{white-space:normal;overflow-wrap:normal;font-size:.81rem;max-width:9rem}

#column-picker summary{cursor:pointer;padding:.4rem .65rem;font-weight:650;border-radius:6px;border:1px solid #cdd0d5}
#column-picker[open]{flex-basis:100%}
#column-options{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(245px,100%),1fr));gap:12px;margin:12px 0}
#column-options fieldset{border:1px solid var(--edge);border-radius:8px;min-width:0}
#column-options legend{font-weight:700}
#column-options label{display:flex;align-items:baseline;gap:8px;font-size:15px;padding:3px}
#column-options input{accent-color:#41474f;flex:none;width:16px;height:16px}
#column-options label:hover{background:var(--soft)}
.heatmap-jumps button:disabled{opacity:.5;cursor:default}
body{font-size:17px}
.topbar{position:sticky;top:0;z-index:50;box-shadow:0 2px 8px #24272b0a}
.topbar-inner{padding-block:14px}
.brand{font-size:21px}
.topbar nav{font-size:16px}
html{scroll-padding-top:var(--header-space,90px)}
.heatmap-intro{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:10px}
.heatmap-intro h1{font-size:clamp(1.8rem,3vw,2.6rem);margin:0;letter-spacing:-.035em}
.heatmap-intro a,#clear-heatmap-filters{background:#41474f;color:white;padding:9px 16px;border-radius:7px;text-decoration:none;font-weight:650}
.heatmap-intro a:hover,#clear-heatmap-filters:hover{background:#24272b}
.guide{font-size:18px;margin:12px 0}
.heatmap-legend{display:flex;flex-wrap:wrap;gap:14px;background:#f6f7f8;border-radius:9px;padding:16px;font-size:17px;line-height:1.35;color:#41474f}
.heatmap-legend>div{display:flex;align-items:center;gap:13px;flex:1 1 265px}
.swatch{flex:none;width:44px;height:38px;border-radius:5px;border:1px solid #cdd0d5}
#matrix-count{margin:auto 0 auto auto;font-size:16px;font-weight:650}
#capabilities .matrix{font-size:15px}
#capabilities .matrix thead th{font-size:14px}
#capabilities .matrix th:has(.angled-heading){height:10.5rem}
#capabilities .matrix tbody small{font-size:13px}
.card-header p,.tree-note,#heatmap-settings label,.research-summary div span{font-size:16px}
#heatmap-settings details{margin-top:16px;border-top:1px solid var(--edge);padding-top:14px}
#heatmap-settings summary{cursor:pointer;font-weight:650}
#heatmap-settings .toolbar>*{flex:1 1 245px}
#heatmap-settings .heatmap-filters{display:grid;grid-template-columns:auto minmax(0,1fr) auto minmax(0,1fr)}
#heatmap-settings .heatmap-filters input{width:100%}
@media(max-width:980px){
 .topbar-inner{gap:6px;padding-block:8px}
 .topbar nav{width:100%;overflow-x:auto;flex-wrap:nowrap;white-space:nowrap;padding:4px 0}
 #heatmap-settings .heatmap-filters{grid-template-columns:1fr}
 #heatmap-settings label{margin-bottom:-8px}
}
@media(max-width:600px){
 .topbar nav{flex-wrap:wrap;gap:4px 14px;font-size:14px;justify-content:space-between}
 #capabilities .heatmap-jumps{display:grid;grid-template-columns:1fr 1fr}
 .heatmap-jumps button:last-of-type{grid-column:1/-1}
 .heatmap-legend{padding:12px;font-size:16px;gap:10px}
 .guide{font-size:16px}
 #capabilities .matrix :is(.heatmap-columns,tbody tr) th:first-child{min-width:8rem;max-width:8rem;overflow-wrap:anywhere}
 #matrix-count{margin:4px 0;grid-column:1/-1}
 .heatmap-jumps button{font-size:15px}
}
.swatch.orange{background:#b35806}.swatch.midpoint{background:#f7f7f7}.swatch.purple{background:#542788}
.swatch.missing{background:repeating-linear-gradient(135deg,#f2f3f5,#f2f3f5 4px,#dfe1e5 4px,#dfe1e5 8px)}
#heatmap-settings :is(input,select,button){max-width:100%;min-width:0}
.heatmap-filters{display:flex;flex-wrap:wrap;align-items:center;gap:12px;background:#f6f7f8;padding:12px;border-radius:8px;margin:12px 0}
.heatmap-filters label{font-size:12px;font-weight:650}
#capabilities .matrix thead th[role=button]{cursor:pointer}
#capabilities .matrix thead th[aria-sort=ascending]::after{content:' ▲';color:#41474f}
#capabilities .matrix thead th[aria-sort=descending]::after{content:' ▼';color:#41474f}.heatmap-filters input[type=number]{max-width:66px}
.review-layout{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}
.review-block{padding:19px;border:1px solid var(--edge);border-radius:11px;margin:15px 0;background:#fafafb}
.review-block h3{font-size:18px;margin:3px 0 8px}
.research-summary{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px}
.research-summary>div{padding:16px;background:#f6f7f8;border-radius:9px}
.research-summary strong{font-size:29px;display:block;color:#41474f}
.research-summary span{font-size:11px;color:#4b515a}
.featured-people{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:9px;margin:15px 0}
.featured-people a{display:block;border:1px solid #dfe1e5;border-radius:8px;padding:13px;background:white;text-decoration:none}
.featured-people small{display:block;color:#585f68;font-size:11px}
.review-mini-chart svg{width:100%;height:auto}
.review-drug-bars .barline{display:grid;grid-template-columns:140px 1fr 34px;align-items:center;gap:8px;margin:9px 0;font-size:12px}
.review-drug-bars .bartrack{height:11px;background:#e8eaed;border-radius:5px}
.review-drug-bars .barfill{height:100%;background:#585f68;border-radius:5px}
#opportunity-plot{overflow-x:auto}
#opportunity-plot svg{width:100%;min-width:420px;max-height:500px}
#opportunity-plot circle{cursor:pointer;stroke:#363b41;stroke-width:1.5;fill:#585f68;fill-opacity:.68}
#opportunity-plot circle:hover,#opportunity-plot circle:focus{stroke:#9d2578;stroke-width:3;fill:#bd77a5}
.opportunity-controls{display:flex;gap:15px;align-items:center;margin:12px 0}
@media(max-width:850px){.review-layout{grid-template-columns:1fr}.featured-people{grid-template-columns:repeat(2,minmax(0,1fr))}.research-summary{grid-template-columns:repeat(2,minmax(0,1fr))}}
"""
# A self-contained add-on script that runs AFTER the preexisting matrix sorting
# listener. Capture-phase row navigation prevents nested external DOI click from
# conflicting with requested row-level navigation. Filters compose on redraw.
js=r"""
(()=> {
const D=JSON.parse(document.getElementById('ntd-home-data').textContent);
const table=document.getElementById('matrix'),tbody=table.tBodies[0];
const header=document.querySelector('.topbar');
new ResizeObserver(()=>document.documentElement.style.setProperty('--header-space',(header.offsetHeight+10)+'px')).observe(header);
const search=document.getElementById('species-search'),group=document.getElementById('group-filter');
const sort=document.getElementById('sort-matrix'),counter=document.getElementById('matrix-count');
const method=document.getElementById('min-method'),pl=document.getElementById('min-method-label');
const minPipeline=document.getElementById('min-pipeline'),stage=document.getElementById('research-stage-filter');
const rows=[...tbody.rows];
const rowQuery=document.getElementById('row-query'), rowOptions=document.getElementById('row-options');
const rowChecks=new Map();
for(const row of [...rows].sort((a,b)=>a.dataset.name.localeCompare(b.dataset.name))){
 const label=document.createElement('label'),box=document.createElement('input');
 box.type='checkbox';box.checked=true;
 label.append(box,row.cells[0].querySelector('a').textContent.trim());
 rowOptions.append(label);
 rowChecks.set(row,{box,label,text:row.cells[0].textContent.toLowerCase()});
 box.addEventListener('change',update);
}
function resetRows(){
 rowQuery.value='';
 for(const item of rowChecks.values()){item.box.checked=true;item.label.hidden=false}
}
rowQuery.addEventListener('input',update);
for(const id of ['row-all','row-none','row-show']){
 document.getElementById(id).addEventListener('click',()=>{
  if(id==='row-show')resetRows();
  else for(const item of rowChecks.values())if(!item.label.hidden)item.box.checked=id==='row-all';
  update();
 });
}

const colFilter=document.getElementById('heatmap-column-filter'),
 stateFilter=document.getElementById('heatmap-value-state'),
 lowFilter=document.getElementById('heatmap-value-min'),
 highFilter=document.getElementById('heatmap-value-max');
const headings=[...table.querySelector('.heatmap-columns').cells];
// Keep headings in view while the page scrolls, including during horizontal pans.
const wrap=table.closest('.table-wrap'), head=table.tHead;
function pinHead(){
 const top=header.getBoundingClientRect().bottom-table.getBoundingClientRect().top;
 const offset=Math.max(0,Math.min(top,table.offsetHeight-head.offsetHeight));
 head.style.transform='translateY('+offset+'px)';
}
window.addEventListener('scroll',pinHead,{passive:true});
new ResizeObserver(pinHead).observe(table);
new ResizeObserver(pinHead).observe(header);
new ResizeObserver(pinHead).observe(document.querySelector("#capabilities"));
const jumps=[...document.querySelectorAll('[data-column-jump]')];
const options=document.getElementById('column-options');
const checks=[];
let start=0;
const groups=[...head.rows[0].cells].map((cell,k)=>{
 const first=start;
 start+=cell.colSpan;
 const fields=document.createElement('fieldset');
 const legend=document.createElement('legend');
 legend.textContent=cell.textContent||'Organism details';
 fields.append(legend);
 options.append(fields);
 for(let i=Math.max(first,1);i<start;i++){
  const label=document.createElement('label'),box=document.createElement('input');
  box.type='checkbox';box.checked=true;
  label.append(box,headings[i].textContent.trim());
  fields.append(label);
  checks[i]=box;
 }
 return {cell,cols:table.querySelectorAll('colgroup')[k],first,end:start,jump:jumps[k-1]};
});
function applyColumns(){
 for(const {cell,cols,first,end,jump} of groups){
  const visible=[];
  for(let i=first;i<end;i++){
   const hide=i>0&&!checks[i].checked;
   headings[i].hidden=hide;
   for(const row of rows)row.cells[i].hidden=hide;
   if(!hide)visible.push(i);
  }
  cell.hidden=cols.hidden=!visible.length;
  cell.colSpan=cols.span=visible.length||1;
  if(jump){
   jump.disabled=!visible.length;
   jump.dataset.columnJump=visible.length?headings[visible[0]].textContent.trim():'';
  }
 }
 pinHead();
}
options.addEventListener('change',applyColumns);
document.getElementById('show-columns').addEventListener('click',()=>{
 checks.forEach(box=>box.checked=true);
 applyColumns();
});
let headerSort=null;
function cellObservation(row,col){
 const cell=row.cells[col];if(!cell)return null;
 if(cell.classList.contains('method')){
  return cell.classList.contains('yes')?1:null;
 }
 if(cell.dataset.value!==undefined)return Number(cell.dataset.value);
 const v=cell.textContent.trim();
 if(!v||v==='—'||v==='N/A')return null;
 const n=Number(v.replace(/[,/$]/g,'').split('/')[0]);
 return Number.isFinite(n)?n:null;
}
headings.forEach((h,i)=>{
 if(i>0){
  const option=document.createElement('option');option.value=String(i);
  option.textContent=h.textContent.trim();colFilter.appendChild(option);
 }
 h.tabIndex=0;h.setAttribute('role','button');
 h.title=(h.title?h.title+' · ':'')+'Click to sort ascending/descending';
 function activate(){
  headerSort={index:i,ascending:headerSort?.index===i?!headerSort.ascending:false};
  headings.forEach(el=>el.setAttribute('aria-sort','none'));
  h.setAttribute('aria-sort',headerSort.ascending?'ascending':'descending');
  update();
 }
 h.addEventListener('click',activate);
 h.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();activate()}});
});
function openRow(row){if(row?.dataset.href)window.location.href=row.querySelector("th a[href]")?.href || row.dataset.href}
tbody.addEventListener('click',e=>{const row=e.target.closest('tr[data-href]');if(!row)return;
 e.preventDefault();e.stopImmediatePropagation();openRow(row)},true);
tbody.addEventListener('keydown',e=>{
 if((e.key==='Enter'||e.key===' ')&&e.target.closest('tr[data-href]')){
  e.preventDefault();openRow(e.target.closest('tr[data-href]'))
 }});
sort.addEventListener('change',()=>{headerSort=null;headings.forEach(h=>h.setAttribute('aria-sort','none'))});
function update(){
 pl.value=method.value;
 const term=search.value.toLowerCase().trim(),g=group.value;
 const minM=Number(method.value),minP=Number(minPipeline.value||0),special=stage.value;
 // Existing sorter reorders DOM but its filtering is replaced here, so both
 // numeric and categorical filters compose reliably.
 const sorted=[...rows].sort((a,b)=>{
  const attr=sort.value,an=a.dataset.name||'',bn=b.dataset.name||'';
  if(headerSort){
   const i=headerSort.index;
   if(i===0)return (headerSort.ascending?1:-1)*an.localeCompare(bn);
   if(i===1)return (headerSort.ascending?1:-1)*(a.dataset.group||'').localeCompare(b.dataset.group||'')||an.localeCompare(bn);
   const av=cellObservation(a,i),bv=cellObservation(b,i);
   if(av===null)return bv===null?an.localeCompare(bn):1;
   if(bv===null)return -1;
   return (headerSort.ascending?1:-1)*(av-bv)||an.localeCompare(bn);
  }
  if(attr==='group')return (a.dataset.group||'').localeCompare(b.dataset.group||'')||an.localeCompare(bn);
  if(attr==='name')return an.localeCompare(bn);
  const key=attr==='score'?'score':attr==='papers'?'papers':attr;
  const av=a.dataset[key],bv=b.dataset[key];
  const fallback=attr==='neglect'?Number(b.dataset.burden||0)-Number(a.dataset.burden||0):0;
  if(av===''||av===undefined)return bv===''||bv===undefined?fallback||an.localeCompare(bn):1;
  if(bv===''||bv===undefined)return -1;
  return Number(bv)-Number(av)||fallback||an.localeCompare(bn);
 });
 let shown=0;
 for(const r of sorted){
  const item=rowChecks.get(r);
  item.label.hidden=!item.text.includes(rowQuery.value.trim().toLowerCase());
  const ok=item.box.checked&&!item.label.hidden&&(!term||r.textContent.toLowerCase().includes(term))&&(!g||r.dataset.group===g)
   &&Number(r.dataset.score)>=minM&&Number(r.dataset.pipeline)>=minP
   &&(!special||(special==='active'&&r.dataset.hasActive==='1')
   ||(special==='screen'&&r.dataset.hasScreen==='1')
   ||(special==='assay'&&r.dataset.hasAssay==='1'))
   &&(!colFilter.value||(()=>{
      const v=cellObservation(r,Number(colFilter.value));
      const mode=stateFilter.value;
      if(mode==='documented'&&v===null)return false;
      if(mode==='unassessed'&&v!==null)return false;
      if(v!==null&&lowFilter.value!==''&&v<Number(lowFilter.value))return false;
      if(v!==null&&highFilter.value!==''&&v>Number(highFilter.value))return false;
      return true;
   })());
  r.hidden=!ok;tbody.appendChild(r);if(ok)shown++;
 }
 counter.textContent=shown+' of '+rows.length+' organisms';
 document.getElementById('filter-count').textContent=counter.textContent;
}
for(const input of [search,group,sort,method,minPipeline,stage,colFilter,stateFilter,lowFilter,highFilter]){
 input.addEventListener('input',update);input.addEventListener('change',update)
}
document.getElementById('clear-heatmap-filters').addEventListener('click',()=>{
 resetRows();search.value='';group.value='';sort.value='neglect';method.value='0';minPipeline.value='0';stage.value='';
 colFilter.value='';stateFilter.value='all';lowFilter.value='';highFilter.value='';headerSort=null;
 headings.forEach(h=>h.setAttribute('aria-sort','none'));update();
});
const stops=['#b35806','#f1a340','#fee0b6','#f7f7f7','#d8daeb','#998ec3','#542788'];
function rgb(hex){return [1,3,5].map(i=>parseInt(hex.slice(i,i+2),16))}
function color(t){
 const last=stops.length-1,n=Math.max(0,Math.min(last,t*last)),i=Math.min(last-1,Math.floor(n)),f=n-i;
 return '#'+rgb(stops[i]).map((v,j)=>Math.round(v*(1-f)+rgb(stops[i+1])[j]*f).toString(16).padStart(2,'0')).join('');
}
for(const [index, heading] of headings.entries()){
 if(!heading.dataset.scale)continue;
 const observations=rows.map(r=>cellObservation(r,index));
 const valid=observations.filter(Number.isFinite);
 const measure=heading.dataset.scale==='log'?Math.log1p:(value=>value);
 const max=measure(Math.max(0,...valid));
 rows.forEach((r,i)=>{
  const td=r.cells[index],v=observations[i];
  if(!Number.isFinite(v)){td.classList.add('evidence-missing');return}
  const normalized=max===0?0:measure(v)/max;
  const rank=heading.dataset.green==='lower'?1-normalized:normalized;
  const fill=color(rank);
  const [red,green,blue]=rgb(fill).map(c=>c/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4);
  const luminance=.2126*red+.7152*green+.0722*blue;
  td.style.background=fill;
  td.style.color=luminance>.179?'#000':'#fff';
 });
}
for(const button of document.querySelectorAll('[data-column-jump]')){
 button.addEventListener('click',()=>{
  const heading=headings.find(cell=>cell.textContent.trim()===button.dataset.columnJump);
  const scroller=table.closest('.table-wrap');
  if(heading&&scroller){
   const offset=heading.getBoundingClientRect().left-scroller.getBoundingClientRect().left;
   scroller.scrollLeft=Math.max(0,scroller.scrollLeft+offset-headings[0].offsetWidth);
  }
 });
}
sort.value='neglect';
const ann=D.annual||[];
const pub=document.getElementById('home-publications-chart');
if(ann.length){
 const arr=[...ann].sort((a,b)=>a.year-b.year),max=Math.max(1,...arr.map(x=>x.count));
 const path=arr.map((v,i)=>(i?'L':'M')+(36+i/Math.max(arr.length-1,1)*520).toFixed(1)+','+(145-v.count/max*125).toFixed(1)).join(' ');
 pub.innerHTML='<svg viewBox="0 0 585 170" role="img" aria-label="Indexed PLOS NTD annual article counts"><path d="M36 10V145H568" fill="none" stroke="#9ca1a8"/><path d="'+path+'" fill="none" stroke="#4b515a" stroke-width="3"/><text x="38" y="163" font-size="11">'+arr[0].year+'</text><text x="535" y="163" font-size="11">'+arr[arr.length-1].year+'</text></svg>'
}else pub.innerHTML='<p class="tree-note">Publication snapshot not yet collected. No counts inferred.</p>';
const bars=document.getElementById('home-pipeline-bars');
const top=[...D.organisms].filter(x=>x.pipeline).sort((a,b)=>b.pipeline-a.pipeline).slice(0,6),maximum=Math.max(1,...top.map(x=>x.pipeline));
bars.innerHTML=top.map(x=>'<div class="barline"><a href="organisms/'+x.slug+'.html">'+x.taxon+'</a><div class="bartrack"><div class="barfill" style="width:'+100*x.pipeline/maximum+'%"></div></div><strong>'+x.pipeline+'</strong></div>').join('');
const plot=document.getElementById('opportunity-plot'),detail=document.getElementById('opportunity-detail');
function draw(){
 const group=document.getElementById('opp-category').value,labels=document.getElementById('opp-label').checked;
 const records=D.organisms.filter(x=>!group||x.group===group);
 // x is measured evidence readiness (different metrics are shown explicitly,
 // not weighted into a validated research quality or neglect score).
 const maxX=Math.max(1,...D.organisms.map(x=>x.methods+x.assays+x.screen));
 const maxY=Math.max(1,...D.organisms.map(x=>x.active));
 const X=x=>62+750*(x.methods+x.assays+x.screen)/maxX;
 const Y=x=>370-310*x.active/maxY;
 const lines='<path d="M62 20V370H830" fill="none" stroke="#585f68"/>'+
  '<text x="450" y="431" text-anchor="middle" font-size="16">Documented capabilities + assay + screening records →</text>'+
  '<text transform="translate(17 202) rotate(-90)" text-anchor="middle" font-size="16">Investigational organism–drug records →</text>';
 const nodes=records.map(x=>'<g><a href="organisms/'+x.slug+'.html" aria-label="Open '+x.taxon+' profile">'+
  '<circle cx="'+X(x)+'" cy="'+Y(x)+'" r="'+(6+Math.min(8,x.screen*2))+'"><title>'+x.taxon+': '+x.methods+' methods, '+x.assays+' assays, '+x.screen+' screening datasets, '+x.active+' investigational associations</title></circle>'+
  (labels?'<text x="'+(X(x)+12)+'" y="'+(Y(x)-9)+'" font-size="11" fill="#41474f">'+x.taxon+'</text>':'')+
  '</a></g>').join('');
 plot.innerHTML='<svg viewBox="0 0 900 455" role="img" aria-label="Evidence readiness versus investigational program associations">'+lines+nodes+'</svg>';
 detail.textContent='Showing '+records.length+' organisms. Both axes are documented inventory counts; this is NOT a burden-adjusted neglect score.';
}
document.getElementById('opp-category').addEventListener('change',draw);
document.getElementById('opp-label').addEventListener('change',draw);
draw();update();
})();
"""
# Existing independently bound old matrix handler also listens and can still
# toggle visibility when dispatched; our own listeners are attached last so
# their final state wins.
header_end=html.index('</style>')
html=html[:header_end]+css+html[header_end:]
# Re-detect section offsets following CSS injection.
ranges={k:section(html,k) for k in ("capabilities","research-publications","phylogeny")}
# Rewrite in a single pass, preserve all other page content (including original directory).
sections=[(ranges[k][0],ranges[k][1],k) for k in ranges]
start=min(x[0] for x in sections);end=max(x[1] for x in sections)
# Original three panels are consecutive in the current builder.
between=html[start:end]
for k in ranges:
 original=html[slice(*ranges[k])]
 between=between.replace(original,"",1)
if between.strip():raise RuntimeError("Unexpected content between dashboard feature panels")
overview = (
 '<p class="atlas-overview">The NTD Research Atlas compares experimental tools, drug development and research coverage across neglected tropical diseases and related infections. '
 'Explore the <a href="#phylogeny">organism tree</a> to find related species or the <a href="#research-publications">research review</a> to discover studies and investigators.</p>'
)
reordered=overview+matrix+settings+tree+dashboard
html=html[:start]+reordered+html[end:]
script='<script type="application/json" id="ntd-home-data">'+js_data+'</script><script>'+js+'</script>'
navigation = (
 '<nav aria-label="Main"><a href="#capabilities">NTD Review Heatmap</a>'
 '<a href="#phylogeny">Organism tree</a>'
 '<a href="#research-publications">Research review</a>'
 '<a href="researchers/index.html">Researchers</a>'
 '<a href="#directory">Directory</a>'
 '<a href="resources.html">Resources</a></nav>'
)
html = html[:html.index('<nav>')] + navigation + html[html.index('</nav>')+6:]
html=html.replace('</main>',script+'</main>',1)
PAGE.write_text(html,encoding="utf-8")
print("Reordered homepage heatmap → filters → interactive tree → research review.")
