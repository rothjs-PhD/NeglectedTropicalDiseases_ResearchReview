#!/usr/bin/env python3
"""Render an accessible, dependency-free research dashboard into the Atlas HTML.

Input is versioned CSV. A demonstrated capability requires an explicitly linked
DOI. Unreviewed organisms remain 'Not assessed', never 'Not possible'.
Run after scripts/build_site.py and scripts/enrich_atlas.py.
"""
import csv
from collections import Counter, defaultdict
from html import escape
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
SITE = DOCS / "index.html"

def csv_rows(name):
    with (ROOT / "data" / name).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))

taxa = csv_rows("ntd_taxa.csv")
references = csv_rows("ntd_references.csv")
methods = csv_rows("ntd_capability_evidence.csv")
coverage = csv_rows("ntd_evidence_coverage.csv")
by_taxon = {r["taxon"]: r for r in taxa}
assert len(by_taxon) == len(taxa) == len(coverage)
assert {r["taxon"] for r in coverage} == set(by_taxon)
methods_map = defaultdict(list)
for r in methods:
    assert r["taxon"] in by_taxon
    methods_map[(r["taxon"], r["capability"])].append(r)

references_map = defaultdict(list)
seen_doi = set()
for r in references:
    key = (r["taxon"], r["doi"].lower())
    if key not in seen_doi:
        references_map[r["taxon"]].append(r)
        seen_doi.add(key)
for r in methods:
    assert (r["taxon"], r["doi"].lower()) in seen_doi

cap_labels = [
    ("Targeted editing", "Targeted editing"),
    ("Stable transgenesis / transformation", "Stable transgenesis"),
    ("RNAi or CRISPRi", "RNAi / CRISPRi"),
    ("Pooled screening", "Pooled screens"),
    ("Genome-scale screening", "Genome-scale"),
    ("Host infection model", "Infection model")
]
def slug(name):
    return "".join(c.lower() if c.isalnum() else "-" for c in name).strip("-")
def E(s):
    return escape(str(s), quote=True)

reviewed = set(references_map)
demonstrated = [r for r in methods if r["assessment"] == "Demonstrated in cited study"]
observations = len(demonstrated)
domain_counts = Counter(r["panel"] for r in taxa)
cap_counts = Counter(r["capability"] for r in demonstrated)
max_count = max((cap_counts.get(n, 0) for n, _ in cap_labels), default=1)
max_count = max(max_count, 1)

bars = "".join(
    '<div class="metric-bar-row"><span class="metric-name">' + E(short) +
    '</span><div class="metric-track"><div class="metric-fill" style="width:' +
    str(round(100 * cap_counts.get(name, 0) / max_count)) + '%"></div></div>' +
    '<strong>' + str(cap_counts.get(name, 0)) + '</strong></div>'
    for name, short in cap_labels
)

taxa_table = []
for r in taxa:
    name = r["taxon"]
    short = 0
    notes = len(references_map.get(name, []))
    status = "Partially curated" if notes else "Not assessed"
    cells = []
    for cap, _ in cap_labels:
        m = methods_map[(name, cap)]
        first = next((row for row in m if row["assessment"] == "Demonstrated in cited study"), None)
        if first:
            short += 1
            doi = first["doi"]
            cells.append(
                f'<td data-grade="1" class="heatcell proven">'
                f'<a href="https://doi.org/{E(doi)}" title="{E(first["evidence_note"])}" '
                f'target="_blank" rel="noopener noreferrer">'
                f'<span class="cell-dot" aria-hidden="true"></span><span class="sr-only">Demonstrated — {E(doi)}</span>'
                '</a></td>'
            )
        elif m:
            note = " ".join(row["evidence_note"] for row in m)
            cells.append(f'<td class="heatcell unassessed" title="{E(note)}">Reviewed</td>')
        else:
            cells.append('<td class="heatcell unassessed" data-grade="0"><span aria-label="Not assessed">—</span></td>')
    taxa_table.append(
        f'<tr data-name="{E(name.lower())}" data-group="{E(r["panel"])}" '
        f'data-ntd="{E(r["status"])}" data-reviewed="{int(bool(notes))}" '
        f'data-score="{short}" data-papers="{notes}">'
        f'<th scope="row"><a href="#profile-{slug(name)}"><em>{E(name)}</em></a>'
        f'<small>{E(r["disease"])}</small></th>'
        f'<td>{E(r["panel"])}</td>'
        + "".join(cells) +
        f'<td class="numeric"><strong>{short}</strong> / {len(cap_labels)}</td>'
        f'<td class="numeric">{notes}</td>'
        f'<td class="review-status">{E(status)}</td>'
        '</tr>'
    )

