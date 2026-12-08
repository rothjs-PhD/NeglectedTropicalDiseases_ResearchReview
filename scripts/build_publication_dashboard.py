#!/usr/bin/env python3
"""Publish journal bibliography and 2000+ disease trend explorer from dated snapshot."""
import csv,json
from pathlib import Path
from html import escape
R=Path(__file__).resolve().parents[1]; OUT=R/"docs"/"publications";OUT.mkdir(parents=True,exist_ok=True)
source=R/"data/publications/openalex_snapshot.json"
if not source.exists():
 source=R/"data/publications/europepmc_counts.json"
S=json.loads(source.read_text(encoding="utf-8")) if source.exists() else {}
if S and not S.get("as_of"):raise ValueError("Snapshot requires retrieval timestamp")
cohort=S.get("plos",{})
annual=sorted(cohort.get("annual",[]),key=lambda x:int(x["year"]))
authors=sorted(cohort.get("authors",[]),key=lambda x:-int(x["count"]))
institutions=sorted(cohort.get("institutions",[]),key=lambda x:-int(x["count"]))
metrics=cohort.get("author_metrics",{})
metric_authors=metrics.get("authors",[])
collabs=metrics.get("collaborations",[])

diseases=S.get("cross_journal_keyword_counts",{})
def E(x):return escape(str(x if x is not None else ""),quote=True)
def rank(items):
 if not items:return '<p class="warn">Awaiting source-resolved OpenAlex author/institution counts. No rankings estimated.</p>'
 maxval=max(1,max(int(x["count"]) for x in items[:30]))
 return ''.join('<div class="bar"><span title="'+E(r.get("label"))+'">'+E(r.get("label"))+'</span>'
  '<div class="track"><div class="fill" style="width:'+str(round(int(r["count"])/maxval*100))+'%"></div></div>'
  '<strong>'+str(r["count"])+'</strong></div>' for r in items[:30])
def metric_rank(rows,key,label):
 if not rows:return '<p class="warn">Awaiting full-corpus, source-resolved OpenAlex metrics.</p>'
 positive=sorted((r for r in rows if int(r.get(key,0))>0),
                 key=lambda r:(-int(r.get(key,0)),r.get("label","")))[:30]
 if not positive:return '<p>No matching indexed publications in this cohort.</p>'
 maxval=max(1,int(positive[0][key]))
 return ''.join('<div class="bar"><a href="https://openalex.org/'+E(r["id"].rsplit("/",1)[-1])+
  '" target="_blank" rel="noopener noreferrer">'+E(r.get("label"))+'</a>'+
  '<div class="track"><div class="fill" style="width:'+str(round(int(r[key])/maxval*100))+
  '%"></div></div><strong>'+E(r[key])+'</strong></div>' for r in positive)
def collab_rank(rows):
 if not rows:return '<p class="warn">Awaiting journal coauthorship network data.</p>'
 return '<ol class="collabs">'+''.join('<li><a href="https://openalex.org/'+E(r["author_a_id"].rsplit("/",1)[-1])+'">'+
  E(r["author_a"])+'</a> + <a href="https://openalex.org/'+E(r["author_b_id"].rsplit("/",1)[-1])+'">'+
  E(r["author_b"])+'</a>: <strong>'+E(r["shared_works"])+'</strong> shared journal papers</li>'
  for r in rows[:30])+'</ol>'

