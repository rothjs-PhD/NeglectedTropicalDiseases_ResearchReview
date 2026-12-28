#!/usr/bin/env python3
"""Build the marker trees and static Atlas exports."""
from marker_panels import render
import csv
from pathlib import Path
from html import escape as esc

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "ntd_taxa.csv"
OUT = ROOT / "outputs"
DOCS = ROOT / "docs"
FIGS = DOCS / "figures"
OUT.mkdir(exist_ok=True)
FIGS.mkdir(parents=True, exist_ok=True)

with DATA.open(newline="", encoding="utf-8") as handle:
    data = [r for r in csv.DictReader(handle) if r["include"].lower() == "yes"]

PANELS = [
    ("Eukaryota", "Eukaryotic pathogens and reference species"),
    ("Bacteria", "Bacterial pathogens and reference species"),
    ("Viruses", "Flavivirus NS5 and unplaced viruses")
]

for panel, title in PANELS:
    svg = render(panel, data)
    (FIGS / f"ntd_{panel.lower()}.svg").write_text(svg, encoding="utf-8")
    try:
        import cairosvg
    except ImportError:
        print("Install cairosvg to generate PNG/PDF: python -m pip install cairosvg")
    else:
        cairosvg.svg2png(bytestring=svg.encode("utf-8"), write_to=str(OUT / f"ntd_{panel.lower()}.png"), scale=1.5)
        cairosvg.svg2pdf(bytestring=svg.encode("utf-8"), write_to=str(OUT / f"ntd_{panel.lower()}.pdf"))


# Scientific evidence is separate from the exploratory ratings in ntd_taxa.csv.
refs_path = ROOT / "data" / "ntd_references.csv"
with refs_path.open(newline="", encoding="utf-8") as handle:
    references = list(csv.DictReader(handle))
known = {r["taxon"] for r in data}
if any(r["taxon"] not in known for r in references):
    raise ValueError("Reference rows contain taxa absent from ntd_taxa.csv")
if any(not r["doi"].startswith("10.") for r in references):
    raise ValueError("All curated publications must supply a DOI")

def slug(taxon):
    return "".join(c.lower() if c.isalnum() else "-" for c in taxon).strip("-")

def u(s):
    return esc(str(s), quote=True)

ref_by_taxon = {}
for r in references:
    ref_by_taxon.setdefault(r["taxon"], []).append(r)

sections = []
for panel, title in PANELS:
    stem = f"ntd_{panel.lower()}"
    file = stem + ".svg"
    title_tag = "Marker-based neighbor joining"
    stem_out = stem
    buttons = (
        f'<a href="figures/{u(file)}">Vector SVG</a> · '
        f'<a href="https://github.com/rothjs-PhD/NeglectedTropicalDiseases_ResearchReview/blob/main/outputs/{stem_out}.png">PNG</a> · '
        f'<a href="https://github.com/rothjs-PhD/NeglectedTropicalDiseases_ResearchReview/blob/main/outputs/{stem_out}.pdf">PDF</a>'
    )
    sections.append(
        f'<section><h2>{u(title)}</h2><p class="note">{u(title_tag)}. '
        'Branch lengths are not evolutionary time.</p>'
        f'<div class="figure"><img src="figures/{u(file)}" alt="{u(title)}"></div>'
        f'<p>{buttons}</p></section>'
    )

