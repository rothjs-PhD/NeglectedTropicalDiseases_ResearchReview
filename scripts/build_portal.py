#!/usr/bin/env python3
"""Build a navigable static NTD research portal from versioned CSVs.

Run after build_site.py, which regenerates source SVGs and PNG/PDF exports.
No JavaScript frameworks, external APIs, or network calls are required.
"""
from marker_panels import resources
import csv
import html
import re
from collections import Counter, defaultdict
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
FIGS = DOCS / "figures"
PAGES = DOCS / "organisms"
PAGES.mkdir(parents=True, exist_ok=True)
SVG_NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG_NS)
REPO = "https://github.com/rothjs-PhD/NeglectedTropicalDiseases_ResearchReview"
CATEGORIES = [
    ("Targeted editing", "Targeted editing"),
    ("Stable transgenesis / transformation", "Stable transgenesis"),
    ("RNAi or CRISPRi", "RNAi / CRISPRi"),
    ("Pooled screening", "Pooled screening"),
    ("Genome-scale screening", "Genome-scale screening"),
    ("Host infection model", "Infection model"),
]
PANELS = [
    ("eukaryota", "Eukaryotes · 18S"),
    ("bacteria", "Bacteria · 16S"),
    ("viruses", "Viruses · NS5"),
]

def rows(name):
    with (ROOT / "data" / name).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))

taxa = [r for r in rows("ntd_taxa.csv") if r["include"].lower() == "yes"]
papers = rows("ntd_references.csv")
methods = rows("ntd_capability_evidence.csv")
coverage = rows("ntd_evidence_coverage.csv")
reviewed_capabilities = {r["taxon"] for r in coverage
                         if r["review_status"] == "All capability categories reviewed"}
audit_notes = {r["taxon"]:r["interpretation"] for r in coverage
               if r["review_status"] in {"Species review", "Treatment model review"}}
species_reviews = {r["taxon"] for r in coverage if r["review_status"] == "Species review"}
related_notes = defaultdict(list)
for note in rows("ntd_related_taxa.csv"):
    related_notes[note["profile"]].append(note)
taxon_index = {r["taxon"]: r for r in taxa}
assert len(taxon_index) == len(taxa)
assert set(r["taxon"] for r in coverage) == set(taxon_index)
assert related_notes.keys() <= taxon_index.keys()
assert all(note["source_url"].startswith("https://") and note["summary"].strip()
           for notes in related_notes.values() for note in notes)
assert all(r["taxon"] in taxon_index for r in papers + methods)
assert {r["capability"] for r in methods}.issubset({c[0] for c in CATEGORIES})
assert {r["assessment"] for r in methods} <= {"Verified negative", "Not applicable", "Demonstrated in cited study", "Reviewed; direct evidence unverified"}
for r in methods:
    assert any(p["taxon"] == r["taxon"] and p["doi"].casefold() == r["doi"].casefold() for p in papers)

def E(x):
    return html.escape(str(x or ""), quote=True)
def slug(x):
    return re.sub(r"[^a-z0-9]+", "-", x.casefold()).strip("-")
slugs = {name: slug(name) for name in taxon_index}
assert len(set(slugs.values())) == len(slugs)

paper_by = defaultdict(list)
method_by = defaultdict(list)
for r in papers:
    paper_by[r["taxon"]].append(r)
for r in methods:
    method_by[r["taxon"]].append(r)

def profile_href(name, root=False):
    path = "organisms/" if root else ""
    return path + slugs[name] + ".html"

