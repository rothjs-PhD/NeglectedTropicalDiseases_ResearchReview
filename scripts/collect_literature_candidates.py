#!/usr/bin/env python3
"""Find *candidate* genetics, drug-development, and model-system papers for all included taxa.

Queries Europe PMC's published-literature index. This creates a review queue,
not evidence claims: hits can include tangential and non-experimental papers.
"""
import argparse
import csv
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data" / "ntd_taxa.csv"
CATEGORIES = {
    "genetics": '(CRISPR OR "RNA interference" OR RNAi OR mutagenesis OR transgenesis OR "gene editing" OR transfection)',
    "models": '("animal model" OR "organoid" OR "in vitro" OR "infection model" OR "cell culture" OR "in vivo")',
    "screening": '("genome-wide" OR "pooled screen" OR "functional genomics" OR essentiality OR "transposon sequencing")',
    "drug_discovery": '(drug OR inhibitor OR compound OR molecule) AND (lead OR discovery OR preclinical OR activity OR repurposing OR therapy OR treatment)',
    "drug_development": '("clinical trial" OR "phase 1" OR "phase 2" OR "phase 3" OR pharmacokinetics OR "drug candidate")',
    "biochemical_assays": '("enzyme assay" OR "biochemical screening" OR "purified enzyme" OR "recombinant protein" OR "kinase assay" OR "target-based")',
    "phenotypic_assays": '("high-content" OR "high-throughput screening" OR "phenotypic screen" OR "compound screen" OR "motility assay")'
}
DEVELOPMENT_TOPICS = {"drug_discovery", "drug_development", "biochemical_assays", "phenotypic_assays"}
SEARCH_ALIASES = {
    "Giardia duodenalis": ("Giardia lamblia", "Giardia intestinalis", "G. lamblia", "G. intestinalis"),
    "Cryptosporidium parvum": ("C. parvum",),
    "Cryptosporidium hominis": ("C. hominis",),
}
HISTORICAL_WINDOWS = ("[* TO 2009]", "[2010 TO 2019]", "[2020 TO *]")
BASE = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
FIELDS = ["taxon","topic","query","title","year","doi","pmid","source",
          "journal","europe_pmc_id","review_state","retrieved_utc"]

def get_articles(query, limit, retries=3):
    params = urllib.parse.urlencode({
        "query": query, "format": "json", "pageSize": limit,
        "resultType": "core", "sort": "FIRST_PDATE_D desc"
    })
    url = BASE + "?" + params
    for n in range(retries):
        try:
            req = urllib.request.Request(url, headers={
                "User-Agent": "NTDResearchAtlas/0.4 (literature-candidate-audit)"})
            with urllib.request.urlopen(req, timeout=35) as handle:
                data = json.load(handle)
            return data.get("resultList", {}).get("result", []), data["hitCount"]
        except (OSError, ValueError) as exc:
            if n == retries-1:
                raise RuntimeError(f"Europe PMC lookup failed: {query}") from exc
            time.sleep(n+1)

def run(limit, pause, output, backfill=False, only_taxa=()):
    with SOURCE.open(encoding="utf-8", newline="") as h:
        taxa = list(csv.DictReader(h))
    unknown = set(only_taxa) - {row["taxon"] for row in taxa}
    if unknown:
        raise ValueError(f"Unknown Atlas taxa: {', '.join(sorted(unknown))}")
    if only_taxa:
        taxa = [row for row in taxa if row["taxon"] in only_taxa]
    import datetime
    timestamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    rows = []
    failures = []
    coverage = []
    seen = set()
    for index, organism in enumerate(taxa, 1):
        taxon = organism["taxon"]
        for topic, terms in CATEGORIES.items():
            names = (taxon, *SEARCH_ALIASES.get(taxon, ()))
            if topic in DEVELOPMENT_TOPICS:
                names += tuple(part.strip() for part in organism["disease"].split(" / "))
            search = " OR ".join(f'TITLE_ABS:"{name}"' for name in dict.fromkeys(names) if name)
            base_query = f"({search}) AND ({terms})"
            windows = HISTORICAL_WINDOWS if backfill and topic in DEVELOPMENT_TOPICS else ("",)
            for window in windows:
                query = f"{base_query} AND PUB_YEAR:{window}" if window else base_query
                try:
                    results, total = get_articles(query, limit=limit)
                except RuntimeError as exc:
                    failures.append((taxon, topic, str(exc)))
                    results, total = [], None
                coverage.append((taxon, topic, query, total, len(results),
                                 "failed" if total is None else "capped" if total > len(results) else "retrieved", timestamp))
                for item in results:
                    doi = item.get("doi", "")
                    pmid = item.get("pmid", "")
                    identity = doi.casefold() or pmid or (item.get("source"), item.get("id"))
                    key = (taxon, topic, identity)
                    if key in seen:
                        continue
                    seen.add(key)
                    journal = item.get("journalInfo", {}).get("journal", {})
                    rows.append({
                        "taxon": taxon, "topic": topic, "query": query,
                        "title": item.get("title", ""), "year": item.get("pubYear", ""),
                        "doi": doi, "pmid": pmid, "source": item.get("source", ""),
                        "journal": journal.get("title", ""), "europe_pmc_id": item.get("id", ""),
                        "review_state": "Unreviewed candidate", "retrieved_utc": timestamp
                    })
                time.sleep(pause)
            print(f"{index:02d}/{len(taxa)} {taxon} [{topic}]", flush=True)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as h:
        writer = csv.DictWriter(h, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    with output.with_name("literature_search_coverage.csv").open("w", newline="", encoding="utf-8") as h:
        writer = csv.writer(h)
        writer.writerow(("taxon", "topic", "query", "total_matches", "retrieved", "retrieval_state", "retrieved_utc"))
        writer.writerows(coverage)
    if failures:
        error_path = output.with_name("literature_search_errors.tsv")
        error_path.write_text(
            "taxon\ttopic\terror\n" +
            "".join("\t".join(x) + "\n" for x in failures),
            encoding="utf-8"
        )
        print(f"WARNING: {len(failures)} query failures (see {error_path})")
    print(f"Wrote {len(rows)} candidates across {len(taxa)} organisms to {output}")
    return not failures

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--limit", type=int, default=5)
    p.add_argument("--pause", type=float, default=0.2)
    p.add_argument("--backfill", action="store_true", help="Search separate historical periods for therapeutic evidence")
    p.add_argument("--taxon", action="append", default=[], help="Limit to a named Atlas taxon, repeatable")
    p.add_argument("--output", type=Path, default=ROOT / "outputs" / "literature_candidates.csv")
    args = p.parse_args()
    if not 1 <= args.limit <= 25:
        p.error("--limit must be 1..25")
    if not run(args.limit, args.pause, args.output, args.backfill, args.taxon):
        raise SystemExit("Some searches failed: candidate set is incomplete")
