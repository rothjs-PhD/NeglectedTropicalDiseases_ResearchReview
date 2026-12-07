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
       <a href="https://github.com/rothjs-PhD/NeglectedTropicalDiseases_ResearchReview/blob/main/outputs/{fname}.png">PNG in repository</a> ·
       <a href="https://github.com/rothjs-PhD/NeglectedTropicalDiseases_ResearchReview/blob/main/outputs/{fname}.pdf">PDF in repository</a></p></section>""")
html = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>NTD Research Atlas — Phylogenetic context</title>
<style>
body { font-family: Arial, Helvetica, sans-serif; color: #161616; background:#f9f9f9;
max-width:1200px; padding:30px 22px; margin:0 auto; line-height:1.55 }
h1 {font-size:2.0em; margin-bottom:.2em} h2 {font-size:1.3em} p {color:#444}
section {margin:32px 0; padding:20px; border:1px solid #dedede;
background:white; border-radius:6px}
.scroll{overflow-x:auto; border-top:1px solid #eee}
img{display:block; max-width:none; width:100%; min-width:850px}
a {color:#333} .tag{display:inline-block; border:1px solid #aaa; padding:3px 8px}
</style></head><body><h1>NTD Research Atlas</h1>
<p class="tag">Curated taxonomy preview · Data-driven · Not a molecular phylogeny</p>
<p>Phylogenetic context of WHO neglected tropical diseases, prospective additions, and related model organisms.
These diagrams visualize taxonomic grouping from the editable source CSV. They do not represent branch lengths or a validated evolutionary topology.
The R Markdown in the repository separately attempts Open Tree of Life synthetic phylogeny reconstruction.</p>
""" + "\n".join(sections) + """
<section><h2>Scope and caveats</h2>
<p>RNA viruses are classified separately because they do not belong on a single cellular phylogenetic tree.
Snakebite is represented by a venom-source snake, not an infectious organism.
Noma is polymicrobial and podoconiosis is noninfectious; both are catalogued in <code>data/ntd_exceptions.csv</code>.
Genetic-tool ratings in the CSV are preliminary, not systematic evidence grades.</p>
<p>Generated by <code>scripts/build_site.py</code> from <code>data/ntd_taxa.csv</code>. See GitHub source for provenance and revisions.</p></section>
</body></html>"""
(DOCS / "index.html").write_text(html, encoding="utf-8")
print(f"Built {len(data)} taxa across {len(PANELS)} panels")
