#!/usr/bin/env python3
"""Render evidence-linked publication genealogy figures on researcher pages.

Tree design follows the supplied Van Voorhis research-genealogy poster:
parallel research lineages, dated linked nodes, intra-branch continuation lines,
and a separate recent-publication endpoint for each branch. Research activity
is NEVER inferred from publication recency.
"""
import csv,re,math,textwrap
from html import escape
from pathlib import Path
from collections import defaultdict
ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/"docs/researchers"
def rows(name):
 with (ROOT/"data"/name).open(newline="",encoding="utf-8") as f:return list(csv.DictReader(f))
def E(x):return escape(str(x if x is not None else ""),quote=True)
def slug(s):return re.sub(r"[^a-z0-9]+","-",s.lower()).strip("-")
data=rows("ntd_research_genealogy.csv")
original=rows("ntd_researcher_milestones.csv")
seeds=rows("ntd_researcher_seeds.csv")
known={x["researcher_slug"] for x in data}
# For investigators without extensive fully reconstructed branch histories,
# reuse their independently curated publications with explicit "theme" nodes.
for r in original:
 if r["researcher_slug"] in known:continue
 data.append({"researcher_slug":r["researcher_slug"],"year":r["year"],
              "milestone":r["publication_or_milestone"],
              "branch":r["research_theme"],"subtheme":r["organism"],
              "documented_endpoint":"Published research contribution; current activity not established",
              "source_url":r["source_url"]})
by=defaultdict(list)
for r in data:by[r["researcher_slug"]].append(r)
def fit_lines(text,width=28,limit=3):
 wrap=textwrap.wrap(text,width=width,break_long_words=False)
 if len(wrap)>limit:wrap=wrap[:limit-1]+[wrap[limit-1][:width-2]+"…"]
 return wrap
def svg_genealogy(records):
 group=defaultdict(list)
 for r in records:group[r["branch"]].append(r)
 branches=list(group.items())
 for _,items in branches:items.sort(key=lambda x:(int(x["year"]),x["milestone"]))
 wcol=266; margin=28; header=114; unit=126
 maxrows=max(len(items) for _,items in branches)
 width=max(700,margin*2+len(branches)*wcol)
 height=header+(maxrows+1)*unit+120
 out=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
      f'width="{width}" height="{height}" role="img" aria-label="Historical publication genealogy with {len(branches)} research branches" '
      'style="display:block;width:100%;height:auto">']
 out.append('<defs><marker id="genealogy-arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto">'
            '<path d="M1,1L7,4L1,7" fill="none" stroke="#517f75" stroke-width="1.5"/></marker></defs>')
 out.append(f'<text x="{margin}" y="26" font-size="18" font-weight="750" fill="#1b4e45">'
            'PUBLICATION-DERIVED RESEARCH GENEALOGY</text>')
 out.append(f'<text x="{margin}" y="48" font-size="12" fill="#5c7069">'
            'Solid arrows follow documented papers in the same research theme; time intervals are schematic, not calibrated.</text>')
 for col,(name,items) in enumerate(branches):
  x=margin+col*wcol
  out.append(f'<rect x="{x}" y="64" rx="6" width="{wcol-14}" height="42" fill="#234f4b"/>')
  for i,line in enumerate(fit_lines(name,width=29,limit=2)):
   out.append(f'<text x="{x+9}" y="{81+i*15}" font-size="12" font-weight="700" fill="#fff">{E(line)}</text>')
  for i,r in enumerate(items):
   y=header+i*unit; recent=int(r["year"])>=2025
   if i:
    out.append(f'<path d="M{x+123} {y-26} V{y-7}" stroke="#517f75" '
               'stroke-width="1.8" fill="none" marker-end="url(#genealogy-arrow)"/>')
   fill="#e2f3e8" if recent else "#f5f8f6"
   border="#398467" if recent else "#c2d7ce"
   out.append(f'<a href="{E(r["source_url"])}" target="_blank" rel="noopener noreferrer">')
   out.append(f'<rect x="{x+2}" y="{y}" width="{wcol-18}" height="95" rx="7" fill="{fill}" '
              f'stroke="{border}" stroke-width="1.5"/>')
   out.append(f'<text x="{x+11}" y="{y+18}" font-size="12" font-weight="750" fill="#246555">{E(r["year"])}</text>')
   lines=fit_lines(r["milestone"],width=32,limit=3)
   for j,line in enumerate(lines):
    out.append(f'<text x="{x+11}" y="{y+37+j*15}" font-size="11.3" font-weight="600" fill="#203831">{E(line)}</text>')
   out.append(f'<text x="{x+11}" y="{y+88}" font-size="10" fill="#386b5b">Open publication ↗</text>')
   out.append('</a>')
  last=items[-1]
  ty=header+(len(items))*unit+8
  out.append(f'<rect x="{x+2}" y="{ty}" width="{wcol-18}" height="95" rx="7" fill="#f3f0ed" stroke="#c7c5bb" stroke-dasharray="4 3"/>')
  out.append(f'<text x="{x+11}" y="{ty+18}" font-size="11" font-weight="750" fill="#6e544c">LATEST OBSERVED ENDPOINT</text>')
  out.append(f'<text x="{x+11}" y="{ty+35}" font-size="12" fill="#423e39">{E(last["year"])}</text>')
  for j,line in enumerate(fit_lines(last["documented_endpoint"],width=31,limit=3)):
   out.append(f'<text x="{x+11}" y="{ty+53+j*13}" font-size="10.5" fill="#4c5550">{E(line)}</text>')
 out.append('</svg>')
 return "".join(out),len(branches)