recent = sorted(
    (r for entries in references_map.values() for r in entries),
    key=lambda r: (int(r["year"]) if r["year"].isdigit() else 0, r["taxon"]),
    reverse=True
)
pub_list = []
for r in recent:
    pub_list.append(
        f'<article class="paper" data-taxon="{E(r["taxon"].lower())}" '
        f'data-year="{E(r["year"])}">'
        f'<div class="paper-heading"><span class="paper-year">{E(r["year"])}</span>'
        f'<a href="#profile-{slug(r["taxon"])}"><em>{E(r["taxon"])}</em></a></div>'
        f'<p><strong>{E(r["method"])}</strong> — {E(r["finding"])}</p>'
        f'<p class="paper-model">Experimental model: {E(r["experimental_model"])}</p>'
        f'<a class="paper-doi" href="https://doi.org/{E(r["doi"])}" '
        f'target="_blank" rel="noopener noreferrer">DOI {E(r["doi"])}</a></article>'
    )

year_counts = Counter(int(r["year"]) for r in recent if r["year"].isdigit())
year_max = max(year_counts.values(), default=1)
year_bars = "".join(
    '<div class="year-bin"><span class="year-count">' + str(n) + '</span>'
    '<div class="year-column" style="height:' + str(max(6, round(100*n/year_max))) + '%"></div>'
    '<span class="year-label">' + str(y) + '</span></div>'
    for y, n in sorted(year_counts.items())
)

