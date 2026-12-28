#!/usr/bin/env python3
"""ClinicalTrials.gov v2 drug/biologic trial discovery for the 50-organism NTD Atlas.

This is a CANDIDATE REVIEW QUEUE, not a verified drug-program or stage table.
Disease-level search matches are NOT evidence for a named pathogen species.
Never import these results automatically into ntd_therapeutic_pipeline.csv.
"""
import argparse
import csv
import datetime
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
BASE="https://clinicaltrials.gov/api/v2/studies"
FIELDS=["taxon","disease_query","trial_id","title","phase","study_status",
        "last_updated","intervention_type","intervention","trial_link",
        "curation_status","retrieved_utc"]
REVIEW=["taxon","disease_query","search_status","unreviewed_interventions",
        "retrieved_utc"]

def get_json(params,retries=3):
    url=BASE+"?"+urllib.parse.urlencode(params)
    for attempt in range(retries):
        try:
            req=urllib.request.Request(url,headers={
                "User-Agent":"NTD-Atlas-clinical-trial-discovery/1.0"})
            with urllib.request.urlopen(req,timeout=40) as stream:
                return json.load(stream)
        except (ValueError,OSError) as exc:
            if attempt==retries-1:
                raise RuntimeError(f"Trial API query failed: {params}") from exc
            time.sleep(2*(attempt+1))

def search(disease,max_studies=100):
    results=[]
    token=None
    # Bound retrieval: enough for reviewable discovery, never silently imply completeness.
    for _ in range(3):
        params={"query.cond":disease,"pageSize":min(max_studies,100),
                "format":"json"}
        if token:
            params["pageToken"]=token
        response=get_json(params)
        results.extend(response.get("studies",[]))
        token=response.get("nextPageToken")
        if not token or len(results)>=max_studies:
            break
    return results[:max_studies],bool(token)

def main(limit,pause,output):
    with (ROOT/"data"/"ntd_taxa.csv").open(encoding="utf-8",newline="") as handle:
        organisms=[row for row in csv.DictReader(handle) if row["include"].casefold()=="yes"]
    stamp=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    cache={}
    queue=[];review=[];errors=[]
    for idx,row in enumerate(organisms,1):
        name=row["taxon"]
        disease=row["disease"].split(" / ")[0].strip()
        if "reference" in disease.lower():
            review.append(dict(taxon=name,disease_query=disease,
                search_status="Not searched: research comparator",unreviewed_interventions=0,retrieved_utc=stamp))
            continue
        if disease not in cache:
            try:
                cache[disease]=search(disease,limit)
            except RuntimeError as exc:
                cache[disease]=([],False)
                errors.append((name,disease,str(exc)))
            time.sleep(pause)
        studies,truncated=cache[disease]
        n=0
        for study in studies:
            prot=study.get("protocolSection",{})
            design=prot.get("designModule",{})
            # Trials list Drug/Biological interventions by name; procedures are excluded.
            interventions=prot.get("armsInterventionsModule",{}).get("interventions",[])
            nct=prot.get("identificationModule",{}).get("nctId","")
            status=prot.get("statusModule",{})
            for intervention in interventions:
                t=intervention.get("type","")
                if t not in ("DRUG","BIOLOGICAL","COMBINATION_PRODUCT"):
                    continue
                n+=1
                queue.append(dict(taxon=name,disease_query=disease,trial_id=nct,
                    title=prot.get("identificationModule",{}).get("briefTitle",""),
                    phase=";".join(design.get("phases",[])),
                    study_status=status.get("overallStatus",""),
                    last_updated=status.get("studyLastUpdatePostDateStruct",{}).get("date",""),
                    intervention_type=t,
                    intervention=intervention.get("name",""),
                    trial_link="https://clinicaltrials.gov/study/"+nct,
                    curation_status="UNREVIEWED: disease match, not species evidence",
                    retrieved_utc=stamp))
        review.append(dict(taxon=name,disease_query=disease,
            search_status="Retrieved up to limit; incomplete pagination" if truncated else "Candidate retrieval complete for query",
            unreviewed_interventions=n,retrieved_utc=stamp))
        print(f"{idx}/{len(organisms)} {name}: {n} unreviewed interventions",flush=True)
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.open("w",newline="",encoding="utf-8") as handle:
        w=csv.DictWriter(handle,fieldnames=FIELDS);w.writeheader();w.writerows(queue)
    with output.with_name("trial_search_coverage.csv").open("w",newline="",encoding="utf-8") as handle:
        w=csv.DictWriter(handle,fieldnames=REVIEW);w.writeheader();w.writerows(review)
    if errors:
        output.with_name("trial_search_errors.tsv").write_text(
            "taxon\tdisease\terror\n"+"".join("\t".join(row)+"\n" for row in errors),
            encoding="utf-8")
    print(f"Captured {len(queue)} unreviewed intervention rows; {len(review)} taxa assessed at query level.")
    if errors:
        raise SystemExit(f"{len(errors)} failed ClinicalTrials.gov queries; see trial_search_errors.tsv")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--limit",type=int,default=100)
    p.add_argument("--pause",type=float,default=0.25)
    p.add_argument("--output",type=Path,default=ROOT/"outputs"/"trial_candidates_unreviewed.csv")
    args=p.parse_args()
    if not 1<=args.limit<=300:
        p.error("--limit must be 1..300")
    main(args.limit,args.pause,args.output)
