#!/usr/bin/env python3
"""Build source-linked NTD researcher profiles; chronology only from real papers."""
import csv,json,re
from pathlib import Path
from html import escape
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/"docs"/"researchers";OUT.mkdir(parents=True,exist_ok=True)
def read(name):
 with (ROOT/"data"/name).open(encoding="utf-8",newline="") as f:return list(csv.DictReader(f))
def E(x):return escape(str(x if x is not None else ""),quote=True)
def slug(s):return re.sub("[^a-z0-9]+","-",s.lower()).strip("-")
def a(title,url):
 return '<a href="'+E(url)+'" target="_blank" rel="noopener noreferrer">'+E(title)+'</a>' if url and url.startswith("https://") else ""
f=ROOT/"data/publications/openalex_snapshot.json"
snap=json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
counts={r["id"]:r["count"] for r in snap.get("plos",{}).get("authors",[])}
person_data={r["slug"]:r for r in snap.get("researcher_publications",[])}
people=[];programs=read("ntd_therapeutic_pipeline.csv");taxa={r["taxon"] for r in read("ntd_taxa.csv")}
milestones=read("ntd_researcher_milestones.csv")
for seed in read("ntd_researcher_seeds.csv"):
 d=person_data.get(seed["slug"],{})
 people.append({**seed,"author_id":d.get("author_id") or "","works":d.get("works") or [],
   "identity_status":d.get("identity_status") or "Not yet author-verified",
   "selection":"Editorial profile — therapeutic-research relevance"})
for r in snap.get("plos",{}).get("authors",[]):
 if len(people)>=31:break
 ident=r.get("id","")
 if not ident.startswith("https://openalex.org/A") or r.get("count",0)<10:continue
 if any(p["author_id"]==ident for p in people):continue
 people.append({"slug":"oa-"+ident.rsplit("/",1)[-1].lower(),"name":r.get("label",""),
   "institution":"Institution requires manual verification","institution_url":"","lab_url":"",
   "personal_url":"","research_focus":"Journal-leading author; specialty needs review",
   "organisms":"","curation_status":"Automatically selected; identity not independently confirmed",
   "author_id":ident,"works":[],"identity_status":"OpenAlex identifier; verify attribution",
   "selection":"Journal cohort — at least 10 indexed works"})
css="""
body{font:14px/1.55 system-ui,Arial,sans-serif;background:#f5f7f6;color:#22342f;margin:0}
main{max-width:1180px;margin:auto;padding:24px}a{color:#157065}
h1{font-size:35px}.card{border:1px solid #d7e4dd;border-radius:12px;background:white;padding:23px;margin:17px 0}
.note{font-size:12px;color:#697b74}.history{display:flex;gap:9px;overflow-x:auto}
.era{min-width:152px;flex:1;padding:10px;border:1px solid #c9dcd3;border-radius:8px;background:#f7fbf9}
.era ul{padding-left:17px}.era li{font-size:11px;margin:8px 0}
.directory{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}
.directory a{background:white;border:1px solid #d7e4dd;padding:14px;border-radius:8px}
@media(max-width:750px){.directory{grid-template-columns:1fr}}
"""
def doc(title,body):
 return '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+E(title)+'</title><style>'+css+'</style></head><body><main><nav><a href="../index.html">← Atlas</a> · <a href="../publications/index.html">NTD Publications</a> · <a href="index.html">Researchers</a></nav>'+body+'</main></body></html>'