block = f"""<section id="dashboard" class="dash-section" aria-labelledby="dashboard-title">
<div class="eyebrow">Evidence-first pathogen discovery atlas</div>
<div class="dashboard-heading"><div>
<h2 id="dashboard-title">Research overview</h2>
<p>A comparative overview of genetic methods, infection models and curated primary literature.</p>
</div><a class="quiet-link" href="#figures">Explore phylogenies ↓</a></div>
<div class="stat-grid">
<div class="stat"><strong>{len(taxa)}</strong><span>Organisms catalogued</span></div>
<div class="stat"><strong>{len(reviewed)}</strong><span>With curated literature</span></div>
<div class="stat"><strong>{len(recent)}</strong><span>Distinct organism–DOI records</span></div>
<div class="stat"><strong>{observations}</strong><span>Method evidence observations</span></div>
</div>
<div class="dash-summary-grid">
<div class="dash-card"><h3>Evidence coverage</h3>
<div class="coverage-ring" role="img" aria-label="{len(reviewed)} of {len(taxa)} organisms have curated papers" style="--coverage:{100*len(reviewed)/len(taxa):.1f}%">
<div><strong>{len(reviewed)}/{len(taxa)}</strong><small>organisms</small></div></div>
<p class="note">The remaining {len(taxa)-len(reviewed)} organisms are not yet assessed. Missing papers do not imply genetic intractability.</p></div>
<div class="dash-card"><h3>Demonstrated capabilities</h3>
<p class="note">Counts are paper-linked observations, not prevalence estimates across all organisms.</p>
<div class="metric-bars">{bars}</div></div>
<div class="dash-card"><h3>Organism distribution</h3>
<div class="domain-list"><div>Eukaryota <strong>{domain_counts["Eukaryota"]}</strong></div>
<div>Bacteria <strong>{domain_counts["Bacteria"]}</strong></div>
<div>Viruses <strong>{domain_counts["Viruses"]}</strong></div></div>
<h3>Study years</h3><div class="year-chart" aria-label="Curated study counts by year">{year_bars}</div></div>
</div>
</section>
<section id="research-heatmap" class="dash-section" aria-labelledby="matrix-heading">
<div class="eyebrow">Methods and tractability</div>
<div class="dashboard-heading"><div><h2 id="matrix-heading">Capability evidence matrix</h2>
<p>Click an organism to open its profile; click a filled cell for the supporting DOI.</p></div>
<div class="legend"><span class="legend-square proven"></span> Demonstrated <span class="legend-square unassessed"></span> Not assessed</div></div>
<div class="controls dashboard-controls">
<input id="heat-search" type="search" aria-label="Search heatmap" placeholder="Search organism or disease">
<select id="heat-group" aria-label="Choose taxonomic group"><option value="">All groups</option>
<option>Eukaryota</option><option>Bacteria</option><option>Viruses</option></select>
<select id="heat-review" aria-label="Evidence coverage"><option value="">All review states</option>
<option value="1">With publications</option><option value="0">Not yet assessed</option></select>
<select id="heat-sort" aria-label="Sort matrix">
<option value="name">Sort: scientific name</option><option value="score">Sort: methods demonstrated</option>
<option value="papers">Sort: publication count</option><option value="group">Sort: organism group</option></select>
</div><p class="note" id="heat-count"></p>
<div class="heat-scroll"><table class="heatmap-table" id="heatmap-table">
<thead><tr><th>Organism</th><th>Group</th>
{"".join(f'<th title="{E(cap)}">{E(short)}</th>' for cap, short in cap_labels)}
<th>Methods</th><th>Papers</th><th>Evidence coverage</th></tr></thead>
<tbody>{"".join(taxa_table)}</tbody></table></div>
<p class="note">Classification, qualitative genetic-tool maturity and model-system ratings are provisional.
The filled heatmap cells are supported by DOI-linked experimental records; blank cells mean unassessed.
A method demonstrated in one developmental stage is not automatically applicable in another.</p>
</section>
<section id="publication-explorer" class="dash-section" aria-labelledby="pub-heading">
<div class="eyebrow">Primary scientific literature</div>
<div class="dashboard-heading"><div><h2 id="pub-heading">Publication explorer</h2>
<p>Paper-specific methods and experimental models, linked to original research.</p></div>
<label class="pub-search">Filter papers <input id="pub-filter" type="search" placeholder="Organism, method, DOI"></label></div>
<p id="pub-count" class="note"></p><div id="publication-list" class="publication-grid">{"".join(pub_list)}</div>
</section>"""