SITE_CSS = r"""
:root{--paper:#f6f7f8;--card:#fff;--ink:#24272b;--muted:#585f68;--edge:#dfe1e5;--accent:#4b515a;--soft:#eef0f2;font-family:system-ui,-apple-system,"Segoe UI",Arial,sans-serif}
*{box-sizing:border-box}body{background:var(--paper);color:var(--ink);margin:0;line-height:1.5}
a{color:#41474f;text-underline-offset:3px}a:hover{color:#30343a}
.shell{max-width:1380px;margin:auto;padding:0 24px 80px}
.topbar{background:white;border-bottom:1px solid var(--edge)}
.topbar-inner{max-width:1380px;margin:auto;padding:16px 24px;display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}
.brand{font-weight:800;letter-spacing:-.03em;font-size:19px;text-decoration:none;color:var(--ink)}
.brand span{color:var(--accent)}nav{display:flex;gap:18px;flex-wrap:wrap;font-size:13px}
nav a{color:#4b515a;text-decoration:none;font-weight:650}nav a:hover{text-decoration:underline}
.hero{padding:45px 0 26px}.eyebrow{font-size:11px;text-transform:uppercase;font-weight:800;letter-spacing:.12em;color:var(--accent)}
h1{font-size:clamp(2rem,3.6vw,3.4rem);line-height:1.06;letter-spacing:-.045em;margin:10px 0 17px}
h2{font-size:25px;letter-spacing:-.03em;margin:0 0 8px}h3{margin:0 0 10px;font-size:16px}
.lead{color:var(--muted);font-size:16px;max-width:830px;margin:0 0 18px}
.subtitle{color:var(--muted);font-size:13px}.tag{display:inline-block;background:var(--soft);border:1px solid #dfe1e5;color:#41474f;border-radius:999px;padding:4px 9px;font-size:11px;font-weight:700}
.card{border:1px solid var(--edge);background:var(--card);border-radius:12px;padding:22px;margin:22px 0;box-shadow:0 4px 16px #363b410a}
.card-header{display:flex;justify-content:space-between;gap:15px;align-items:center;flex-wrap:wrap;margin-bottom:13px}
.card-header p{margin:0;font-size:13px;color:var(--muted)}
.metrics{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:13px}
.metric{background:#fff;border:1px solid var(--edge);border-radius:12px;padding:19px}
.metric strong{display:block;color:#41474f;font-size:32px;line-height:1.2}.metric span{font-size:12px;color:var(--muted)}
.toolbar{display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin:14px 0}
input,select,button{font:inherit}input,select{background:white;border:1px solid #cdd0d5;border-radius:7px;padding:10px 12px;color:var(--ink)}
input[type="search"]{flex:2;min-width:230px}select{flex:1;min-width:165px}
button{cursor:pointer;border:1px solid #cdd0d5;border-radius:7px;padding:7px 12px;color:#41474f;background:white}
button:hover{background:var(--soft)}
.tree-tabs{display:flex;gap:7px;flex-wrap:wrap}
.tree-tabs button[aria-pressed="true"]{color:white;background:#4b515a;border-color:#4b515a}
.tree-frame{overflow:auto;border:1px solid var(--edge);border-radius:8px;background:#fff;height:min(70vh,720px);min-height:370px}
.tree-frame svg{display:block;height:auto;width:100%;min-width:850px}
.tree-frame svg a text{cursor:pointer;fill:#41474f;text-decoration:underline}
.tree-frame svg a:hover text{fill:#363b41;font-weight:bold}
.tree-frame svg a:focus{outline:2px solid #4b515a}
.tree-note{font-size:12px;color:var(--muted);margin:12px 0 0}
.view[hidden]{display:none!important}
.table-wrap{overflow:auto;max-height:680px;border:1px solid var(--edge);border-radius:8px}
table{width:100%;border-collapse:separate;border-spacing:0;font-size:12px}
thead th{background:#f2f3f5;position:sticky;top:0;z-index:1;text-align:left;font-size:11px}
th,td{padding:10px;border-bottom:1px solid #eef0f2;vertical-align:middle}
tbody tr:hover{background:#fafafb}tbody th{text-align:left;font-weight:650;min-width:185px}
tbody th small{display:block;color:var(--muted);font-weight:400}
.matrix td.method{text-align:center;min-width:92px}
.matrix td.yes{background:#e8eaed}
.matrix td.yes a{display:block;font-weight:750;color:#41474f;text-decoration:none}
.matrix td.unknown{background:#f6f7f8;color:#9ca1a8}
.sr-only{position:absolute;width:1px;height:1px;clip:rect(0,0,0,0);white-space:nowrap;overflow:hidden}
.papers{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
.paper{background:white;border:1px solid var(--edge);border-radius:9px;padding:16px}
.paper h3{margin:6px 0 7px;font-size:15px}.paper p{font-size:12px;color:#41474f;margin:6px 0}
.paper small{color:var(--muted)}.paper a.doi{display:inline-block;margin-top:6px;font-size:12px;overflow-wrap:anywhere}
.dot{display:inline-block;background:#e8eaed;padding:3px 8px;border-radius:7px;font-size:11px;color:#41474f;font-weight:700}
.profile-header{padding:30px 0 4px}.breadcrumb{font-size:13px;color:#585f68}.breadcrumb a{color:var(--muted)}
.profile-grid{display:grid;grid-template-columns:1fr 1fr;gap:18px}
.detail{display:grid;grid-template-columns:130px minmax(0,1fr);gap:10px;font-size:14px}
.detail dt{color:var(--muted)}.detail dd{margin:0;overflow-wrap:anywhere}
.cap-list{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:11px}
.cap{border:1px solid var(--edge);padding:13px;border-radius:8px;background:#f2f3f5}
.cap strong{font-size:13px}.cap small{display:block;color:var(--muted);margin-top:5px}
.cap-list .cap.yes{border-color:#d5bdea;background:#f2e9fc}.cap-list .cap.no{border-color:#efc295;background:#ffedd9}.cap-list .cap:not(.yes):not(.no){background:#f2f3f5}.cap .doi{display:block;font-size:11px;margin-top:6px}
.related{display:flex;gap:8px;flex-wrap:wrap}.related a{padding:6px 10px;border:1px solid var(--edge);border-radius:6px;font-size:12px;text-decoration:none}
.footer{border-top:1px solid var(--edge);padding:20px 0;margin-top:32px;color:var(--muted);font-size:12px}
@media(max-width:900px){.metrics{grid-template-columns:repeat(2,1fr)}.profile-grid{grid-template-columns:1fr}.papers{grid-template-columns:1fr}}
@media(max-width:600px){.shell{padding:0 14px 55px}.topbar-inner{padding:14px}.hero{padding:25px 0 14px}.card{padding:15px}.cap-list{grid-template-columns:1fr}.detail{grid-template-columns:105px minmax(0,1fr)}}
"""
HEADER = '<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>' + SITE_CSS + '</style>'

