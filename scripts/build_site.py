#!/usr/bin/env python3
"""Rebuild the viewable NTD taxonomy atlas from the versioned CSV.

This is a curated taxonomy diagram, NOT an Open Tree or sequence-based
phylogeny. True tree reconstruction remains in NTD_ggtree.Rmd.
"""
import csv
from collections import OrderedDict
from pathlib import Path
from html import escape as esc
import xml.sax.saxutils as xml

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
    ("Viruses", "Viral families and genome classes — classification only")
]

def tree_svg(panel, title):
    subset = [r for r in data if r["panel"] == panel]
    groups = OrderedDict()
    for r in subset:
        groups.setdefault(r["lineage"], OrderedDict()).setdefault(r["subgroup"], []).append(r)
    # Group by lineage and subgroup; branch junctions mark categorical containment.
    # Vertical ordering is alphabetical, not inferred evolutionary distance.
    for lineage in list(groups):
        inner = groups[lineage]
        groups[lineage] = OrderedDict(
            (k, sorted(v, key=lambda a: a["taxon"].lower()))
            for k, v in sorted(inner.items()))
    groups = OrderedDict(sorted(groups.items()))
    ordered = [(lineage, subgroup, row)
               for lineage, subgroups in groups.items()
               for subgroup, rows in subgroups.items()
               for row in rows]
    step = 34
    top = 115
    height = top + step * len(ordered) + 100
    width = 1600
    def t(x, y, s, size=17, weight="normal", fill="#1b1b1b"):
        return (f'<text x="{x}" y="{y}" font-family="Arial, Helvetica, sans-serif" '
                f'font-size="{size}" font-weight="{weight}" fill="{fill}">'
                f'{xml.escape(str(s))}</text>')
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="{xml.escape(title)}">',
        '<rect width="100%" height="100%" fill="white"/>',
        t(44, 45, title, 25, "bold"),
        t(44, 73, "Solid circle: WHO NTD   Open circle: comparison   Triangle: proposed / outside WHO NTD", 13, fill="#666"),
        t(385, 103, "ORGANISM / SCIENTIFIC NAME", 12, "bold"),
        t(1060, 103, "DISEASE / CONTEXT", 12, "bold"),
        '<line x1="35" y1="108" x2="1550" y2="108" stroke="#b0b0b0"/>',
    ]
    y_of = {}
    for i, (lineage, subgroup, r) in enumerate(ordered):
        y = top + i * step + 10
        y_of[r["taxon"]] = y
        svg.append(f'<line x1="270" y1="{y}" x2="364" y2="{y}" stroke="#777" stroke-width="1.3"/>')
        stat = r["status"]
        if stat == "WHO NTD":
            mark = f'<circle cx="375" cy="{y}" r="5.5" fill="#222"/>'
        elif stat == "Context":
            mark = f'<circle cx="375" cy="{y}" r="5.5" fill="white" stroke="#999" stroke-width="1.5"/>'
        else:
            mark = f'<path d="M375 {y-6} L381 {y+5} L369 {y+5} Z" fill="white" stroke="#777" stroke-width="1.5"/>'
        svg.append(mark)
        svg.append(t(391, y+5, r["taxon"], 19, "bold" if stat=="WHO NTD" else "normal"))
        svg.append(t(1060, y+5, r["disease"], 16, fill="#666"))
    # Draw the categorical hierarchy (not a branch-length-calibrated phylogeny).
    for li, (lineage, subgroups) in enumerate(groups.items()):
        sub_ys = []
        for subgroup, rows in subgroups.items():
            ys = [y_of[r["taxon"]] for r in rows]
            mid = (ys[0] + ys[-1]) / 2
            sub_ys.append(mid)
            svg.append(f'<path d="M180 {mid:.1f} H210 V{ys[0]} M210 {ys[0]} V{ys[-1]}" fill="none" stroke="#666" stroke-width="1.3"/>')
            svg.append(t(220, mid-4, subgroup, 12, fill="#555"))
            for y in ys:
                svg.append(f'<line x1="210" y1="{y}" x2="270" y2="{y}" stroke="#777" stroke-width="1.3"/>')
        if sub_ys:
            y_mid = (sub_ys[0]+sub_ys[-1])/2
            svg.append(f'<path d="M54 {y_mid:.1f} H125 V{sub_ys[0]:.1f} M125 {sub_ys[0]:.1f} V{sub_ys[-1]:.1f}" fill="none" stroke="#444" stroke-width="1.7"/>')
            svg.append(t(63, y_mid-8, lineage, 13, "bold"))
            for y in sub_ys:
                svg.append(f'<line x1="125" y1="{y:.1f}" x2="180" y2="{y:.1f}" stroke="#666" stroke-width="1.3"/>')
    svg += [
        f'<line x1="35" y1="{height-62}" x2="1550" y2="{height-62}" stroke="#d4d4d4"/>',
        t(44,height-35,"Curated taxonomy overview • topology represents labels and containment, not genetic distance or divergence time.",12,fill="#666"),
        '</svg>'
    ]
    return "\n".join(svg)

for panel, title in PANELS:
    svg = tree_svg(panel, title)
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
    candidate = FIGS / f"{stem}_opentree.svg"
    phylogenetic = panel != "Viruses" and candidate.exists()
    file = candidate.name if phylogenetic else f"{stem}.svg"
    title_tag = "Open Tree of Life synthetic phylogeny" if phylogenetic else "Curated classification preview"
    stem_out = f"{stem}_opentree" if phylogenetic else stem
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
<p class="note"><strong>Scientific interpretation:</strong> Open Tree of Life panels are synthetic phylogenetic
topologies, not time-calibrated or sequence-derived trees. If no validated R output is available,
that panel is explicitly marked as a curated classification preview. Viral family relationships
are presented separately. Exploratory genetic-tool and model-system ratings are provisional.</p>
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