css = r"""
/* Scientific research dashboard — no external JavaScript or CSS dependency */
:root{--ink:#17212a;--muted:#64717b;--line:#dce3e5;--accent:#146b71;--panel:#ffffff}
body{background:#f4f6f6;color:var(--ink)}
header{padding-bottom:14px}
.dash-section{border:1px solid var(--line);border-radius:14px;box-shadow:0 2px 18px #152b3210;padding:26px;background:var(--panel)}
.eyebrow{text-transform:uppercase;letter-spacing:.14em;font-weight:700;font-size:10px;color:var(--accent);margin-bottom:9px}
.dashboard-heading{display:flex;justify-content:space-between;align-items:flex-start;gap:20px;flex-wrap:wrap}
.dashboard-heading h2{font-size:1.65rem;letter-spacing:-.025em;margin:0 0 3px}
.dashboard-heading p{margin:0 0 15px;color:var(--muted)}
.quiet-link{font-size:13px;color:var(--accent);font-weight:600}
.stat-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:22px 0}
.stat{background:#f1f5f5;border:1px solid #e3e9e9;border-radius:10px;padding:19px}
.stat strong{display:block;font-size:29px;line-height:1.25;letter-spacing:-.03em;color:#183e42}
.stat span{font-size:12px;color:#5c6d70}
.dash-summary-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px}
.dash-card{min-width:0;border:1px solid var(--line);border-radius:10px;padding:18px}
.dash-card h3{font-size:14px;margin:0 0 12px}
.coverage-ring{width:164px;height:164px;background:conic-gradient(#176d72 var(--coverage),#e8eeee 0);border-radius:50%;margin:14px auto;display:grid;place-items:center}
.coverage-ring>div{background:white;border-radius:50%;width:126px;height:126px;display:flex;flex-direction:column;align-items:center;justify-content:center}
.coverage-ring strong{font-size:26px}.coverage-ring small{font-size:12px;color:var(--muted)}
.metric-bar-row{display:grid;grid-template-columns:105px 1fr 20px;gap:9px;align-items:center;margin:10px 0;font-size:11px}
.metric-name{line-height:1.2}.metric-track{background:#ecf0f1;border-radius:7px;height:9px;overflow:hidden}
.metric-fill{height:100%;background:#29767b;border-radius:7px}
.domain-list>div{border-bottom:1px solid #edf0f0;display:flex;justify-content:space-between;padding:8px 0;font-size:13px}
.year-chart{display:flex;align-items:flex-end;gap:6px;height:96px;overflow:auto;padding-top:5px}
.year-bin{display:flex;flex:1;min-width:22px;flex-direction:column;align-items:center;justify-content:flex-end;height:100%;font-size:9px;color:var(--muted)}
.year-column{width:70%;background:#8badb0;border-radius:3px 3px 0 0;min-height:2px}
.year-label{white-space:nowrap}.year-count{font-weight:600}
.dashboard-controls{display:flex;gap:9px;flex-wrap:wrap}
.dashboard-controls input{flex:2;min-width:200px}.dashboard-controls select{flex:1;min-width:170px}
.heat-scroll{border:1px solid var(--line);border-radius:7px;overflow:auto;max-height:660px}
.heatmap-table{border-collapse:separate;border-spacing:0;width:100%;font-size:12px}
.heatmap-table th,.heatmap-table td{border-bottom:1px solid #ebeeee;padding:10px 9px;text-align:center}
.heatmap-table thead th{background:#f0f5f5;position:sticky;top:0;z-index:2;min-width:75px}
.heatmap-table tbody th{text-align:left;min-width:185px;font-weight:600}
.heatmap-table tbody th small{display:block;color:var(--muted);font-weight:400}
.heatmap-table td:nth-child(2){text-align:left}
.heatmap-table tbody tr:hover{background:#f3f9f8}
.heatcell.proven{background:#d4ebe6}.heatcell.proven a{display:flex;justify-content:center;align-items:center;min-height:25px}
.heatcell.unassessed{color:#bac4c5;background:#f5f7f7}
.cell-dot{background:#26776e;width:17px;height:17px;border-radius:4px;display:block}
.numeric{font-variant-numeric:tabular-nums;white-space:nowrap}
.review-status{font-size:11px;color:var(--muted);min-width:105px}
.legend{display:flex;align-items:center;gap:6px;font-size:11px;color:#67777a;flex-wrap:wrap}
.legend-square{display:inline-block;height:11px;width:11px;border-radius:3px;margin-left:7px}
.legend-square.proven{background:#26776e}.legend-square.unassessed{background:#e5eaea}
.pub-search{color:var(--muted);font-size:12px}.pub-search input{display:block;margin-top:5px}
.publication-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;max-height:740px;overflow:auto}
.paper{border:1px solid var(--line);border-radius:9px;padding:16px;background:#fff}
.paper-heading{display:flex;justify-content:space-between;gap:9px;align-items:center;font-weight:700;font-size:13px}
.paper-year{background:#e5eeee;color:#25646a;border-radius:4px;padding:2px 6px;font-size:11px}
.paper p{font-size:12px;line-height:1.5;margin:10px 0}
.paper-model{color:var(--muted)}
.paper-doi{font-size:11px;overflow-wrap:anywhere;color:#19646a}
.sr-only{position:absolute!important;width:1px;height:1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap}
@media(max-width:900px){.dash-summary-grid{grid-template-columns:1fr 1fr}.stat-grid{grid-template-columns:repeat(2,1fr)}}
@media(max-width:620px){.dash-summary-grid,.publication-grid{grid-template-columns:1fr}.stat-grid{grid-template-columns:repeat(2,minmax(0,1fr))}.dash-section{padding:15px}.dashboard-heading h2{font-size:1.35rem}}
"""
js = r"""
(function(){
const q=document.getElementById('heat-search');
const group=document.getElementById('heat-group');
const review=document.getElementById('heat-review');
const sort=document.getElementById('heat-sort');
const table=document.getElementById('heatmap-table');
const body=table.querySelector('tbody');
const rows=Array.from(body.querySelectorAll('tr'));
const count=document.getElementById('heat-count');
function refresh(){
 const term=q.value.trim().toLowerCase(),g=group.value,rv=review.value;
 const sorted=rows.slice().sort((a,b)=>{
   const k=sort.value;
   if(k==='score')return Number(b.dataset.score)-Number(a.dataset.score)||a.dataset.name.localeCompare(b.dataset.name);
   if(k==='papers')return Number(b.dataset.papers)-Number(a.dataset.papers)||a.dataset.name.localeCompare(b.dataset.name);
   if(k==='group')return a.dataset.group.localeCompare(b.dataset.group)||a.dataset.name.localeCompare(b.dataset.name);
   return a.dataset.name.localeCompare(b.dataset.name);
 });
 let visible=0;
 for(const row of sorted){
   const ok=(!term||row.textContent.toLowerCase().includes(term))
    &&(!g||row.dataset.group===g)&&(!rv||row.dataset.reviewed===rv);
   row.hidden=!ok;
   body.appendChild(row);
   if(ok)visible++;
 }
 count.textContent=visible+' of '+rows.length+' organisms shown';
}
[q,group,review,sort].forEach(el=>el.addEventListener('input',refresh));
refresh();
const paperInput=document.getElementById('pub-filter'),papers=Array.from(document.querySelectorAll('.paper'));
const publicationCount=document.getElementById('pub-count');
function filterPapers(){
 const needle=paperInput.value.toLowerCase().trim();
 let n=0;
 for(const paper of papers){
  const yes=!needle||paper.textContent.toLowerCase().includes(needle);
  paper.hidden=!yes;if(yes)n++;
 }
 publicationCount.textContent=n+' of '+papers.length+' organism–publication records shown';
}
paperInput.addEventListener('input',filterPapers);
filterPapers();
})();
"""
html = SITE.read_text(encoding="utf-8")
if 'id="dashboard"' in html:
    raise RuntimeError("Dashboard already present; rebuild site first")
if '<div id="figures">' not in html:
    raise RuntimeError("Expected generated phylogeny figure section")
html = html.replace('<div id="figures">', block + '<div id="figures">', 1)
html = html.replace('</style>', css + '\n</style>', 1)
html = html.replace('</body>', '<script>' + js + '</script></body>', 1)
html = html.replace('<a href="#figures">Phylogenies</a>',
                    '<a href="#dashboard">Dashboard</a> · '
                    '<a href="#research-heatmap">Heatmap</a> · '
                    '<a href="#publication-explorer">Publications</a> · '
                    '<a href="#figures">Phylogenies</a>', 1)
SITE.write_text(html, encoding="utf-8")
print("Dashboard generated with",len(taxa),"organisms,",
      len(recent),"unique organism–DOI records,",len(methods),"capability observations.")
