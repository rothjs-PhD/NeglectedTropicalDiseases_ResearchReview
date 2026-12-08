#!/usr/bin/env python3
"""Reproducible OpenAlex metadata snapshot for NTD Publications.

Two deliberately distinct cohorts:
1. PLOS Neglected Tropical Diseases: all indexed journal works, beginning with
   the journal's launch in 2007 (no PLOS NTD publications exist in 2000-2006).
2. Cross-journal disease-keyword searches: 2000-current, NON-EXHAUSTIVE and
   NOT interchangeable with the precisely journal-scoped PLOS cohort.

Exports aggregated counts and selected real bibliographic metadata, never
fabricated rankings. Set OPENALEX_API_KEY to run; no key -> exit cleanly with
a clear configuration error. Output is a provenance-dated JSON snapshot.
"""
import argparse,csv,datetime,json,os,re,time,urllib.parse,urllib.request
from collections import Counter,defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
BASE="https://api.openalex.org"
TODAY=datetime.datetime.now(datetime.timezone.utc)
END_YEAR=TODAY.year
PLOS_ISSN="1935-2735"
START=2000
STOP=END_YEAR
USER_AGENT="NTD-Research-Atlas/1.0 (bibliometric research; GitHub Pages)"
DISEASE_TERMS={
 "Chagas disease":'"Chagas disease"',
 "Schistosomiasis":"schistosomiasis",
 "Leishmaniasis":"leishmaniasis",
 "Cryptosporidiosis":"cryptosporidiosis",
 "Onchocerciasis":"onchocerciasis",
 "Lymphatic filariasis":'"lymphatic filariasis"',
 "Eumycetoma":"eumycetoma",
 "Dengue":"dengue",
 "Chikungunya":"chikungunya",
 "Human African trypanosomiasis":'"sleeping sickness"',
 "Buruli ulcer":'"Buruli ulcer"',
 "Leprosy":"leprosy",
 "Echinococcosis":"echinococcosis",
 "Trachoma":"trachoma",
 "Yaws":"yaws",
 "Rabies":"rabies",
 "Soil-transmitted helminthiases":'"soil transmitted helminth"',
 "Scabies":"scabies",
 "Foodborne trematodiases":'"foodborne trematodiasis"',
 "Dracunculiasis":"dracunculiasis",
 "Taeniasis / cysticercosis":"neurocysticercosis",
}
def load_csv(path):
 with path.open(encoding="utf-8",newline="") as f:return list(csv.DictReader(f))
class Client:
 def __init__(self,key):
  if not key:raise ValueError("OPENALEX_API_KEY is required; add it as an Actions secret")
  self.key=key;self.calls=0
 def get(self,endpoint,**params):
  params["api_key"]=self.key
  url=BASE+endpoint+"?"+urllib.parse.urlencode(params)
  for retry in range(5):
   try:
    req=urllib.request.Request(url,headers={"User-Agent":USER_AGENT})
    with urllib.request.urlopen(req,timeout=45) as fh:data=json.load(fh)
    self.calls+=1
    time.sleep(0.11)
    return data
   except Exception as exc:
    if retry==4:raise RuntimeError(f"OpenAlex query failed for {endpoint}: {exc}") from exc
    time.sleep(2**retry)
def idpart(x):
 return x.rsplit("/",1)[-1] if x else ""
def normalize_work(w):
 return {
  "id":w.get("id",""),"title":w.get("title") or w.get("display_name") or "",
  "year":w.get("publication_year"),"doi":w.get("doi") or "",
  "cited_by_count":w.get("cited_by_count") or 0,
  "source":((w.get("primary_location") or {}).get("source") or {}).get("display_name") or "",
  "authors":[{"id":a.get("author",{}).get("id",""),"name":a.get("author",{}).get("display_name","")} for a in (w.get("authorships") or [])],
 }
