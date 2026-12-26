#!/usr/bin/env python3
"""Publish a self-contained article-level explorer from the validated PLOS corpus.

No synthetic article counts: without imported JATS records the page explicitly
shows an acquisition-needed state. Separate from existing aggregate dashboard.
"""
import csv
import json
from collections import defaultdict
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
DB=ROOT/"data/publications/ntd_corpus.sqlite"
OUT=ROOT/"docs/publications"
OUT.mkdir(parents=True,exist_ok=True)

records=[]
status={"article_count":0,"fulltext_parsed":0,"abstracts":0,"publisher_inventory_count":0,"publisher_coverage_pct":None}
if DB.exists():
    from plos_corpus import connect,report
    with connect(DB) as con:
        status=report(con)
        authorships = defaultdict(list)
        for doi, name, orcid in con.execute(
            """SELECT au.doi,a.original_name,a.orcid FROM authorships au
            JOIN authors a ON au.author_id=a.author_id ORDER BY au.doi,au.position"""
        ):
            authorships[doi].append((name, orcid))
        affiliations = defaultdict(set)
        for doi, text in con.execute(
            """SELECT aa.doi,f.affiliation_text FROM authorship_affiliations aa
            JOIN affiliations f ON aa.affiliation_id=f.affiliation_id"""
        ):
            affiliations[doi].add(text)
        for doi,title,year,typ,abstr,fulltext in con.execute(
            "SELECT doi,title,year,article_type,abstract,fulltext_available FROM articles ORDER BY year DESC,doi"):
            byline = authorships[doi]
            record = {"d":doi,"t":title,"y":year,"k":typ or "Unspecified",
                      "a":[name for name, _ in byline],"x":abstr or "","f":bool(fulltext)}
            if len(record["x"]) == 1200:
                record["abstractComplete"] = True
            if any(orcid for _, orcid in byline):
                record["orcids"] = [orcid for _, orcid in byline]
            if doi in affiliations:
                record["affiliations"] = sorted(affiliations[doi])
            records.append(record)
# Explicitly publish no cached/invented data if SQLite acquisition hasn't run.
# Keep the last validated, publisher-derived export when a normal site build
# runs without the large local SQLite corpus (e.g. GitHub Pages CI).
previous=OUT/"corpus-index.json"
if not DB.exists() and previous.exists():
    old=json.loads(previous.read_text(encoding="utf-8"))
    if old.get("status",{}).get("article_count",0)>0:
        records=old["records"]
        status=old["status"]
