#!/usr/bin/env python3
"""Aggregate organism-matched PLOS research and unique first/corresponding authors."""

import argparse
from collections import defaultdict
import csv
import json
import re
from pathlib import Path
from xml.etree import ElementTree as ET

from collect_plos_author_roles import authorship
from rank_organism_researchers import (
    CORPUS, EXCLUSIONS, ORCID, RESEARCH_ARTICLE, REVIEW_TITLE, ROOT,
    evidence_text, matching_taxa, name_key, patterns,
)


DISEASE_ALIASES = {
    "Chagas disease": r"chagas(?:[’']s?)?(?: disease)?|american trypanosomiasis",
    "Human African trypanosomiasis": r"human african trypanosomiasis|sleeping sickness",
    "Schistosomiasis": r"schistosomiasis|bilharzia(?:sis)?|schistosoma",
    "Leishmaniasis": r"leishmaniasis|leishmania|kala[- ]azar",
    "Lymphatic filariasis": r"lymphatic filariasis|wuchereria bancrofti|brugia (?:malayi|timori)",
    "Onchocerciasis": r"onchocerciasis|river blindness|onchocerca volvulus",
    "Dengue": r"dengue",
    "Trachoma": r"trachoma|ocular chlamydia",
    "Leprosy": r"leprosy|hansen[’']s disease",
    "Tuberculosis": r"tuberculosis|mycobacterium tuberculosis",
    "Malaria": r"malaria|plasmodium",
    "Ascariasis": r"ascariasis|ascaris lumbricoides",
    "Trichuriasis": r"trichuriasis|trichuris trichiura|human whipworm",
    "Hookworm disease": r"hookworms?|necator americanus|ancylostoma duodenale|ancylostoma ceylanicum",
}


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jats-cache", type=Path, required=True)
    args = parser.parse_args()
    corpus = json.loads(CORPUS.read_text(encoding="utf-8"))
    taxa = read_csv(ROOT / "data/ntd_taxa.csv")
    patterns_by_taxon = patterns(taxa)
    exclusions = {(r["taxon"], r["doi"]) for r in read_csv(EXCLUSIONS)}
    matches = {}
    for work in corpus["records"]:
        names = matching_taxa(work, patterns_by_taxon, exclusions)
        if names:
            matches[work["d"]] = names

    credits = {}
    identifiers = defaultdict(set)
    for file in sorted(args.jats_cache.glob("*.xml")):
        root = ET.parse(file).getroot()
        for article in [root] if root.tag == "article" else root.findall("article"):
            doi, authors = authorship(article, include_first=True)
            if doi not in matches:
                continue
            credits[doi] = authors
            for author in authors:
                if ORCID.fullmatch(author["orcid"]):
                    identifiers[name_key(author["name"])].add(author["orcid"])

    if set(credits) != set(matches):
        raise SystemExit(f"Expected complete XML coverage, found {len(credits):,} of {len(matches):,} DOIs.")
    papers = defaultdict(set)
    first = defaultdict(set)
    corresponding = defaultdict(set)
    for doi, names in matches.items():
        for name in names:
            papers[name].add(doi)
        for author in credits[doi]:
            key = name_key(author["name"])
            orcid = author["orcid"]
            known = identifiers[key]
            if not ORCID.fullmatch(orcid) and len(known) > 1:
                continue
            identity = orcid if ORCID.fullmatch(orcid) else next(iter(known)) if known else key
            for name in names:
                if author["position"] == 0 or author["co_first"]:
                    first[name].add(identity)
                if author["corresponding"]:
                    corresponding[name].add(identity)

    result = {
        "as_of": corpus["status"]["as_of"], "matched_dois": len(matches),
        "organisms": {name: {"papers": len(papers[name]), "first": len(first[name]),
                             "corresponding": len(corresponding[name]),
                             "authors": len(first[name] | corresponding[name])}
                      for name in patterns_by_taxon},
        "diseases_2023": {},
    }
    disease_dois = {key: set() for key in DISEASE_ALIASES}
    disease_patterns = {key: re.compile(r"\b(?:" + value + r")\b", re.I)
                        for key, value in DISEASE_ALIASES.items()}
    for work in corpus["records"]:
        if work["y"] != 2023 or work["k"] != RESEARCH_ARTICLE or REVIEW_TITLE.search(work["t"]):
            continue
        text = work["t"] + "\n" + evidence_text(work["x"])
        for key, pattern in disease_patterns.items():
            if pattern.search(text):
                disease_dois[key].add(work["d"])
    result["diseases_2023"] = {disease: len(dois) for disease, dois in sorted(disease_dois.items())}
    destination = ROOT / "data/ntd_heatmap_publications.json"
    destination.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Matched {len(matches):,} PLOS NTD research papers across {len(patterns_by_taxon)} organism rows.")


if __name__ == "__main__":
    main()