def distinct(seq):return list(dict.fromkeys(seq))
def best_author(client,name):
 result=client.get("/authors",search=name,per_page=10)
 exact=[a for a in result.get("results",[]) if a.get("display_name","").casefold()==name.casefold()]
 # Refuse ambiguous author matches: a wrong assignment is worse than no biography.
 if len(exact)!=1:return None,"Ambiguous OpenAlex author match; curation required"
 return exact[0],"Name match only; verify OpenAlex ID and affiliation before treating as identity-confirmed"
# Transparent, conservative TITLE-only proxy. This is not a validated NLP classifier.
DRUG_TITLE = re.compile(
 r"\\b(?:drug|drugs|inhibitor|inhibitors|antiparasitic|anthelmintic|medicinal chemistry|"
 r"compound|compounds|small.molecule|lead optimization|target validation|"
 r"drug discovery|drug resistance|chemotherapeutic|pharmacokinetic|"
 r"high.throughput screening|phenotypic screening)\\b", re.I)
def journal_author_metrics(client, cohort_filter):
 """Read the complete indexed journal corpus; count each work once per unique author ID.

 Position is an authorship-order proxy, not corresponding author or independent PI status.
 Drug relevance is a title keyword proxy, not a validated therapeutic article census.
 Collaborations are repeated shared-paper coauthorships, not formal lab partnerships.
 """
 stats=defaultdict(Counter);names={};pairs=Counter()
 cursor="*";observed=0
 while cursor:
  response=client.get("/works",filter=cohort_filter,per_page=200,cursor=cursor,
      select="id,title,publication_year,authorships")
  works=response.get("results",[])
  for w in works:
   observed+=1
   title=w.get("title") or ""
   drug=bool(DRUG_TITLE.search(title))
   valid={}
   for a in w.get("authorships") or []:
    obj=a.get("author") or {};aid=obj.get("id")
    if aid:valid[aid]=a;names[aid]=obj.get("display_name") or aid
   for aid,a in valid.items():
    st=stats[aid];st["total"]+=1
    if a.get("author_position")=="first":st["first"]+=1
    if a.get("author_position")=="last":st["last"]+=1
    if drug:st["drug_title"]+=1
   # Store collaboration edges for authors from the same indexed journal work.
   ids=sorted(valid)
   for i,aid in enumerate(ids):
    for other in ids[i+1:]:
     pairs[(aid,other)]+=1
  cursor=(response.get("meta") or {}).get("next_cursor")
  print(f"OpenAlex journal authorship scan: {observed} works",flush=True)
 ranked=sorted(stats,key=lambda a:(-stats[a]["total"],a))[:200]
 records=[{"id":a,"label":names[a],**dict(stats[a])} for a in ranked]
 top=set(ranked)
 edges=[{"author_a_id":a,"author_a":names[a],"author_b_id":b,"author_b":names[b],
         "shared_works":n} for (a,b),n in pairs.items() if a in top and b in top and n>=2]
 edges.sort(key=lambda x:(-x["shared_works"],x["author_a_id"],x["author_b_id"]))
 return {"works_scanned":observed,"authors":records,"collaborations":edges[:200],
   "classification":"Title keyword proxy; no abstract/full-text validation",
   "authorship":"OpenAlex author_position first/last; neither corresponds necessarily to corresponding or senior author",
   "collaboration":"Shared PLOS NTD journal papers; not evidence of formal collaborations"}