def navbar(root=True):
    prefix = "" if root else "../"
    return (f'<header class="topbar"><div class="topbar-inner">'
            f'<a class="brand" href="{prefix}index.html">NTD<span> Research Atlas</span></a>'
            f'<nav><a href="{prefix}index.html#phylogeny">Organism tree</a>'
            f'<a href="{prefix}index.html#capabilities">NTD Review Heatmap</a>'
            f'<a href="{prefix}publications/landscape.html">Publications</a>'
            f'<a href="{prefix}organisms/index.html">All organisms</a>'
            f'<a href="{prefix}resources.html">Resources</a></nav></div></header>')

def footer(root=True):
    prefix = "" if root else "../"
    return (f'<footer class="footer">Research atlas sourced from version-controlled CSV datasets. '
            f'Listed papers are a non-exhaustive working evidence library; unreviewed means unknown, not absent. '
            f'Marker trees use separate alignments and distance scales. '
            f'<a href="{E(REPO)}">GitHub sources</a> · '
            f'<a href="{prefix}index.html">Dashboard</a></footer>')

def html_doc(title, body):
    return '<!doctype html><html lang="en"><head>' + HEADER + f'<title>{E(title)}</title></head><body>' + body + '</body></html>'

def evidence_section(name):
    entries = method_by.get(name, [])
    groups = defaultdict(list)
    for r in entries:
        groups[r["capability"]].append(r)
    cells = []
    for capability, short in CATEGORIES:
        e = groups.get(capability, [])
        if e and all(row["assessment"] == "Not applicable" for row in e):
            cells.append(f'<div class="cap no"><strong>{E(short)}</strong><small>Not applicable</small><small>{E(e[0]["evidence_note"])}</small></div>')
        elif not e and name in species_reviews:
            cells.append(f'<div class="cap"><strong>{E(short)}</strong><small>Reviewed · direct demonstration unverified</small></div>')
        elif not e:
            cells.append(f'<div class="cap"><strong>{E(short)}</strong><small>Not yet assessed</small></div>')
        else:
            proven = any(row["assessment"] == "Demonstrated in cited study" for row in e)
            status = "Demonstrated in catalogued study" if proven else "Reviewed · direct evidence unverified"
            negative = all(row["assessment"] == "Verified negative" for row in e)
            if negative:
                status = "Verified negative in cited evidence"
            links = []
            for row in e:
                if name in reviewed_capabilities or name in species_reviews:
                    links.append(f'<small>{E(row["evidence_note"])}</small>')
                label = ("Supporting DOI" if row["assessment"] == "Demonstrated in cited study"
                         else "Review evidence DOI")
                links.append(
                    f'<a class="doi" href="https://doi.org/{E(row["doi"])}" '
                    f'target="_blank" rel="noopener noreferrer">{label}: {E(row["doi"])}</a>'
                )
            css_class = "cap yes" if proven else ("cap no" if negative else "cap")
            cells.append(f'<div class="{css_class}"><strong>{E(short)}</strong><small>{status}</small>'
                         + "".join(links) + '</div>')
    note = f'<p>{E(audit_notes[name])}</p>' if name in audit_notes else ''
    return note + '<div class="cap-list">' + ''.join(cells) + '</div>'

def papers_section(items):
    if not items:
        return '<p class="subtitle">No primary studies are curated for this organism yet. This is a literature coverage gap, not a statement that the organism lacks experimental methods.</p>'
    out = []
    for r in sorted(items, key=lambda q:q["year"], reverse=True):
        out.append(
            f'<article class="paper"><small>{E(r["year"])} · {E(r["evidence_status"])}</small>'
            f'<h3>{E(r["method"])}</h3><p>{E(r["finding"])}</p>'
            f'<p><strong>Experimental system:</strong> {E(r["experimental_model"])}</p>'
            f'<a class="doi" href="https://doi.org/{E(r["doi"])}" target="_blank" rel="noopener noreferrer">View primary publication — {E(r["doi"])}</a></article>')
    return '<div class="papers">' + ''.join(out) + '</div>'

