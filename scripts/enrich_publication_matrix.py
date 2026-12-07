#!/usr/bin/env python3
"""Enhance homepage matrix with sortable publication/burden/funding/pipeline columns.

Unmeasured indicators stay blank. A composite neglect score is calculated only
when aligned measurements exist; species within a disease are never treated
as independent disease-burden observations.
"""
import csv,json,math,re
from collections import Counter
from html import escape
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SITE=ROOT/"docs/index.html"
def read(name):
 with (ROOT/"data"/name).open(newline="",encoding="utf-8") as h:return list(csv.DictReader(h))
def E(x):return escape(str(x),quote=True)
def slug(x):return re.sub(r"[^a-z0-9]+","-",x.lower()).strip("-")
def integer(x):
 try:return int(x)
 except (ValueError,TypeError):return None
taxa=read("ntd_taxa.csv")
scores={r["taxon"]:r for r in read("ntd_neglect_inputs.csv")}
count=Counter(r["taxon"] for r in read("ntd_therapeutic_pipeline.csv"))
snapshot=ROOT/"data/publications/openalex_snapshot.json"
if not snapshot.exists():
 snapshot=ROOT/"data/publications/europepmc_counts.json"
pub=json.loads(snapshot.read_text(encoding="utf-8")).get("cross_journal_keyword_counts",{}) if snapshot.exists() else {}
assert len(taxa)==len(scores)==50
html=SITE.read_text(encoding="utf-8")
assert 'id="matrix"' in html and 'id="phylogeny"' in html
header='<th>Methods</th><th>Papers</th></tr>'
assert html.count(header)==1
html=html.replace(header,'<th title="2000 onward keyword-matched disease papers (not species-specific)">Research publications*</th>'
 '<th>Burden DALYs</th><th>R&D funding USD</th><th>Pipeline records</th>'
 '<th title="Requires all harmonized numeric inputs">Neglect index</th>'+header,1)
scored=0
for organism in taxa:
 name=organism["taxon"];record=scores[name]
 disease=organism["disease"]
 # The keyword series reports disease-level output, not necessarily exact species output.
 has_pubs=disease in pub
 publication_count=sum(int(r["count"]) for r in pub[disease]["annual"]) if has_pubs else None
 burden=integer(record.get("burden_dalys"))
 funding=integer(record.get("annual_rd_funding_usd"))
 pipelines=count[name]
 # Not computed for context/reference organisms or unverified date/scale data.
 valid=organism["status"]=="WHO NTD" and all(x is not None for x in (publication_count,burden,funding))
 score=None
 if valid:
  # Explicitly provisional pressure proxy, not a validated prioritization metric.
  score=round(100*math.log1p(max(0,burden))/(1+math.log1p(publication_count)+
      math.log1p(max(0,funding)/1e6)+math.log1p(pipelines)),2)
  scored+=1
 marker='href="organisms/'+slug(name)+'.html"'
 pos=html.find(marker,html.find('id="matrix"'))
 if pos<0:raise RuntimeError("Cannot locate matrix row "+name)
 start=html.rfind("<tr ",html.find('id="matrix"'),pos)
 stop=html.index("</tr>",pos)
 row=html[start:stop]
 tail=re.search(r'<td>\d+/6</td><td>\d+</td>$',row)
 if not tail:raise RuntimeError("Unexpected row structure "+name)
 cols='<td>'+(str(publication_count) if publication_count is not None else "—")+'</td>'
 cols+='<td>'+(format(burden,",") if burden is not None else "—")+'</td>'
 cols+='<td>'+(format(funding,",") if funding is not None else "—")+'</td>'
 cols+='<td>'+str(pipelines)+'</td>'
 cols+='<td>'+(str(score) if score is not None else "N/A")+'</td>'
 row=row[:tail.start()]+cols+row[tail.start():]
 for key,val in (("publications",publication_count),("burden",burden),("funding",funding),
                 ("pipeline",pipelines),("neglect",score)):
  row=row.replace('<tr ', '<tr data-'+key+'="'+(str(val) if val is not None else '')+'" ',1)
 html=html[:start]+row+html[stop:]
select='<option value="group">Organism group</option>'
assert html.count(select)==1
html=html.replace(select,select+
 '<option value="publications">Most research publications*</option>'
 '<option value="pipeline">Most drug-pipeline records</option>'
 '<option value="burden">Highest burden (DALYs)</option>'
 '<option value="funding">Most R&D funding</option>'
 '<option value="neglect">Highest neglect index (validated rows)</option>',1)
needle="if(by==='group')return a.dataset.group.localeCompare(b.dataset.group)||a.dataset.name.localeCompare(b.dataset.name);"
assert needle in html
html=html.replace(needle,needle+"""
      if(['publications','pipeline','burden','funding','neglect'].includes(by)){
        const missingA=a.dataset[by]==='',missingB=b.dataset[by]==='';
        return Number(missingA)-Number(missingB) ||
          Number(b.dataset[by])-Number(a.dataset[by]) ||
          a.dataset.name.localeCompare(b.dataset.name);
      }
""",1)
card=('<section class="card" id="research-publications" style="border-left:4px solid #238172">'
 '<span class="eyebrow">Bibliometrics and research gaps</span>'
 '<h2>NTD Research Publications</h2><p>Explore 2000–present disease-specific publication trends, '
 'PLOS journal author and institutional rankings, and researcher history maps.</p>'
 '<p><a href="publications/index.html"><strong>Explore publications →</strong></a> · '
 '<a href="researchers/index.html">Researchers and research-history maps</a></p>'
 '<p class="tree-note">*Research publications are disease-level keyword search counts, '
 'not per-organism attribution. Funding, burden and combined neglect score remain '
 'unscored until harmonized observations are available.</p></section>')
anchor='<section class="card" id="phylogeny">'
assert anchor in html
html=html.replace(anchor,card+anchor,1)
html=html.replace('<a href="index.html#directory">Organism directory</a>',
 '<a href="publications/index.html">NTD Research Publications</a> · '
 '<a href="researchers/index.html">Researchers</a> · '
 '<a href="index.html#directory">Organism directory</a>',1)
SITE.write_text(html,encoding="utf-8")
print("Enhanced matrix, 50 species, scored neglect index rows:",scored)
