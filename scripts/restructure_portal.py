#!/usr/bin/env python3
"""Restructure the generated NTD research website around tree-to-organism navigation.

Run after scripts/build_site.py and scripts/build_portal.py.
The rendered phylogeny here is the curated classification tree (not a molecular tree).
Only evidence linked to an existing DOI is marked demonstrated.
"""
from pathlib import Path
from html import escape
import csv
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
PAGES = DOCS / "organisms"
FIGURES = DOCS / "figures"
SVG_NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG_NS)
CAPS = [
    ("Targeted editing", "Targeted editing"),
    ("Stable transgenesis / transformation", "Stable transgenesis"),
    ("RNAi or CRISPRi", "RNAi / CRISPRi"),
    ("Pooled screening", "Pooled screening"),
    ("Genome-scale screening", "Genome-scale"),
    ("Host infection model", "Infection model")
]

def read_csv(name):
    with (ROOT / "data" / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))

def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.casefold()).strip("-")

def E(s):
    return escape(str(s), quote=True)

taxa = [r for r in read_csv("ntd_taxa.csv") if r["include"].lower() == "yes"]
capabilities = read_csv("ntd_capability_evidence.csv")
references = read_csv("ntd_references.csv")
by_name = {r["taxon"]: r for r in taxa}
assert len(by_name) == len(taxa) == 50, "Expected 50 distinct included organism records"
dois = {(r["taxon"], r["doi"].casefold()) for r in references}
for r in capabilities:
    assert (r["taxon"], r["doi"].casefold()) in dois, f"Unlinked method evidence: {r}"
    assert r["capability"] in [c for c, _ in CAPS]
evidence = {}
for r in capabilities:
    evidence.setdefault((r["taxon"], r["capability"]), []).append(r)

css = """
/* Tree-first research portal: a selected organism remains visible in context. */
.contextual-tree{margin:15px 0 0}
.contextual-tree .tree-frame{height:min(62vh,620px);min-height:260px}
.contextual-tree .tree-frame svg{width:100%;height:auto;min-width:850px;display:block}
.contextual-tree svg a.organism-tip text{cursor:pointer;fill:#166c61;text-decoration:underline}
.contextual-tree svg a.selected-tip text{
 fill:#9a391b!important;font-weight:900!important;
 stroke:#fff0aa;stroke-width:9px;stroke-linejoin:round;paint-order:stroke fill;
 text-decoration:underline;
}
.contextual-tree svg a.selected-tip{filter:drop-shadow(0 1px 1px #865c1933)}
.selected-caption{background:#fff7dd;border-left:4px solid #d39a36;padding:9px 12px;font-size:13px;border-radius:4px;margin-top:12px}
.single-row{overflow:auto;border:1px solid var(--edge);border-radius:8px}
.single-row table{min-width:840px}
.single-row th,.single-row td{padding:11px;text-align:center}
.single-row thead th:first-child,.single-row tbody th{text-align:left}
.single-row td.demonstrated{background:#d9eee6}
.single-row td.demonstrated a{color:#11594e;font-weight:750}
.single-row td.unassessed{background:#f4f7f6;color:#8b9c99}
.site-directory ul{columns:3;column-gap:25px;padding-left:19px}
.site-directory li{break-inside:avoid;margin:0 0 9px;font-size:13px}
.site-directory li small{display:block;color:var(--muted)}
.profile-grid{margin-top:0}
@media(max-width:850px){.site-directory ul{columns:2}}
@media(max-width:540px){.site-directory ul{columns:1}}
"""

def insert_css(page):
    if "</style>" not in page:
        raise ValueError("Unexpected HTML: missing stylesheet")
    return page.replace("</style>", css + "\n</style>", 1)

def selected_svg(name, panel):
    path = FIGURES / f"ntd_{panel.casefold()}.svg"
    root = ET.parse(path).getroot()
    selected = 0
    # Each source SVG has clickable <a> elements produced by build_portal.py.
    for link in root.iter(f"{{{SVG_NS}}}a"):
        href = link.attrib.get("href", "")
        if not href.startswith("../organisms/"):
            continue
        # Link from /docs/organisms/ to another organism in that same directory.
        filename = href.removeprefix("../organisms/")
        link.set("href", filename)
        if filename == slug(name) + ".html":
            link.set("class", "organism-tip selected-tip")
            link.set("aria-current", "page")
            selected += 1
    if selected != 1:
        raise ValueError(f"Expected one highlighted tree tip for {name}; got {selected}")
    return ET.tostring(root, encoding="unicode")