# Each organism gets its own stable, linkable research page.
for name, r in taxon_index.items():
    related = [x for x in taxa if x["taxon"] != name and (
        x["subgroup"] == r["subgroup"] or x["disease"] == r["disease"])]
    related.sort(key=lambda item: (item["disease"] != r["disease"],
                                   item["taxon"].split()[0] != name.split()[0],
                                   item["taxon"]))
    related = related[:10]
    linked = '<div class="related">' + ''.join(
        f'<a href="{profile_href(x["taxon"])}"><em>{E(x["taxon"])}</em></a>'
        for x in related) + '</div>' if related else '<p class="subtitle">No closely related atlas entries yet.</p>'
    if related_notes[name]:
        linked += '<ul class="related-taxon-notes">' + "".join(
            f'<li><em>{E(note["taxon"])}</em> — {E(note["summary"])} '
            f'<a href="{E(note["source_url"])}" target="_blank" rel="noopener noreferrer">'
            f'{E(note["source_label"])}</a></li>'
            for note in related_notes[name]
        ) + '</ul>'
    detail = [
        ("Associated disease", r["disease"]),
        ("NTD classification", r["status"]),
        ("Organism group", r["panel"]),
        ("Lineage", r["lineage"]),
        ("Clade / subgroup", r["subgroup"]),
        ("Genetic tool maturity", r["genetic_tools"] + " (provisional)"),
        ("Model system maturity", r["model_system"] + " (provisional)"),
        ("Existing curator note", r["note"] or "Not yet curated")
    ]
    dl = ''.join(f'<dt>{E(k)}</dt><dd>{E(v)}</dd>' for k, v in detail)
    body = navbar(False) + '<main class="shell">' + (
        '<div class="profile-header"><p class="breadcrumb"><a href="../index.html">Atlas</a> / '
        f'<a href="index.html">Organisms</a> / {E(name)}</p>'
        f'<span class="eyebrow">{E(r["status"])}</span><h1><em>{E(name)}</em></h1>'
        f'<p class="lead">{E(r["disease"])} · {E(r["lineage"])}</p>'
        f'<span class="tag">{len(paper_by.get(name, []))} publication records</span></div>'
        '<div class="profile-grid"><section class="card"><h2>Organism overview</h2>'
        f'<dl class="detail">{dl}</dl></section>'
        '<section class="card"><h2>Experimental capabilities</h2>'
        '<p class="subtitle">Claims below require a DOI-linked demonstration. '
        'Unassessed does not imply a method is impossible or unavailable.</p>'
        + evidence_section(name) + '</section></div>'
        '<section class="card"><h2>Primary literature and experimental systems</h2>'
        '<p class="subtitle">Curated working references, not a comprehensive systematic review.</p>'
        + papers_section(paper_by.get(name, [])) + '</section>'
        '<section class="card"><h2>Related organisms in this atlas</h2>' + linked + '</section>'
        f'<p><a href="../index.html#phylogeny">← Return to organism tree</a></p>'
        + footer(False) + '</main>'
    )
    (PAGES / f'{slugs[name]}.html').write_text(html_doc(name + " | NTD Research Atlas", body), encoding="utf-8")

def link_tree(panel):
    """Write standalone clickable SVG and return inline source using page-relative links."""
    path = FIGS / f"ntd_{panel}.svg"
    tree = ET.parse(path)
    root = tree.getroot()
    hits = set()
    # Snapshot parents before inserting SVG anchors; otherwise .iter() revisits
    # newly inserted anchors and repeatedly wraps the same label forever.
    for parent in list(root.iter()):
        for node in list(parent):
            if node.tag != '{' + SVG_NS + '}text':
                continue
            name = ''.join(node.itertext()).strip()
            if name not in taxon_index:
                continue
            idx = list(parent).index(node)
            link = ET.Element('{' + SVG_NS + '}a', {
                "href": "../organisms/" + slugs[name] + ".html",
                "class": "organism-tip",
                "aria-label": "Research profile: " + name
            })
            tiptitle = ET.SubElement(link, '{' + SVG_NS + '}title')
            tiptitle.text = "Open " + name + " research profile"
            parent.remove(node)
            link.append(node)
            parent.insert(idx, link)
            hits.add(name)
    expected = {r["taxon"] for r in taxa if r["panel"].casefold() == panel}
    if hits != expected:
        raise RuntimeError("Missing clickable SVG names in " + panel + ": " + repr(expected-hits))
    tree.write(path, encoding="unicode", xml_declaration=False)
    markup = ET.tostring(root, encoding="unicode")
    return markup.replace('href="../organisms/', 'href="organisms/')

svgs = {p: link_tree(p) for p, _ in PANELS}

def tree_views():
    tabs = ''.join(f'<button type="button" data-tree="{p}" aria-pressed="{str(i==0).lower()}">{E(label)}</button>'
                   for i, (p, label) in enumerate(PANELS))
    views = ''.join(f'<div class="view" id="view-{p}" {"hidden" if i else ""}>'
                    f'<div class="tree-frame" id="frame-{p}">{svgs[p]}</div>{resources(p)}</div>'
                    for i, (p, _) in enumerate(PANELS))
    return f'<div class="tree-tabs" role="group" aria-label="Choose organism group">{tabs}</div>' + views

