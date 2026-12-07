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
    step = 27
    top = 115
    height = top + step * len(ordered) + 100
    width = 1600
    def t(x, y, s, size=14, weight="normal", fill="#1b1b1b"):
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
        svg.append(t(391, y+5, r["taxon"], 15, "bold" if stat=="WHO NTD" else "normal"))
        svg.append(t(1060, y+5, r["disease"], 13, fill="#666"))
    # Draw the categorical hierarchy (not a branch-length-calibrated phylogeny).
    for li, (lineage, subgroups) in enumerate(groups.items()):
        sub_ys = []
        for subgroup, rows in subgroups.items():
            ys = [y_of[r["taxon"]] for r in rows]
            mid = (ys[0] + ys[-1]) / 2
            sub_ys.append(mid)
            svg.append(f'<path d="M180 {mid:.1f} H210 V{ys[0]} M210 {ys[0]} V{ys[-1]}" fill="none" stroke="#666" stroke-width="1.3"/>')
            svg.append(t(220, mid-4, subgroup, 10, fill="#555"))
            for y in ys:
                svg.append(f'<line x1="210" y1="{y}" x2="270" y2="{y}" stroke="#777" stroke-width="1.3"/>')
        if sub_ys:
            y_mid = (sub_ys[0]+sub_ys[-1])/2
            svg.append(f'<path d="M54 {y_mid:.1f} H125 V{sub_ys[0]:.1f} M125 {sub_ys[0]:.1f} V{sub_ys[-1]:.1f}" fill="none" stroke="#444" stroke-width="1.7"/>')
            svg.append(t(63, y_mid-8, lineage, 11, "bold"))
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

sections = []
for panel, title in PANELS:
    fname = f"ntd_{panel.lower()}"
    sections.append(f"""<section><h2>{esc(title)}</h2>
       <div class="scroll"><img src="figures/{fname}.svg" alt="{esc(title)}"></div>
       <p><a href="figures/{fname}.svg">Open scalable SVG</a> ·
       <a href="https://github.com/rothjs-PhD/NeglectedTropicalDiseases_ResearchReview/blob/main/outputs/{fname}.png">PNG</a> ·
       <a href="https://github.com/rothjs-PhD/NeglectedTropicalDiseases_ResearchReview/blob/main/outputs/{fname}.pdf">PDF</a></p></section>""")

columns = ["panel", "lineage", "subgroup", "taxon", "disease",
           "status", "genetic_tools", "model_system", "note"]
column_labels = ["Domain", "Lineage", "Clade", "Scientific name", "Disease",
                 "NTD status", "Genetic tools", "Models", "Notes"]
thead = "<tr>" + "".join(f"<th scope='col'>{esc(x)}</th>" for x in column_labels) + "</tr>"
table_rows = []
for r in sorted(data, key=lambda a: (a["panel"], a["lineage"], a["taxon"])):
    cells = "".join(f"<td>{esc(r.get(k, ''))}</td>" for k in columns)
    table_rows.append("<tr>" + cells + "</tr>")
table_html = "<table id='data-table'><thead>" + thead + "</thead><tbody>" + "".join(table_rows) + "</tbody></table>"
html = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>NTD Research Atlas — Taxonomic context</title>
<style>
:root{font-family:Arial,Helvetica,sans-serif;color:#1a1a1a;background:#f7f7f7}
body{max-width:1340px;margin:auto;padding:30px 18px;line-height:1.5}
h1{font-size:2.1rem;line-height:1.1;margin-bottom:.4em}
h2{font-size:1.35rem}
p{color:#444}
section{margin:26px 0;padding:24px;border:1px solid #ddd;background:white;border-radius:7px}
.scroll{overflow-x:auto}
.scroll img{display:block;width:100%;min-width:850px}
a{color:#333}
small,.note{color:#666}
.controls{display:flex;gap:12px;flex-wrap:wrap;margin:15px 0}
input,select{padding:9px 12px;border:1px solid #aaa;border-radius:4px;font:inherit}
input{flex:1;min-width:220px}
.table-scroll{overflow:auto;max-height:620px;border:1px solid #ddd}
table{border-collapse:collapse;font-size:13px;width:100%;background:white}
th,td{padding:8px 11px;text-align:left;vertical-align:top;border-bottom:1px solid #ddd}
th{position:sticky;top:0;background:#eee;white-space:nowrap}
tr:hover{background:#f5f5f5}
</style></head><body>
<h1>NTD Research Atlas</h1>
<p>Taxonomic context of neglected tropical diseases and comparison organisms. Data-driven from the versioned <code>ntd_taxa.csv</code>.</p>
<p><strong>Scientific scope:</strong> These are curated category diagrams, not molecular phylogenies or verified Open Tree topologies. No evolutionary branch lengths are implied. Genetic and model-system maturity annotations are provisional.</p>
""" + "\n".join(sections) + """
<section><h2>Explore the underlying annotations</h2>
<p>Search pathogens, diseases, and classifications; filter by domain or WHO NTD status.</p>
<div class="controls"><input id="search" type="search" placeholder="Search taxa, diseases, genetic tools..." aria-label="Search the organism table">
<select id="domain"><option value="">All domains</option><option>Eukaryota</option><option>Bacteria</option><option>Viruses</option></select>
<select id="status"><option value="">All classifications</option><option>WHO NTD</option><option>Context</option><option>Candidate / context</option></select></div>
<div class="table-scroll">""" + table_html + """</div>
<p><small id="count"></small></p>
</section>
<section><h2>Scientific limitations and source</h2>
<p>The overview includes representative causal species rather than every species associated with the WHO NTD disease groups.
Viruses are grouped separately by family/genome class. Noma and podoconiosis lack single-pathogen placements.
Snakebite is represented by a venom-producing animal, not an infectious organism.
For a synthetic phylogenetic topology, review the separate unvalidated <code>NTD_ggtree.Rmd</code> workflow.
Rebuild using <code>python scripts/build_site.py</code>.</p></section>
<script>
const rows = Array.from(document.querySelectorAll("#data-table tbody tr"));
const search = document.getElementById("search");
const domain = document.getElementById("domain");
const status = document.getElementById("status");
const count = document.getElementById("count");
function filterRows() {
  const q = search.value.toLowerCase().trim();
  let visible = 0;
  for (const row of rows) {
    const c = row.cells;
    const yes = (!q || row.textContent.toLowerCase().includes(q)) &&
      (!domain.value || c[0].textContent === domain.value) &&
      (!status.value || c[5].textContent === status.value);
    row.hidden = !yes;
    if (yes) visible++;
  }
  count.textContent = visible + " of " + rows.length + " taxa shown";
}
[search, domain, status].forEach(x => x.addEventListener("input", filterRows));
filterRows();
</script></body></html>"""
(DOCS / "index.html").write_text(html, encoding="utf-8")
print(f"Built {len(data)} taxa across {len(PANELS)} panels")