people=[]
with (R/"data/ntd_researcher_seeds.csv").open(encoding="utf-8",newline="") as f:people=list(csv.DictReader(f))
css="""
body{font:14px/1.6 system-ui,Arial,sans-serif;margin:0;color:#25362f;background:#f5f7f6}
.wrap{max-width:1300px;margin:auto;padding:27px}a{color:#126d61}
h1{font-size:clamp(28px,4vw,42px)}h2{font-size:23px}
.card{background:white;border:1px solid #dbe7e1;border-radius:12px;padding:24px;margin:16px 0}
.warn{background:#fff9e8;border-left:4px solid #b8a15c;padding:14px}
.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:17px}
.bar{display:grid;grid-template-columns:155px 1fr 60px;align-items:center;gap:10px;padding:7px 0;font-size:12px}
.track{background:#edf1ef;height:11px;border-radius:6px}.fill{height:100%;background:#278273;border-radius:6px}
.note{color:#647975;font-size:12px}.collabs{padding-left:25px;line-height:1.9}.bar>a{overflow-wrap:anywhere}select,input{border:1px solid #b0c6bf;border-radius:7px;padding:9px;background:white;max-width:100%}
svg{display:block;width:100%;height:270px}
@media(max-width:850px){.grid{grid-template-columns:1fr}}
"""
js=r"""
(()=>{
const D=JSON.parse(document.getElementById('pub-json').textContent),opt=document.getElementById('pub-select');
const result=document.getElementById('pub-chart'),sub=document.getElementById('chart-sub');
function render(){
 const key=opt.value,source=key==='journal'?D.plos:D.diseases[key]?.annual||[];
 if(!source.length){result.innerHTML='<div class="warn">A dated bibliographic snapshot has not yet been collected for this series.</div>';sub.textContent='';return}
 const years=key==='journal'?Array.from({length:20},(_,i)=>2007+i):Array.from({length:27},(_,i)=>2000+i);
 const vals=years.map(yr=>({year:yr,count:Number(source.find(r=>Number(r.year)===yr)?.count||0)}));
 const max=Math.max(1,...vals.map(r=>r.count));
 const px=i=>45+i/(vals.length-1)*870,py=n=>220-200*n/max;
 const path=vals.map((p,i)=>(i?'L':'M')+px(i).toFixed(1)+','+py(p.count).toFixed(1)).join(' ');
 const ticks=vals.filter(v=>v.year%5===0||v.year===2026).map(v=>{
  const x=px(v.year-years[0]);return '<text x="'+x+'" y="247" text-anchor="middle" font-size="12" fill="#647975">'+v.year+'</text>'
 }).join('');
 const dots=vals.map((v,i)=>'<circle cx="'+px(i)+'" cy="'+py(v.count)+'" r="3.5" fill="#18776a"><title>'+v.year+': '+v.count+' indexed works</title></circle>').join('');
 result.innerHTML='<svg viewBox="0 0 940 270" role="img" aria-label="Annual publication trend"><path d="M45 20V220H915" fill="none" stroke="#90aaa0"/>'+
 '<text x="4" y="20" font-size="11">'+max+'</text><path d="'+path+'" stroke="#18776a" stroke-width="2.5" fill="none"/>'+dots+ticks+'</svg>';
 sub.textContent=key==='journal'?'PLOS NTD indexed journal works, 2007–2026':
  key+' — cross-journal keyword search, 2000–2026 (not a complete disease bibliography)';
}
opt.addEventListener('input',render);render();
 document.querySelectorAll('[data-rank]').forEach(group=>{
  const input=group.querySelector('input');
  input.addEventListener('input',()=>{
   const text=input.value.toLowerCase().trim();
   group.querySelectorAll('.bar').forEach(row=>{row.hidden=!row.textContent.toLowerCase().includes(text)});
  });
 });
})();
"""
series={"plos":annual,"diseases":diseases}
encoded=json.dumps(series,ensure_ascii=False).replace("</","<\\/")
options='<option value="journal">PLOS Neglected Tropical Diseases</option>'
options+=''.join('<option value="'+E(name)+'">'+E(name)+' (cross-journal)</option>' for name in sorted(diseases))
count=sum(int(r["count"]) for r in annual) if S else None
body='<nav><a href="../index.html">← NTD Research Atlas</a> · <a href="../researchers/index.html">Researcher directory</a></nav>'
body+='<h1>NTD Research Publications</h1><p>Explore scientific publications, authors, affiliations and organism research trends from 2000 onward.</p>'
body+='<div class="warn"><strong>Important cohort distinction:</strong> PLOS Neglected Tropical Diseases began publication in 2007; '
body+='cross-journal disease-keyword counts extend to 2000 and do not constitute an exhaustive disease bibliography. These series must not be combined.</div>'
body+='<section class="card"><h2>Annual research activity</h2><p class="note">Source retrieved (Europe PMC counts or OpenAlex metadata): '+E(S.get("as_of") or "No dated snapshot imported")+'</p>'
body+='<p><strong>PLOS journal indexed records:</strong> '+E(count if count is not None else "Not collected")+'</p>'
body+='<select id="pub-select">'+options+'</select><p id="chart-sub" class="note"></p><div id="pub-chart"></div></section>'
body+='<div class="grid"><section class="card"><h2>Top publishing authors</h2><p class="note">Unique full-counted journal works per OpenAlex author ID; not fractional credit.</p>'+'<div data-rank="author"><input aria-label="Filter authors" placeholder="Filter author names" type="search">'+rank(authors)+'</div></section>'
body+='<section class="card"><h2>Top institutions</h2><p class="note">Full-counted journal-paper affiliations; not locations of field studies.</p>'+'<div data-rank="institution"><input aria-label="Filter institution names" placeholder="Filter institutions" type="search">'+rank(institutions)+'</div></section></div>'
body+='<section class="card" id="research-contributions"><h2>Who is publishing what?</h2>'
body+='<p>Metrics refer exclusively to the OpenAlex-indexed <em>PLOS Neglected Tropical Diseases</em> journal cohort. '
body+='Counts are based on unique indexed works, not citations, grants, intellectual leadership, or verified development programs.</p>'
body+='<p class="note">Full-corpus works scanned: '+E(metrics.get("works_scanned") if metrics else "Not collected")+'. '
body+='Author identities are OpenAlex-disambiguated but may still require manual validation. '
body+='First/last positions are byline positions; last author is <strong>not</strong> equivalent to verified senior or corresponding author. '
body+='Drug-development associated works are a transparent <strong>title keyword proxy</strong> and may contain false positives and negatives.</p>'
body+='<div class="grid"><section><h3>First-listed author publications</h3>'+metric_rank(metric_authors,"first","first")+'</section>'
body+='<section><h3>Last-listed author publications</h3>'+metric_rank(metric_authors,"last","last")+'</section>'
body+='<section><h3>Drug-discovery title keyword publications</h3>'+metric_rank(metric_authors,"drug_title","drug_title")+'</section>'
body+='<section><h3>Overall full-corpus author productivity</h3>'+metric_rank(metric_authors,"total","total")+'</section></div></section>'
body+='<section class="card" id="research-collaborations"><h2>Research collaboration network</h2>'
body+='<p class="note">Ranked pairs of OpenAlex author IDs appearing on at least two shared PLOS NTD journal papers. '
body+='This is a coauthorship measure, not evidence of joint funding, direct laboratory collaboration or therapeutic-development partnership. '
body+='The network is limited to the 200 most prolific cohort authors.</p>'
body+=collab_rank(collabs)+'</section>'
body+='<section class="card"><h2>Researcher profiles and histories</h2>'
body+='<p>Initial institutional profiles plus publication-ranked authors if the bibliometric snapshot is available.</p>'
body+='<p><a href="../researchers/index.html"><strong>Explore researcher directory and research-history maps →</strong></a></p></section>'
body+='<section class="card"><h2>Research-neglect index</h2>'
body+='<p>We will combine verified publications, WHO/GBD disease burden, G-FINDER R&D funding, and stage-adjusted therapeutic-pipeline activity only for aligned disease entities and years.</p>'
body+='<p class="note">Missing data are not zero and no composite ranking is computed until all core dimensions are validated. The homepage evidence matrix includes sortable comparison columns.</p>'
body+='<p><a href="https://www.who.int/teams/control-of-neglected-tropical-diseases/global-report-on-neglected-tropical-diseases-2026">WHO disease burden</a> · <a href="https://gfinderdata.impactglobalhealth.org/">G-FINDER funding</a></p></section>'
body+='<script type="application/json" id="pub-json">'+encoded+'</script><script>'+js+'</script>'
html='<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>NTD Research Publications</title><style>'+css+'</style></head><body><main class="wrap">'+body+'</main></body></html>'
(OUT/"index.html").write_text(html,encoding="utf-8")
print("Publication dashboard built; dated snapshot present:",bool(S),"journal years",len(annual))