def main(key,out):
 client=Client(key)
 # Locate exactly by ISSN; fail rather than silently selecting a different PLOS journal.
 res=client.get("/sources",filter=f"issn:{PLOS_ISSN}",per_page=20)
 sources=[r for r in res.get("results",[]) if "neglected tropical diseases" in r.get("display_name","").lower()]
 if len(sources)!=1:raise RuntimeError(f"Expected one PLOS NTD source for ISSN {PLOS_ISSN}; found {len(sources)}")
 source=sources[0];sid=idpart(source["id"])
 cohort_filter=f"primary_location.source.id:{sid},from_publication_date:2000-01-01,to_publication_date:{STOP}-12-31"
 def grouping(**kwargs):
  result=client.get("/works",per_page=200,**kwargs)
  # Grouping potentially >200 buckets, but ranking explicitly limited to top 200.
  return [{"id":v.get("key",""),"label":v.get("key_display_name") or v.get("key",""),"count":v.get("count",0)} for v in result.get("group_by",[])]
 years=grouping(filter=cohort_filter,group_by="publication_year")
 author_groups=grouping(filter=cohort_filter,group_by="authorships.author.id")
 institution_groups=grouping(filter=cohort_filter,group_by="authorships.institutions.id")
 authorship_metrics=journal_author_metrics(client,cohort_filter)
 # Group_bys count works per unique author/institution ID; no fractional attribution.
 def pagination(filter_expr,limit=250):
  all_work=[];cursor="*"
  while len(all_work)<limit:
   r=client.get("/works",filter=filter_expr,per_page=min(100,limit-len(all_work)),
                cursor=cursor,sort="-cited_by_count")
   all_work.extend(normalize_work(w) for w in r.get("results",[]))
   cursor=(r.get("meta") or {}).get("next_cursor")
   if not cursor:break
  return all_work
 top_journal=pagination(cohort_filter,300)
 # Non-exhaustive cross-journal searches, with exact query transparency per disease.
 disease_counts={}
 for label,query in DISEASE_TERMS.items():
  r=client.get("/works",search=query,
      filter=f"from_publication_date:2000-01-01,to_publication_date:{STOP}-12-31",
      group_by="publication_year",per_page=200)
  disease_counts[label]={"query":query,"annual":[
    {"year":int(g["key"]),"count":int(g["count"])}
    for g in r.get("group_by",[]) if str(g.get("key","")).isdigit()]}
 seeds=load_csv(ROOT/"data"/"ntd_researcher_seeds.csv")
 researchers=[]
 for r in seeds:
  a,status=best_author(client,r["name"])
  works=[]
  if a:
   aid=idpart(a["id"])
   works=pagination(f"author.id:{aid},from_publication_date:2000-01-01,to_publication_date:{STOP}-12-31",100)
  researchers.append({"slug":r["slug"],"author_id":a.get("id") if a else "",
   "identity_status":status,"works":works})
 result={"as_of":TODAY.strftime("%Y-%m-%dT%H:%M:%SZ"),
  "method":"OpenAlex journal-matched indexed works and independent disease keyword searches",
  "source":{"id":source.get("id"),"name":source.get("display_name"),"issn":PLOS_ISSN},
  "plos":{"annual":[{"year":int(x["id"]),"count":x["count"]} for x in years if str(x["id"]).isdigit()],
          "authors":author_groups,"institutions":institution_groups,
          "author_metrics":authorship_metrics,
          "top_cited_work_sample":top_journal},
  "cross_journal_keyword_counts":disease_counts,
  "researcher_publications":researchers,
  "limitations":["PLOS NTD journal launched in 2007: counts 2000–2006 are not zero within a 2000-era journal cohort but not applicable.",
    "Cross-journal title/abstract search is a keyword proxy, with synonyms, search false positives, and incomplete indexing.",
    "Groupings are full-counted, not fractional. Author and institution attribution depend on OpenAlex disambiguation.",
    "Seed researchers are editorial profiles, not bibliometrically ranked. Verify same-name author identity.",
    "Cited-work sample is top-cited subset, NOT the whole PLOS article corpus.",
    "Last-listed author is an authorship-order proxy, NOT a corresponding/senior author identification.",
    "Drug-discovery classification uses title keywords only and has false positives and negatives.",
    "Coauthorship counts shared PLOS journal papers, not formal collaborations."]}
 out.parent.mkdir(parents=True,exist_ok=True)
 out.write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
 print(f"Wrote real OpenAlex metadata to {out}; API calls: {client.calls}")
if __name__=="__main__":
 p=argparse.ArgumentParser()
 p.add_argument("--output",type=Path,default=ROOT/"data"/"publications"/"openalex_snapshot.json")
 args=p.parse_args()
 main(os.getenv("OPENALEX_API_KEY",""),args.output)