style="""
.genealogy-figure{border:1px solid #c9dbd3;border-radius:12px;padding:15px;background:#fff;margin:16px 0}
.genealogy-scroll{overflow-x:auto;max-width:100%;border-radius:8px}
.genealogy-scroll svg{min-width:700px;max-width:none}
.genealogy-figure figcaption{font-size:12px;color:#526960;margin:10px 0}
.genealogy-status{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:9px;margin:15px 0}
.genealogy-status>div{border:1px solid #d1e2d9;border-radius:8px;background:#f9fbf9;padding:12px;font-size:12px}
.genealogy-status b{display:block;color:#205e50}
@media(max-width:750px){.genealogy-status{grid-template-columns:1fr}}
"""
n=0
for r in seeds:
 person=r["slug"];selected=by.get(person,[])
 if not selected:continue
 path=DEST/(person+".html")
 doc=path.read_text(encoding="utf-8")
 chart,cols=svg_genealogy(selected)
 branch=defaultdict(list)
 for x in selected:branch[x["branch"]].append(x)
 status='<div class="genealogy-status">'
 for name,items in branch.items():
  last=max(items,key=lambda x:int(x["year"]))
  status+='<div><b>'+E(name)+'</b>Latest selected publication: '+E(last["year"])+'. '+E(last["documented_endpoint"])+'.'
  status+=' <a href="'+E(last["source_url"])+'" target="_blank" rel="noopener noreferrer">Source paper</a></div>'
 status+='</div>'
 figure=('<figure class="genealogy-figure" id="research-genealogy">'
 '<div class="genealogy-scroll">'+chart+'</div>'
 '<figcaption><strong>How to read:</strong> Each column is an observed research theme, with source-linked publications in chronological order. '
 'A line indicates chronological continuity within a theme—not proven project inheritance. '
 'Green nodes indicate papers published in 2025–2026; green is not a claim of funding, active drug development, approval or a clinical stage. '
 'Latest observed endpoint means the most recent selected publication, not the current status of a project. '
 'This is selective publication evidence, not a complete authorship graph.</figcaption>'
 +status+'</figure>')
 anchor='<section class="card"><h2>Research-history publication map</h2>'
 if anchor not in doc:raise RuntimeError("Missing existing history panel for "+person)
 doc=doc.replace(anchor,'<section class="card"><h2>Research history and project lineages</h2>'
   '<p class="note">Branching figure inspired by the source-linked Van Voorhis research poster, adapted to each investigator’s curated publications.</p>'
   +figure+'<h3>Publication chronology by period</h3>',1)
 doc=doc.replace('</style>',style+'</style>',1)
 path.write_text(doc,encoding="utf-8")
 n+=1
print(f"Added source-linked publication genealogy figures to {n} researcher profiles.")