cap_rows = []
for name in sorted(taxon_index, key=str.casefold):
    r = taxon_index[name]
    checks = []
    n = 0
    for cat, _ in CATEGORIES:
        evidence = [x for x in method_by.get(name, []) if x["capability"] == cat]
        proven = next((x for x in evidence if x["assessment"] == "Demonstrated in cited study"), None)
        if proven:
            n += 1
            checks.append(f'<td class="method yes"><a href="https://doi.org/{E(proven["doi"])}" title="{E(proven["evidence_note"])}" target="_blank" rel="noopener noreferrer">✓<span class="sr-only">Demonstrated</span></a></td>')
        elif evidence and all(row["assessment"] == "Not applicable" for row in evidence):
            checks.append(f'<td class="method reviewed evidence-missing" title="{E(evidence[0]["evidence_note"])}">N/A</td>')
        elif not evidence and name in species_reviews:
            checks.append('<td class="method reviewed evidence-missing" title="Reviewed. Direct evidence unverified.">Reviewed</td>')
        elif evidence:
            note = " ".join(row["evidence_note"] for row in evidence)
            checks.append(f'<td class="method reviewed evidence-missing" title="{E(note)}">Reviewed</td>')
        else:
            checks.append('<td class="method unknown" title="Not assessed">—</td>')
    cap_rows.append(f'<tr data-name="{E(name.casefold())}" data-group="{E(r["panel"])}" data-papers="{len(paper_by.get(name,[]))}" data-score="{n}">'
                    f'<th><a href="{profile_href(name,True)}"><em>{E(name)}</em></a><small>{E(r["disease"])}</small></th>'
                    f'<td>{E(r["panel"])}</td>{"".join(checks)}'
                    f'<td>{n}/{len(CATEGORIES)}</td><td>{len(paper_by.get(name,[]))}</td></tr>')

all_papers = sorted(papers, key=lambda q: (q["year"],q["taxon"]), reverse=True)
pubcards = ''.join(
    f'<article class="paper" data-query="{E((" ".join(r.values())).casefold())}">'
    f'<small>{E(r["year"])} · <a href="{profile_href(r["taxon"],True)}">{E(r["taxon"])}</a></small>'
    f'<h3>{E(r["method"])}</h3><p>{E(r["finding"])}</p>'
    f'<p><strong>Model:</strong> {E(r["experimental_model"])}</p>'
    f'<a class="doi" href="https://doi.org/{E(r["doi"])}" target="_blank" rel="noopener noreferrer">Primary-paper DOI: {E(r["doi"])}</a></article>'
    for r in all_papers)

