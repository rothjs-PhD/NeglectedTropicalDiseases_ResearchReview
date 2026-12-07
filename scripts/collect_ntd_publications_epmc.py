#!/usr/bin/env python3
"""Europe PMC counts-only snapshot: 2000–present NTD cross-journal search.

Does NOT provide author or institution disambiguation; OpenAlex is used for that.
Uses ISSN 1935-2735 for the PLOS journal and TITLE_ABS text matching for
disease series. Data are actual observed indexed hit counts, not estimated.
"""
import datetime,json,time,urllib.parse,urllib.request
from pathlib import Path
from collect_ntd_publications import DISEASE_TERMS,PLOS_ISSN,STOP
ROOT=Path(__file__).resolve().parents[1]
URL="https://www.ebi.ac.uk/europepmc/webservices/rest/search"
def count(query):
 params=urllib.parse.urlencode({"query":query,"format":"json","pageSize":1})
 url=URL+"?"+params
 for retry in range(4):
  try:
   request=urllib.request.Request(url,headers={"User-Agent":"NTD-Research-Atlas/1.0"})
   with urllib.request.urlopen(request,timeout=30) as f:data=json.load(f)
   if "hitCount" not in data:raise ValueError("Europe PMC response missing hitCount")
   time.sleep(.12)
   return int(data["hitCount"])
  except (ValueError,OSError) as exc:
   if retry==3:raise RuntimeError("Europe PMC request failed: "+query) from exc
   time.sleep(2**retry)
def main():
 journal=[]
 for year in range(2007,STOP+1):
  # ISSN is a less ambiguous source selector than a journal spelling.
  q=f"ISSN:{PLOS_ISSN} AND PUB_YEAR:{year}"
  n=count(q);journal.append({"year":year,"count":n})
  print(f"PLOS NTD ISSN {year}: {n}",flush=True)
 if max(x["count"] for x in journal)==0:
  raise RuntimeError("PLOS journal ISSN query returned all zero, refusing empty snapshot")
 diseases={}
 for disease,term in DISEASE_TERMS.items():
  counts=[]
  for year in range(2000,STOP+1):
   q=f"TITLE_ABS:{term} AND PUB_YEAR:{year}"
   counts.append({"year":year,"count":count(q)})
  diseases[disease]={"query":"TITLE_ABS:"+term,"annual":counts}
  print(f"{disease}: {sum(x['count'] for x in counts)} keyword-matched items",flush=True)
 payload={
  "as_of":datetime.datetime.now(datetime.timezone.utc).isoformat(),
  "method":"Europe PMC ISSN-scoped journal counts and TITLE_ABS year-by-year keyword counts",
  "source":{"name":"PLOS Neglected Tropical Diseases","issn":PLOS_ISSN},
  "plos":{"annual":journal,"authors":[],"institutions":[]},
  "cross_journal_keyword_counts":diseases,
  "limitations":["European/biomedical index coverage is not identical to the publisher catalog or OpenAlex.",
  "PLOS NTD started in 2007; earlier years are not applicable.",
  "Keyword disease searches are not exhaustive, can include false positives, and are not species-specific.",
  "Author/institution rankings require OpenAlex source with disambiguated IDs."]}
 out=ROOT/"data/publications/europepmc_counts.json"
 out.parent.mkdir(parents=True,exist_ok=True)
 out.write_text(json.dumps(payload,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
 print("Wrote",out)
if __name__=="__main__":
 import argparse
 p=argparse.ArgumentParser()
 p.add_argument("--smoke-test",action="store_true")
 args=p.parse_args()
 if args.smoke_test:
  journal=count(f"ISSN:{PLOS_ISSN} AND PUB_YEAR:2020")
  disease=count("TITLE_ABS:schistosomiasis AND PUB_YEAR:2020")
  if not journal or not disease:
   raise RuntimeError(f"Unexpected empty Europe PMC source query: journal={journal}, disease={disease}")
  print("Europe PMC query smoke test passed",journal,disease)
 else:main()