def selected_row(name):
    method_cells = []
    for category, label in CAPS:
        items = evidence.get((name, category), [])
        if not items:
            method_cells.append('<td class="unassessed" title="Not assessed">—</td>')
        else:
            cites = " · ".join(
                f'<a href="https://doi.org/{E(r["doi"])}" target="_blank" rel="noopener noreferrer" '
                f'title="{E(r["evidence_note"])}">✓ <span class="sr-only">DOI {E(r["doi"])}</span></a>'
                for r in items
            )
            method_cells.append(f'<td class="demonstrated">{cites}</td>')
    heads = "".join(f'<th scope="col" title="{E(full)}">{E(label)}</th>' for full, label in CAPS)
    return ('<section class="card" id="selected-capabilities"><div class="card-header"><div>'
            '<span class="eyebrow">Experimental evidence</span>'
            '<h2>Capability evidence matrix — selected organism</h2>'
            '<p>This is the same six-method comparison shown on the dashboard. '
            'Filled cells link to the supporting primary research; — means unassessed.</p>'
            '</div></div><div class="single-row"><table><thead><tr><th scope="col">Organism</th>'
            f'{heads}</tr></thead><tbody><tr><th scope="row"><em>{E(name)}</em></th>'
            + "".join(method_cells) + '</tr></tbody></table></div></section>')

# Main page: remove publication section, preserve existing matrix, add organism directory after it.
index = DOCS / "index.html"
site = index.read_text(encoding="utf-8")
start = site.find('<section class="card" id="literature">')
end = site.find('</section>', start)
if start < 0 or end < 0:
    raise ValueError("Could not locate old publications section in dashboard")
site = site[:start] + site[end+len("</section>"):]
site = site.replace('<a href="index.html#literature">Publications</a>', '')
site = site.replace('<a href="organisms/index.html">All organisms</a>',
                    '<a href="index.html#directory">Organism directory</a>')
site = site.replace('Genetic & experimental methods</h2>',
                    'Capability evidence matrix</h2>')
site = site.replace('Browse an organism tree, open dedicated species profiles, and compare',
                    'Start with the interactive organism tree, open a dedicated evidence profile, and compare')
# The directory sits after the matrix, immediately before the existing footer.
links = "".join(
    f'<li><a href="organisms/{slug(r["taxon"])}.html"><em>{E(r["taxon"])}</em></a>'
    f'<small>{E(r["disease"])}</small></li>'
    for r in sorted(taxa, key=lambda item: item["taxon"].casefold())
)
directory = ('<section class="card site-directory" id="directory">'
             '<div class="card-header"><div><span class="eyebrow">Browse by scientific name</span>'
             '<h2>Organism directory</h2>'
             '<p>Choose any of the 50 organisms to see its tree position and research evidence.</p>'
             '</div></div><ul>' + links + '</ul></section>')
marker = '<footer class="footer">'
if marker not in site:
    raise ValueError("Missing expected dashboard footer")
site = site.replace(marker, directory + marker, 1)
# An old JS fragment referred to the now-removed publications form; remove it.
site = re.sub(
    r"\s*const paperSearch=document\.getElementById\('paper-search'\),.*?paperSearch\.addEventListener\('input',filterPapers\);filterPapers\(\);",
    "", site, count=1, flags=re.S
)
site = insert_css(site)
index.write_text(site, encoding="utf-8")

# Individual organism pages: highlighted context tree FIRST, selected heatmap row SECOND,
# then preserve the evidence-linked profile, publications and related organisms.
for name, row in by_name.items():
    page_path = PAGES / f"{slug(name)}.html"
    page = page_path.read_text(encoding="utf-8")
    panel = row["panel"]
    svg = selected_svg(name, panel)
    tree = (
        '<section class="card contextual-tree" id="phylogeny-context">'
        '<div class="card-header"><div><span class="eyebrow">Position in the organism tree</span>'
        f'<h2><em>{E(name)}</em> — phylogenetic context</h2>'
        '<p>The highlighted name is your selected organism. Click neighboring tips to explore their profiles.</p>'
        '</div></div>'
        f'<div class="tree-frame" id="context-tree">{svg}</div>'
        f'<div class="selected-caption"><strong>Selected:</strong> <em>{E(name)}</em>'
        f' · {E(row["subgroup"])} · {E(row["lineage"])}'
        '</div><p class="tree-note">Curated taxonomic context, not sequence-based evolutionary branch lengths.</p>'
        '</section>'
    )
    existing = '<div class="profile-grid">'
    if existing not in page:
        raise ValueError(f"Missing evidence profile layout: {name}")
    page = page.replace(existing, tree + selected_row(name) + existing, 1)
    # Highlight row on load and vertically center within scrollable tree panel.
    adjust = """<script>
(function(){
 const tree=document.getElementById('context-tree');
 const selected=tree?.querySelector('a.selected-tip');
 if(!tree||!selected)return;
 const focus=()=>{
  const box=selected.getBoundingClientRect(),frame=tree.getBoundingClientRect();
  tree.scrollTop += box.top-frame.top-(tree.clientHeight-box.height)/2;
  tree.scrollLeft += box.left-frame.left-(tree.clientWidth-box.width)/2;
 };
 if(document.readyState==='complete')focus();
 else window.addEventListener('load',focus,{once:true});
})();
</script>"""
    page = page.replace("</body>", adjust + "</body>", 1)
    page = insert_css(page)
    page_path.write_text(page, encoding="utf-8")

print(f"Restructured homepage and {len(by_name)} species pages with selected-tree highlight and six-method evidence row.")