thead = ''.join(f'<th title="{E(full)}">{E(short)}</th>' for full, short in CATEGORIES)
data_note = ('Hover over or select a scientific name to explore its profile. Each panel has its own marker and scale.')
content = navbar() + '<main class="shell">' + (
    '<section class="card" id="phylogeny"><div class="card-header"><div><span class="eyebrow">Explore organisms</span>'
    '<h2>Interactive organism tree</h2><p>Horizontal branches show marker distance. Unplaced profiles remain available below each tree.</p></div>'
    '<div><button id="zoom-out" type="button">− Zoom</button> '
    '<button id="zoom-reset" type="button">Reset</button> '
    '<button id="zoom-in" type="button">+ Zoom</button></div></div>'
    + tree_views() + f'<p class="tree-note">{E(data_note)}</p></section>'
    '<section class="card" id="capabilities"><div class="card-header"><div>'
    '<span class="eyebrow">Comparative biology</span><h2>Genetic & experimental methods</h2>'
    '<p>Search, filter, sort, and click evidence cells for supporting DOI records.</p></div>'
    '<span class="tag">— = not assessed, not absent</span></div>'
    '<div class="toolbar"><input id="species-search" type="search" placeholder="Search organism or disease" aria-label="Search organism matrix">'
    '<select id="group-filter" aria-label="Filter organism group"><option value="">All organism groups</option>'
    '<option>Eukaryota</option><option>Bacteria</option><option>Viruses</option></select>'
    '<select id="sort-matrix" aria-label="Sort organism matrix">'
    '<option value="name">Alphabetical</option><option value="score">Most demonstrated methods</option>'
    '<option value="papers">Most publications</option><option value="group">Organism group</option></select></div>'
    '<p id="matrix-count" class="subtitle" aria-live="polite"></p>'
    '<div class="table-wrap"><table class="matrix" id="matrix"><thead><tr><th>Organism</th><th>Group</th>'
    + thead + '<th>Methods</th><th>Papers</th></tr></thead><tbody>'
    + ''.join(cap_rows) + '</tbody></table></div>'
    '<p class="tree-note">Source: DOI-linked method-specific records. Unassessed cells are not negative evidence.'
    ' Species and developmental-stage differences matter when interpreting results.</p></section>'
    '<section class="card" id="literature"><div class="card-header"><div>'
    '<span class="eyebrow">Publication library</span><h2>Primary-literature summaries</h2>'
    '<p>Reported methods and experimental systems, with source links.</p></div></div>'
    '<div class="toolbar"><input type="search" id="paper-search" placeholder="Search publication summaries, organisms or DOI" aria-label="Search papers">'
    '</div><p class="subtitle" id="paper-count" aria-live="polite"></p>'
    '<div class="papers" id="papers">' + pubcards + '</div></section>'
    + footer() + '</main>'
)
JS = r"""
(()=> {
  const tabs=[...document.querySelectorAll('[data-tree]')];
  let current='eukaryota', zoom=1;
  const updateView=()=>{
    document.querySelectorAll('.view').forEach(v=>{v.hidden=(v.id!=='view-'+current)});
    tabs.forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.tree===current)));
    const svg=document.querySelector('#view-'+current+' svg');
    if(svg)svg.style.width=(zoom*100)+'%';
  };
  tabs.forEach(b=>b.addEventListener('click',()=>{current=b.dataset.tree;zoom=1;updateView()}));
  const adjust=d=>{zoom=Math.max(1,Math.min(3,Math.round((zoom+d)*10)/10));updateView()};
  document.getElementById('zoom-in').addEventListener('click',()=>adjust(0.25));
  document.getElementById('zoom-out').addEventListener('click',()=>adjust(-0.25));
  document.getElementById('zoom-reset').addEventListener('click',()=>{zoom=1;updateView()});
  updateView();
  const tbody=document.querySelector('#matrix tbody'),rows=[...tbody.rows];
  const search=document.getElementById('species-search'),group=document.getElementById('group-filter'),
    sorter=document.getElementById('sort-matrix'),counter=document.getElementById('matrix-count');
  const filter=()=>{
    const value=search.value.toLowerCase().trim(),g=group.value;
    const sorted=[...rows].sort((a,b)=>{
      const by=sorter.value;
      if(by==='score')return Number(b.dataset.score)-Number(a.dataset.score)||a.dataset.name.localeCompare(b.dataset.name);
      if(by==='papers')return Number(b.dataset.papers)-Number(a.dataset.papers)||a.dataset.name.localeCompare(b.dataset.name);
      if(by==='group')return a.dataset.group.localeCompare(b.dataset.group)||a.dataset.name.localeCompare(b.dataset.name);
      return a.dataset.name.localeCompare(b.dataset.name);
    });
    let shown=0;
    for(const r of sorted){
      const ok=(!value||r.textContent.toLowerCase().includes(value))&&(!g||r.dataset.group===g);
      r.hidden=!ok;tbody.appendChild(r);if(ok)shown++;
    }
    counter.textContent=shown+' of '+rows.length+' organisms';
  };
  [search,group,sorter].forEach(x=>x.addEventListener('input',filter));
  filter();
  const paperSearch=document.getElementById('paper-search'),
    cards=[...document.querySelectorAll('#papers .paper')],pc=document.getElementById('paper-count');
  const filterPapers=()=>{
    const term=paperSearch.value.toLowerCase().trim();let n=0;
    for(const p of cards){const show=!term||p.dataset.query.includes(term);p.hidden=!show;if(show)n++}
    pc.textContent=n+' of '+cards.length+' organism–paper records';
  };
  paperSearch.addEventListener('input',filterPapers);filterPapers();
})();
"""
content=content.replace('</main>', '<script>'+JS+'</script></main>')
(DOCS/"index.html").write_text(html_doc("NTD Research Atlas — Dashboard",content),encoding="utf-8")

# A compact alphabetical directory allows navigating all species without the tree.
organism_links=''.join(
    f'<li><a href="{profile_href(name)}"><em>{E(name)}</em></a>'
    f' <span class="subtitle">— {E(taxon_index[name]["disease"])}</span></li>'
    for name in sorted(taxon_index, key=str.casefold)
)
directory=navbar(False)+f'<main class="shell"><section class="hero"><span class="eyebrow">Species directory</span><h1>All organisms</h1><p class="lead">Browse all {len(taxa)} species and comparators. Each entry opens a dedicated research profile.</p></section><section class="card"><ul>'+organism_links+'</ul></section>'+footer(False)+'</main>'
(PAGES/"index.html").write_text(html_doc("All organisms | NTD Research Atlas",directory),encoding="utf-8")
print(f"Generated dashboard, clickable molecular panels, and {len(taxa)} organism pages.")