directory=[]
for p in people:
 name=p["name"]
 species=[x.strip() for x in p.get("organisms","").split(";") if x.strip() in taxa]
 drugs=sorted({x["molecule"] for x in programs if x["taxon"] in species})
 sites=" · ".join(filter(None,[a("Institution",p.get("institution_url")),
  a("Research laboratory",p.get("lab_url")),a("Personal webpage",p.get("personal_url")),
  a("OpenAlex author record",p.get("author_id"))]))
 works=p["works"]; curated=[m for m in milestones if m["researcher_slug"]==p["slug"]]
 # Use dated curated publications even before OpenAlex ID resolution; annotate scope.
 # Do not double-count these papers as OpenAlex journal articles.
 periods=[]
 for lo,hi in [(2000,2004),(2005,2009),(2010,2014),(2015,2019),(2020,2024),(2025,2026)]:
  chosen=[w for w in works if lo<=int(w.get("year") or 0)<=hi]
  chosen=sorted(chosen,key=lambda w:-int(w.get("cited_by_count") or 0))[:3]
  selected=[m for m in curated if lo<=int(m["year"])<=hi]
  paper_links="".join('<li>'+a(str(m["year"])+" · "+m["publication_or_milestone"]+" — "+m["research_theme"],m["source_url"])+'</li>' for m in selected)
  paper_links+="".join('<li>'+a(str(w.get("year"))+" · "+w.get("title",""),w.get("doi") or w.get("id"))+'</li>' for w in chosen)
  periods.append('<div class="era"><strong>'+str(lo)+'–'+str(hi)+'</strong>'+('<ul>'+paper_links+'</ul>' if paper_links else '<p class="note">Not yet collected</p>')+'</div>')
 species_links=" · ".join('<a href="../organisms/'+slug(t)+'.html">'+E(t)+'</a>' for t in species)
 body='<h1>'+E(name)+'</h1><p>'+E(p.get("institution"))+'</p>'
 body+='<section class="card"><h2>Research focus and websites</h2><p>'+E(p.get("research_focus"))+'</p><p>'+sites+'</p>'
 body+='<p class="note">'+E(p.get("curation_status"))+' · '+E(p["selection"])+'</p>'
 body+='<p class="note">Author identity: '+E(p["identity_status"])+'</p>'
 body+='<p>PLOS NTD indexed works: <strong>'+E(counts.get(p["author_id"],"Not measured"))+'</strong></p></section>'
 body+='<section class="card"><h2>Organisms and therapeutic programs</h2><p>'+ (species_links or "Not curated")+'</p>'
 body+='<p>'+E(", ".join(drugs) or "No linked programs curated")+'</p>'
 body+='<p class="note">These are organism-associated compounds, not claims that the researcher discovered them.</p></section>'
 body+='<section class="card"><h2>Research-history publication map</h2>'
 body+='<p class="note">Curated examples of dated author publications plus available OpenAlex records, not a complete career bibliography. Milestones do not establish unique senior authorship or project leadership.</p>'
 body+=('<div class="history">'+''.join(periods)+'</div>' if works or curated else '<p class="note">Awaiting verified author-specific publication metadata.</p>')+'</section>'
 body+='<section class="card"><h2>Verified representative publications</h2>'
 for m in curated:
  body+='<p><small>'+E(m['year'])+' · '+E(m['organism'])+'</small> '+a(m['publication_or_milestone'],m['source_url'])+'</p>'
 body+='<h3>Additional OpenAlex publications (if available)</h3>'
 for w in sorted(works,key=lambda w:-int(w.get("year") or 0))[:15]:
  body+='<p><small>'+E(w.get("year"))+'</small> '+a(w.get("title",""),w.get("doi") or w.get("id"))+'</p>'
 body+='</section>'
 (OUT/(p["slug"]+".html")).write_text(doc(name+" | NTD Researcher",body),encoding="utf-8")
 directory.append('<a href="'+E(p["slug"])+'.html">'+E(name)+'<div class="note">'+E(p.get("institution"))+'</div></a>')
index='<h1>NTD Researcher Directory</h1><p class="note">Initial verified institutional cohort plus up to 25 top journal authors with at least 10 indexed publications when bibliometric data are available. Author identity must be confirmed.</p>'
index+='<div class="directory">'+''.join(directory)+'</div>'
(OUT/"index.html").write_text(doc("NTD Researchers",index),encoding="utf-8")
print("Generated",len(people),"researcher pages; snapshot available:",bool(snap))