(OUT/"corpus-index.json").write_text(json.dumps({"status":status,"records":records},
    ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")

with (ROOT / "data/ntd_taxa.csv").open(encoding="utf-8", newline="") as taxa:
    organism_pages = {}
    for row in csv.DictReader(taxa):
        taxon = row["taxon"]
        filename = taxon.lower().replace(" ", "-") + ".html"
        if (ROOT / "docs/organisms" / filename).is_file():
            organism_pages[taxon] = "../organisms/" + filename
(OUT / "landscape-taxa.json").write_text(
    json.dumps(organism_pages, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)

html=r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>PLOS NTD Complete Article Corpus | Research Atlas</title>
<style>
:root{font-family:system-ui,-apple-system,sans-serif;color:#30343a;background:#f6f7f8}
*{box-sizing:border-box}
main{max-width:1450px;margin:auto;padding:24px}
a{color:#4b515a}
h1{font-size:clamp(25px,3.5vw,39px)}
p{line-height:1.65}
.card{background:#fff;border:1px solid #e8eaed;border-radius:12px;padding:21px;margin:16px 0}
.meta{color:#585f68;font-size:13px}
.metrics{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px}
.metric{padding:16px;background:#f2f3f5;border-radius:9px}
.metric b{display:block;font-size:26px}
.filters{display:grid;grid-template-columns:2fr 1fr 1fr;gap:12px}
input,select{width:100%;padding:11px;border:1px solid #b7bbc1;border-radius:7px;background:white}
table{width:100%;border-collapse:collapse;font-size:13px}
th{text-align:left;background:#f2f3f5;position:sticky;top:0}
td,th{border-bottom:1px solid #e8eaed;padding:11px;vertical-align:top}
td:first-child{min-width:70px} td:nth-child(2){min-width:270px}
#article-table{overflow-x:auto}
button{cursor:pointer;border:1px solid #b7bbc1;background:#f6f7f8;padding:9px 15px;border-radius:7px}
button:disabled{opacity:.45;cursor:default}
.warn{padding:15px;border-left:4px solid #b69948;background:#fff9e9}
.tag{font-size:11px;background:#eef0f2;padding:3px 6px;border-radius:4px}
@media(max-width:800px){.metrics{grid-template-columns:repeat(2,minmax(0,1fr))}.filters{grid-template-columns:1fr}}
</style></head><body><main>
<nav><a href="../index.html">← Atlas home</a> · <a href="index.html">Research publications overview</a> · <a href="landscape.html">Journal research landscape</a> · <a href="../researchers/index.html">Researcher profiles</a> · <a href="../resources.html">Resources</a></nav>
<h1>PLOS Neglected Tropical Diseases — Article Corpus</h1>
<p>Explore individual articles from the journal's launch in 2007 onward. The inventory comes from the PLOS publisher index. The full-text metric shows how many records have parsed publisher XML.</p>
<div class="metrics">
 <div class="metric"><span class="meta">Imported articles</span><b id="article-count">—</b></div>
 <div class="metric"><span class="meta">Publisher inventory matches</span><b id="coverage">—</b></div>
 <div class="metric"><span class="meta">Abstracts available</span><b id="abstracts">—</b></div>
 <div class="metric"><span class="meta">Full-text XML parsed</span><b id="fulltext">—</b></div>
</div>
<div class="card"><h2>Article Explorer</h2>
<p class="meta">Results below reflect currently ingested publisher records. Authors are raw byline names. The <a href="landscape.html">research landscape</a> provides first-pass organism and research labels from titles and available abstracts.</p>
<div class="filters">
 <label>Search title, DOI, author or abstract<input id="search" type="search" placeholder="Try leishmaniasis, genetic screen, or author name"></label>
 <label>Year<select id="year"><option value="">All years</option></select></label>
 <label>Publisher article type<select id="type"><option value="">All types</option></select></label>
</div>
<p id="result-count" class="meta" aria-live="polite"></p>
<div id="article-table"><table><thead><tr><th>Year</th><th>Publication</th><th>Authors</th><th>Article type</th><th>Full text</th></tr></thead><tbody id="rows"></tbody></table></div>
<p><button id="prev" type="button">Previous</button> <span id="page" class="meta"></span> <button id="next" type="button">Next</button></p>
</div>
<div class="card"><h2>Scope and methodological status</h2>
<p>The article DOI is the primary key. Corrections and editorials remain separate journal entries. The publisher's article type appears here. The research landscape links inferred labels to their supporting journal records.</p>
<p class="meta">Primary source: <a href="https://plos.org/text-and-data-mining/">PLOS text and data mining</a>.
Acquisition software: <a href="https://github.com/PLOS/allofplos">PLOS allofplos</a>.
Underlying bibliography is published only after source ingestion and a completeness audit.</p>
</div></main>
<script>
(async ()=>{
const fmt=n=>Number(n||0).toLocaleString();
const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const data=await fetch("corpus-index.json").then(r=>{if(!r.ok)throw Error("Corpus index missing");return r.json()});
const s=data.status,all=data.records||[];
document.getElementById("article-count").textContent=fmt(s.article_count);
document.getElementById("coverage").textContent=s.publisher_coverage_pct==null?"Not audited":s.publisher_coverage_pct+"%";
document.getElementById("abstracts").textContent=fmt(s.abstracts);
document.getElementById("fulltext").textContent=fmt(s.fulltext_parsed);
const year=document.getElementById("year"),type=document.getElementById("type");
[...new Set(all.map(x=>x.y).filter(Boolean))].sort((a,b)=>b-a).forEach(v=>year.add(new Option(v,v)));
[...new Set(all.map(x=>x.k))].sort().forEach(v=>type.add(new Option(v,v)));
let page=0,filtered=all;const size=30;
function render(){
const q=document.getElementById("search").value.toLowerCase().trim(),yr=year.value,kind=type.value;
filtered=all.filter(x=>(!yr||String(x.y)===yr)&&(!kind||x.k===kind)&&
(!q||[x.t,x.d,x.x,...x.a].join(" ").toLowerCase().includes(q)));
const last=Math.max(0,Math.ceil(filtered.length/size)-1);page=Math.min(page,last);
document.getElementById("result-count").textContent=fmt(filtered.length)+" matching source-backed articles"+(all.length?"":" — publisher corpus not imported yet");
document.getElementById("rows").innerHTML=filtered.slice(page*size,(page+1)*size).map(x=>"<tr><td>"+esc(x.y)+"</td><td><a target='_blank' rel='noopener' href='https://doi.org/"+encodeURIComponent(x.d)+"'>"+esc(x.t)+"</a><div class='meta'>"+esc(x.d)+"</div></td><td>"+esc(x.a.join("; "))+"</td><td>"+esc(x.k)+"</td><td>"+(x.f?"XML parsed":"Not parsed")+"</td></tr>").join("");
document.getElementById("page").textContent="Page "+(page+1)+" / "+(last+1);
document.getElementById("prev").disabled=page===0;
document.getElementById("next").disabled=page>=last;
if(!all.length&&!document.getElementById("pending")){
const msg=document.createElement("p");msg.id="pending";msg.className="warn";
msg.textContent="No complete article corpus has been imported yet. This page intentionally shows no fabricated publication counts; run the publisher XML ingestion pipeline to populate it.";
document.getElementById("article-table").before(msg);
}
}
for(const el of [document.getElementById("search"),year,type])el.addEventListener("input",()=>{page=0;render()});
document.getElementById("prev").onclick=()=>{page=Math.max(0,page-1);render()};
document.getElementById("next").onclick=()=>{page++;render()};
render();
})().catch(e=>{document.getElementById("result-count").textContent="Corpus explorer unavailable: "+e.message});
</script></body></html>"""
(OUT/"corpus.html").write_text(html,encoding="utf-8")
print("Built publication corpus explorer:",len(records),"records")