def build_resource_guide():
    entries = rows("ntd_resource_guide.csv")
    topics = defaultdict(list)
    seen = set()
    for entry in entries:
        url = entry["url"]
        if not all(entry.values()) or not url.startswith("https://") or url in seen:
            raise ValueError(f"Invalid resource entry: {url}")
        seen.add(url)
        topics[entry["topic"]].append(entry)
    links = "".join(f'<a href="#{slug(topic)}">{E(topic)}</a>' for topic in topics)
    notes = {
        "Conferences": "Meeting dates and calls reviewed 25 December 2026. Check the organizer’s page for capacity and abstract deadlines.",
        "Funding opportunities": "A directory of calls and recurring programs, reviewed 25 December 2026. Confirm the current funding round and eligibility with the sponsor.",
        "Fellowships": "Training routes to watch across tropical medicine and clinical research. Application windows vary by program and host.",
        "Landmark papers": "50 primary papers grouped by the main question each study addresses. Compare early findings with clinical outcomes and follow-up. Malaria studies provide a comparator for neglected diseases.",
    }
    def cards(items):
        return '<div class="resources">' + "".join(
            f'<a class="resource" href="{E(item["url"])}" target="_blank" rel="noopener noreferrer">'
            f'<span class="format">{E(item["format"])}<span aria-hidden="true">↗</span></span>'
            f'<h3>{E(item["title"])}</h3><p>{E(item["description"])}</p></a>'
            for item in items) + '</div>'

    sections = []
    for i, (topic, items) in enumerate(topics.items(), 1):
        if topic == "Landmark papers":
            stages = defaultdict(list)
            for item in items:
                stage, cite = item["format"].split(" | ", 1)
                stages[stage].append(dict(item, format=cite))
            assert len(items)==50 and len(stages)==6
            content = "".join(
                f'<details class="stage"><summary>{E(stage)} ({len(group)})</summary>{cards(group)}</details>'
                for stage, group in stages.items())
        else:
            content = cards(items)
        sections.append(f'<section id="{slug(topic)}"><h2><span>{i:02}</span>{E(topic)}</h2>'
                        + (f'<p class="topic-note">{E(notes[topic])}</p>' if topic in notes else '')
                        + content + '<a class="back" href="#top">↑ Topics</a></section>')
    calendar = """<section id="calendar">
    <h2>Conference and grant calendar</h2>
    <p>Daily checks at 11:17 UTC cover four GHIT funding platforms, the 2027 Tropical Infectious Diseases Gordon meeting and seminar, and ASTMH meeting dates. Other listings below are curated separately.</p>
    <div class="calendar-actions"><label>Show <select id="event-kind"><option value="">All dates</option><option>Conference deadline</option><option>Grant deadline</option><option>Meeting</option></select></label>
    <label><input type="checkbox" id="past"> Include past dates</label>
    <a href="webcal://rothjs-phd.github.io/NeglectedTropicalDiseases_ResearchReview/deadlines.ics">Subscribe</a>
    <a href="deadlines.ics" download>Download .ics</a></div>
    <p class="topic-note" id="checked">See the organizer links below for current dates.</p>
    <div id="events" aria-live="polite"></div>
    <details><summary>Sources and update history</summary><p>Dates with a time show your local time and the organizer’s time. Deadlines without an announced hour appear as all-day events. Verify capacity and eligibility with the organizer. Subscribe for updates or download a one-time copy.</p><ul id="sources"></ul></details>
    </section>
    <script>
    (()=>{
      const get=id=>document.getElementById(id);
      const fmt=(date,options)=>new Intl.DateTimeFormat('en-US',options).format(date);
      const day={month:'short',day:'numeric',year:'numeric'};
      let records=[];
      function render(){
        const now=new Date();
        const list=get('events');
        list.replaceChildren();
        const dates=records.flatMap(r=>r.events.map(e=>({...e,source:r}))).sort((a,b)=>a.start.localeCompare(b.start));
        for(const e of dates){
          const timed=e.start.includes('T');
          const expired=now>new Date(e.end+(timed?'':'T23:59:59.999'));
          if((expired&&!get('past').checked)||(get('event-kind').value&&get('event-kind').value!==e.kind))continue;
          const row=document.createElement('a');
          row.className='event';row.href=e.source.url;row.target='_blank';row.rel='noopener noreferrer';
          const when=document.createElement('strong');
          const label=document.createElement('span');
          const type=document.createElement('small');
          type.textContent=(expired?'Past · ':'')+e.kind+(e.source.stale?' · Verify date':'');
          label.textContent=e.label+' ↗';
          if(timed){
            const t=new Date(e.start), options={...day,hour:'numeric',minute:'2-digit',timeZoneName:'short'};
            when.textContent=fmt(t,options);
            const local=document.createElement('small');
            local.textContent=fmt(t,{...options,timeZone:'Asia/Tokyo'});
            when.append(local);
          }else{
            when.textContent=fmt(new Date(e.start+'T12:00'),day);
            if(e.start!==e.end)when.textContent+=' – '+fmt(new Date(e.end+'T12:00'),day);
          }
          row.append(when,label,type);list.append(row);
        }
        if(!list.children.length)list.textContent='No matching dates. Check the organizer pages for additional calls.';
      }
      async function refresh(){
        try{
          const res=await fetch('deadlines.json',{cache:'no-cache'});
          if(!res.ok)throw Error();
          records=Object.values(await res.json());
          const sources=get('sources');sources.replaceChildren();
          const newest=records.map(r=>r.checked).sort().pop();
          const delayed=Date.now()-Date.parse(newest)>3*86400000;
          for(const r of records){
            const li=document.createElement('li'),a=document.createElement('a');
            a.href=r.url;a.textContent=r.name;
            li.append(a,' · Last successful check '+r.checked+(r.stale?' · Refresh failed, confirm dates':''));
            sources.append(li);
          }
          get('checked').textContent='Latest successful check '+newest+' UTC. '+(delayed?'Updates are overdue. Verify dates with organizers.':records.some(r=>r.stale)?'Some dates need verification. See sources below.':'Timed deadlines show local time first.');
          render();
        }catch{get('checked').textContent='Calendar unavailable. Use the sponsor links below to confirm dates.';}
      }
      get('past').onchange=get('event-kind').onchange=render;
      refresh();setInterval(refresh,3600000);setInterval(()=>{if(records.length)render()},60000);
    })();
    </script>"""
    style = """<style>
    html{scroll-padding-top:105px}
    .topbar{position:sticky;top:0;z-index:5}
    .topbar nav{font-size:15px}
    a[aria-current]{text-decoration:underline;text-decoration-thickness:2px;text-underline-offset:6px}
    .guide{padding-top:24px}
    .guide h1{font-size:clamp(2rem,3vw,2.7rem)}
    .guide>p{font-size:18px;color:var(--muted);max-width:75ch}
    .topic-note{color:var(--muted);max-width:82ch;font-size:16px}
    .stage summary,.guide summary{cursor:pointer;font-weight:700;padding:14px 0}
    .stage{border-top:1px solid var(--edge);font-size:18px}
    .stage[open]{padding-bottom:18px}
    .back{display:inline-block;margin-top:12px}
    .calendar-actions{display:flex;flex-wrap:wrap;align-items:center;gap:15px;font-weight:650}
    .event{background:white;display:grid;grid-template-columns:32% 1fr 20%;gap:10px;padding:15px;margin:7px 0;text-decoration:none;border:1px solid var(--edge);border-radius:8px}
    .event:hover{border-color:#585f68}
    .event small{display:block;color:var(--muted);font-weight:500}
    .event strong{color:var(--ink)}
    @media(max-width:760px){.event{grid-template-columns:1fr;gap:5px}.guide{overflow-wrap:anywhere}}
    .topics{gap:8px;font-size:16px}
    .topics a{border-radius:6px;border:1px solid #cdd0d5;padding:8px 13px;background:white}
    .topics a:hover{background:var(--soft)}
    .guide h2{display:flex;align-items:center;gap:12px;margin:32px 0 14px}
    .guide h2 span{font-size:14px;padding:5px 9px;border-radius:6px;background:#41474f;color:white}
    .resources{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}
    .resource{background:white;border:1px solid var(--edge);border-radius:10px;padding:18px 22px;text-decoration:none;color:var(--ink)}
    .resource:hover,.resource:focus-visible{border-color:#585f68;box-shadow:0 3px 12px #363b4114}
    .format{display:flex;align-items:center;justify-content:space-between;color:#585f68;font-size:13px;font-weight:700;letter-spacing:.06em;text-transform:uppercase}
    .format span{font-size:20px}
    .resource h3{font-size:20px;line-height:1.3;margin:4px 0 7px}
    .resource:hover h3,.resource:focus-visible h3{text-decoration:underline}
    .resource p{font-size:16px;margin:0;color:#41474f}
    @media(max-width:900px){
      html{scroll-padding-top:145px}
      .topbar-inner{gap:6px;padding-block:8px}
      .topbar nav{gap:6px 14px;font-size:14px}
      .resources{grid-template-columns:1fr}
      .guide h2{font-size:22px}
      .topics a{font-size:15px}
    }
    </style>"""
    top = navbar().replace('href="resources.html"', 'href="resources.html" aria-current="page"')
    body = (top + '<main class="shell guide"><h1>NTD resources</h1>'
            '<p>Explore tropical medicine, follow drugs from discovery to patients, find training and funding, or read landmark antiparasitic studies. Each resource opens in a new tab.</p>'
            f'<nav class="topics" aria-label="Resource topics"><a href="#calendar">Deadline calendar</a>{links}</nav>'
            + calendar
            + "".join(sections) + '</main>')
    page = html_doc("NTD resources | NTD Research Atlas", body).replace("</head>", style + "</head>")
    (DOCS / "resources.html").write_text(page, encoding="utf-8")


build_resource_guide()