cards = []
for r in sorted(data, key=lambda a: a["taxon"].casefold()):
    items = ref_by_taxon.get(r["taxon"], [])
    if items:
        papers = "".join(
            f'<li><strong>{u(e["method"])}</strong>: {u(e["finding"])}. '
            f'<span class="note">Model: {u(e["experimental_model"])}</span>. '
            f'<a href="https://doi.org/{u(e["doi"])}" target="_blank" rel="noopener noreferrer">'
            f'DOI: {u(e["doi"])}</a> ({u(e["year"])}). '
            f'<small>{u(e["evidence_status"])}</small></li>'
            for e in items)
    else:
        papers = '<li class="note">No primary-literature evidence has yet been curated for this organism.</li>'
    cards.append(
        f'<article class="profile" id="profile-{slug(r["taxon"])}" '
        f'data-search="{u(" ".join(r.values()))}" '
        f'data-panel="{u(r["panel"])}" data-status="{u(r["status"])}">'
        f'<h3><em>{u(r["taxon"])}</em></h3>'
        f'<p><strong>{u(r["disease"])}</strong> · {u(r["status"])}</p>'
        f'<dl><dt>Lineage</dt><dd>{u(r["lineage"])}</dd>'
        f'<dt>Group</dt><dd>{u(r["subgroup"])}</dd>'
        f'<dt>Genetic toolkit</dt><dd>{u(r["genetic_tools"])} <span class="note">(provisional rating)</span></dd>'
        f'<dt>Experimental models</dt><dd>{u(r["model_system"])} <span class="note">(provisional rating)</span></dd>'
        f'<dt>Curator note</dt><dd>{u(r["note"] or "Not yet curated")}</dd></dl>'
        f'<h4>Primary literature and methods</h4><ul>{papers}</ul></article>'
    )

rows = []
for r in sorted(data, key=lambda a: (a["panel"], a["taxon"])):
    rows.append(
        f'<tr data-panel="{u(r["panel"])}" data-status="{u(r["status"])}">'
        f'<td>{u(r["panel"])}</td>'
        f'<td><a href="#profile-{slug(r["taxon"])}"><em>{u(r["taxon"])}</em></a></td>'
        f'<td>{u(r["disease"])}</td>'
        f'<td>{u(r["status"])}</td>'
        f'<td>{u(r["genetic_tools"])}</td>'
        f'<td>{u(r["model_system"])}</td>'
        '</tr>'
    )

style = """
:root{font-family:Arial,Helvetica,sans-serif;background:#f8f8f7;color:#202020}
*{box-sizing:border-box}body{max-width:1360px;margin:auto;padding:36px 24px;line-height:1.5}
h1{font-size:2.35rem;letter-spacing:-.035em;margin:0}
h2{font-size:1.35rem}h3{margin-bottom:0}h4{margin-bottom:.25rem}
a{color:#262626;text-underline-offset:3px}a:hover{color:#555}
.note,small{color:#696969}p{max-width:95ch}
section{padding:24px;margin:25px 0;border:1px solid #dedede;background:white;border-radius:6px}
.figure{overflow:auto;max-height:850px;border:1px solid #eee}
.figure img{display:block;min-width:900px;max-width:100%;width:100%}
.controls{display:flex;gap:10px;flex-wrap:wrap;margin-bottom:16px}
input,select{font:inherit;padding:9px 13px;border:1px solid #aaa;border-radius:4px;background:white}
input{min-width:260px;flex:2}select{flex:1;min-width:180px}
.table-container{overflow:auto;max-height:470px;border:1px solid #e1e1e1}
table{border-collapse:collapse;width:100%;font-size:13px}th,td{padding:10px 12px;text-align:left;border-bottom:1px solid #e6e6e6}
th{background:#f0f0ef;position:sticky;top:0;white-space:nowrap}tr:hover{background:#f7f7f6}
.profiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:12px}
.profile{border:1px solid #dedede;padding:20px;background:#fff;border-radius:5px;scroll-margin-top:20px}
.profile:target{outline:3px solid #949494;outline-offset:2px}
dl{display:grid;grid-template-columns:110px 1fr;gap:5px 12px;font-size:13px}
dt{color:#777}dd{margin:0}li{margin-bottom:9px;font-size:13px}
.nav{border-top:1px solid #ddd;padding-top:10px;margin-top:16px}
"""

html = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>NTD Research Atlas — organism profiles and phylogeny</title>
<style>__ATLAS_STYLE__</style></head><body>
<header><h1>NTD Research Atlas</h1>
<p>Phylogenetic context · genetic tools · experimental models · primary literature</p>
<p class="note"><strong>Scientific interpretation:</strong> Trees compare separate 18S, 16S and NS5 alignments.
Unplaced labels have no inferred branch. Exploratory genetic-tool and model-system ratings are provisional.</p>
<div class="nav"><a href="#figures">Phylogenies</a> · <a href="#directory">Species directory</a> ·
<a href="#profiles">Evidence-linked profiles</a> ·
<a href="https://github.com/rothjs-PhD/NeglectedTropicalDiseases_ResearchReview">Source and data</a></div></header>
<div id="figures">__ATLAS_SECTIONS__</div>
<section id="directory"><h2>Organism directory</h2>
<p>Select a scientific name to open its profile. Search or filter the directory and profiles.</p>
<div class="controls">
<input id="search" type="search" placeholder="Search scientific names, disease, methods..." aria-label="Search organisms">
<select id="domain" aria-label="Filter by domain"><option value="">All organism groups</option>
<option>Eukaryota</option><option>Bacteria</option><option>Viruses</option></select>
<select id="status" aria-label="Filter by NTD status"><option value="">All disease statuses</option>
<option>WHO NTD</option><option>Context</option><option>Candidate / context</option></select>
</div>
<p class="note" id="count"></p>
<div class="table-container"><table><thead><tr><th>Domain</th><th>Scientific name</th><th>Disease</th>
<th>Status</th><th>Genetic tools*</th><th>Models*</th></tr></thead><tbody>__ATLAS_ROWS__</tbody></table></div>
<p class="note">*Provisional assessment; the curated DOI-linked studies below are separate, individually documented evidence.</p>
</section><h2 id="profiles">Organism profiles</h2><div class="profiles">__ATLAS_CARDS__</div>
<section><h2>Provenance and limitations</h2>
<p>All displayed organisms derive from <code>data/ntd_taxa.csv</code>.
Primary literature entries derive from <code>data/ntd_references.csv</code> and include DOI links.
Entries without literature are explicitly marked rather than assigned invented references.
Open Tree figure generation, if successful, is recorded by R in <code>outputs/opentree_*.nwk</code>
and accompanying resolution reports. Noma is polymicrobial, while podoconiosis is noninfectious;
neither belongs on a single-organism phylogeny. Snakebite is caused by venom, not infection.</p>
</section>
<script>
const q=document.getElementById("search"),d=document.getElementById("domain"),
s=document.getElementById("status"),c=document.getElementById("count");
const tr=Array.from(document.querySelectorAll("tbody tr"));
const profiles=Array.from(document.querySelectorAll(".profile"));
function filter(){
 const term=q.value.trim().toLowerCase();let shown=0;
 for(const p of profiles){
  const match=(!term||p.textContent.toLowerCase().includes(term))&&
    (!d.value||p.dataset.panel===d.value)&&(!s.value||p.dataset.status===s.value);
  p.hidden=!match;if(match)shown++;
 }
 for(const row of tr){
  const id=row.querySelector("a").getAttribute("href").slice(1);
  row.hidden=document.getElementById(id).hidden;
 }
 c.textContent=shown+" of "+profiles.length+" organisms shown";
}
[q,d,s].forEach(e=>e.addEventListener("input",filter));
filter();
</script></body></html>"""
html = (html.replace("__ATLAS_STYLE__", style)
            .replace("__ATLAS_SECTIONS__", "".join(sections))
            .replace("__ATLAS_ROWS__", "".join(rows))
            .replace("__ATLAS_CARDS__", "".join(cards)))
(DOCS/"index.html").write_text(html, encoding="utf-8")
print(f"Built {len(data)} profiles, {len(references)} DOI-linked studies and 3 figure panels.")
