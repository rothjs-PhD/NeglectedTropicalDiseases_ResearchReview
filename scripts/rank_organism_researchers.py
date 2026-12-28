#!/usr/bin/env python3
"""Build auditable, species-scoped PLOS NTD author summaries."""

import argparse
from collections import Counter, defaultdict
import csv
from datetime import date, datetime
import gzip
import json
from pathlib import Path
import re
import unicodedata
from zoneinfo import ZoneInfo

from plos_landscape_labels import journal_labels

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "docs/publications/corpus-index.json"
RANKINGS = ROOT / "docs/publications/organism-author-rankings.json"
EXCLUSIONS = ROOT / "data/ntd_organism_paper_exclusions.csv"
AUTHOR_ROLES = CORPUS.parent / "organism-author-roles.json.gz"
RESEARCH_ARTICLE = "Research Article"
RESEARCH_OBJECTIVES = (
    "Descriptive molecular research",
    "Mechanistic discovery",
    "Therapeutic development or evaluation",
)
REVIEW_TITLE = re.compile(r"\bsystematic review\b|\bmeta[- ]analysis\b|\bscoping review\b", re.I)
ORCID = re.compile(r"\d{4}-\d{4}-\d{4}-\d{3}[\dX]")
DOI_PREFIX = "10.1371/journal.pntd."

# Include only aliases that support the Atlas taxon's scope. Genus-only and
# broader disease labels (e.g. malaria, leishmaniasis) do not imply a species.
ALIASES = {
    "Dengue virus": r"dengue|denv(?:[- ]?[1-4])?",
    "Chikungunya virus": r"chikungunya|chikv",
    "Yellow fever virus": r"yellow fever|yfv",
    "Rabies lyssavirus": r"rabies(?: virus)?|rabv",
    "Trypanosoma cruzi": r"chagas(?:[’']s?)?(?: disease)?|american trypanosomiasis",
    "Trypanosoma brucei": r"human african trypanosomiasis|sleeping sickness|t\. brucei|"
                           r"trypanosoma (?:b\.? )?(?:gambiense|rhodesiense)",
    "Entamoeba histolytica": r"amoebic liver abscess|amebic liver abscess",
    "Giardia duodenalis": r"giardiasis|giardia (?:lamblia|intestinalis)|g\. (?:lamblia|intestinalis)",
    "Toxoplasma gondii": r"toxoplasmosis",
    "Echinococcus granulosus": r"cystic echinococcosis|hydatid(?: disease|osis)",
    "Echinococcus multilocularis": r"alveolar echinococcosis",
    "Clonorchis sinensis": r"clonorchiasis",
    "Taenia solium": r"(?:neuro)?cysticercosis",
    "Onchocerca volvulus": r"onchocerciasis|river blindness",
    "Dracunculus medinensis": r"dracunculiasis|guinea[- ]worm(?: disease)?",
    "Strongyloides stercoralis": r"strongyloidiasis",
    "Sarcoptes scabiei": r"scabies|sarcoptic mange",
    "Tunga penetrans": r"tungiasis",
    "Mycobacterium ulcerans": r"buruli ulcer",
    "Mycobacterium leprae": r"leprosy|hansen[’']s disease",
    "Mycobacterium tuberculosis": r"pulmonary tuberculosis|drug[- ](?:sensitive|susceptible|resistant) tuberculosis|"
                                  r"tuberculosis|m\.\s*tuberculosis|mtb",
    "Chlamydia trachomatis": r"trachoma",
    "Treponema pallidum": r"yaws",
    "Burkholderia pseudomallei": r"melioidosis",
}
SECTION = re.compile(r"\b(background|introduction|methods?(?: and (?:findings|results))?|"
                     r"materials and methods|methodology(?:/principal findings)?|findings|results|"
                     r"objectives?|aims?|conclusions?(?:/significance)?|author summary)\s*:", re.I)
FOCAL = re.compile(r"\b(we\s+(?:aimed|analy[sz]ed|assessed|characteri[sz]ed|compared|conducted|"
                   r"detected|determined|enrolled|evaluated|examined|found|identified|investigated|"
                   r"measured|observed|performed|report(?:ed)?|sequenced|studied|tested|used)|"
                   r"this study\s+(?:aimed|assessed|evaluated|examined|investigated)|"
                   r"(?:samples|isolates|patients|participants)\s+(?:were|with))\b", re.I)


def patterns(taxa):
    by_name = {}
    for row in taxa:
        taxon = row["taxon"]
        genus, species = taxon.split(" ", 1)
        abbreviation = re.escape(genus[0]) + r"\.\s*" + re.escape(species)
        terms = [re.escape(taxon), abbreviation]
        if taxon in ALIASES:
            terms.append(ALIASES[taxon])
        by_name[taxon] = re.compile(r"(?<!\w)(?:" + "|".join(terms) + r")(?!\w)", re.I)
    return by_name


def evidence_text(abstract):
    chunks = SECTION.split(abstract or "")
    if len(chunks) > 1:
        texts = [part for label, part in zip(chunks[1::2], chunks[2::2])
                 if re.match(r"method|material|finding|result|objective|aim", label, re.I)]
        return " ".join(texts)
    sentences = re.split(r"(?<=[!?])\s+|(?<=\.)\s+(?=[A-Z][a-z]+\s)", abstract or "")
    return " ".join(sentence for sentence in sentences if FOCAL.search(sentence))


def name_key(name):
    # Retain initials as supplied and ignore punctuation/diacritics.
    text = unicodedata.normalize("NFKD", name.casefold())
    return "".join(char for char in text if char.isalnum())


def byline_match(target, names):
    """Find a unique published byline for a known author on the same DOI."""
    normalized = name_key(target)
    exact = [name for name in names if name_key(name) == normalized]
    if len(exact) == 1:
        return exact[0]
    target_parts = [name_key(part) for part in target.split()]
    if len(target_parts) < 2:
        return None
    compatible = []
    for name in names:
        parts = [name_key(part) for part in name.split()]
        if len(parts) < 2 or parts[-1] != target_parts[-1]:
            continue
        first, other = parts[0], target_parts[0]
        if first == other or (min(len(first), len(other)) == 1 and first[0] == other[0]):
            compatible.append(name)
    return compatible[0] if len(compatible) == 1 else None



def crossref_names(work):
    grouped = defaultdict(set)
    for author in work.get("author", []):
        name = " ".join(author.get(key) or "" for key in ("given", "family")).strip()
        identifier = (author.get("ORCID") or "").rsplit("/", 1)[-1]
        if name and ORCID.fullmatch(identifier):
            grouped[name_key(name)].add(identifier)
    return grouped


def normalized_date(value, year):
    try:
        day = date.fromisoformat((value or "")[:10])
    except ValueError:
        return ""
    return day.isoformat() if day.year == year else ""


def matching_taxa(work, by_taxon, exclusions):
    if work["k"] != RESEARCH_ARTICLE or not work["y"] or REVIEW_TITLE.search(work["t"]):
        return []
    doi, title = work["d"], work["t"]
    abstract = evidence_text(work["x"])
    return [taxon for taxon, pattern in by_taxon.items()
            if (taxon, doi) not in exclusions and (pattern.search(title) or pattern.search(abstract))]


def build(corpus, taxa, crossref, dates, openalex_ranking, roles, exclusions=frozenset()):
    all_works = corpus["records"]
    by_taxon = patterns(taxa)
    labels = journal_labels([
        {key: work[key] for key in ("d", "t", "x", "k")}
        for work in all_works if work["k"] == RESEARCH_ARTICLE
    ])
    selected = {doi for doi, tags in labels.items()
                if any(objective in RESEARCH_OBJECTIVES for objective in tags["objectives"])}
    all_names = defaultdict(Counter)
    orcids_by_name = defaultdict(set)
    per_work_orcids = {}
    by_doi = {work["d"]: work for work in all_works}
    for author in openalex_ranking["top"]:
        if len(author["orcids"]) != 1:
            continue
        identifier = author["orcids"][0]
        for suffix in author["dois"]:
            doi = DOI_PREFIX + suffix
            work = by_doi.get(doi)
            if not work:
                continue
            matched = byline_match(author["name"], work["a"])
            if matched:
                per_work_orcids.setdefault((doi, name_key(matched)), set()).add(identifier)

    for work in all_works:
        doi = work["d"]
        hints = crossref_names(crossref.get(doi, {}))
        for index, name in enumerate(work["a"]):
            key = name_key(name)
            same_work = hints.get(key, set()) | per_work_orcids.get((doi, key), set())
            publisher_ids = work.get("orcids") or []
            if index < len(publisher_ids) and ORCID.fullmatch(publisher_ids[index] or ""):
                same_work.add(publisher_ids[index])
            if same_work:
                per_work_orcids[(doi, key)] = same_work
                orcids_by_name[key].update(same_work)

    # Role-specific ORCIDs are direct source evidence for name variants.
    for doi, entries in roles.items():
        for entry in entries:
            identifier = entry.get("orcid") or ""
            if not ORCID.fullmatch(identifier):
                continue
            work = by_doi.get(doi)
            byline = byline_match(entry["name"], work["a"]) if work else None
            key = name_key(byline or entry["name"])
            per_work_orcids.setdefault((doi, key), set()).add(identifier)
            orcids_by_name[key].add(identifier)

    authored = defaultdict(lambda: defaultdict(list))
    org_counts = Counter()
    role_coverage = Counter()
    matched_dois = set()
    date_count = 0
    latest_year = max(row["y"] for row in all_works if row["y"])
    snapshot_date = datetime.fromisoformat(corpus["status"]["as_of"]).astimezone(
        ZoneInfo("America/New_York")).date()
    start_day = 28 if (snapshot_date.month, snapshot_date.day) == (2, 29) else snapshot_date.day
    recent_start = snapshot_date.replace(year=snapshot_date.year - 5, day=start_day)
    for work in all_works:
        if work["d"] not in selected:
            continue
        matches = matching_taxa(work, by_taxon, exclusions)
        if not matches:
            continue
        org_counts.update(matches)
        matched_dois.add(work["d"])
        title, doi, year = work["t"], work["d"], work["y"]
        if doi not in roles:
            continue
        role_coverage.update(matches)
        publication_date = normalized_date(dates.get(doi), year)
        if not publication_date:
            parts = crossref.get(doi, {}).get("published", {}).get("date-parts", [[]])[0]
            if len(parts) == 3 and parts[0] == year:
                publication_date = f"{parts[0]:04}-{parts[1]:02}-{parts[2]:02}"
        date_count += bool(publication_date)
        article = {"doi": doi, "title": title, "year": year, "date": publication_date}
        byline = defaultdict(set)
        for entry in roles[doi]:
            role_names = set()
            if entry["co_first"]:
                role_names.add("Co-first author")
            if entry["corresponding"]:
                role_names.add("Corresponding author")
            name = byline_match(entry["name"], work["a"]) or entry["name"]
            key = name_key(name)
            if not key or not role_names:
                continue
            identifier = entry.get("orcid") or ""
            identifiers = ({identifier} if ORCID.fullmatch(identifier) else
                           per_work_orcids.get((doi, key)) or orcids_by_name.get(key, set()))
            if len(identifiers) > 1:
                continue
            identity = next(iter(identifiers)) if identifiers else key
            byline[identity].update(role_names)
            all_names[identity][name] += 1
        for taxon in matches:
            for identity, author_roles in byline.items():
                authored[taxon][identity].append({**article, "roles": sorted(author_roles)})

    def limit(entries, start_date=None):
        ranking = []
        for identity, works in entries.items():
            subset = [work for work in works if start_date is None or
                      (start_date.isoformat() <= work["date"] <= snapshot_date.isoformat())]
            if not subset:
                continue
            ordered = sorted(subset, key=lambda article: (article["year"], article["date"], article["doi"]))
            name = sorted(all_names[identity], key=lambda label: (
                -all_names[identity][label], label.casefold(), label))[0]
            latest = ordered[-1]
            ranking.append({"name": name, "count": len(ordered), "latest": latest,
                            "orcid": identity if ORCID.fullmatch(identity) else None,
                            "dois": [article["doi"] for article in reversed(ordered)]})
        ranking.sort(key=lambda row: (-row["count"], -row["latest"]["year"],
                    row["name"].casefold(), row["orcid"] or ""))
        return ranking[:5]

    return {
        "as_of": corpus["status"]["as_of"], "first_year": min(row["y"] for row in all_works if row["y"]),
        "latest_year": latest_year, "recent_start": recent_start.isoformat(), "snapshot_date": snapshot_date.isoformat(),
        "crossref_matches": sum(row["d"] in crossref for row in all_works), "dated_matched_articles": date_count,
        "ranking_basis": "documented_co_first_or_corresponding",
        "research_objectives": RESEARCH_OBJECTIVES, "matched_dois": len(matched_dois),
        "organisms": {taxon: {"count": org_counts[taxon], "role_coverage": role_coverage[taxon],
                              "all_time": limit(authored[taxon]),
                              "recent": limit(authored[taxon], recent_start)} for taxon in by_taxon},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--crossref-cache", type=Path, required=True)
    parser.add_argument("--publisher-dates", type=Path, required=True)
    args = parser.parse_args()
    crossref = {}
    pages = sorted(args.crossref_cache.glob("*.json"))
    if not pages:
        parser.error("Crossref cache is empty")
    for page in pages:
        data = json.loads(page.read_text())["message"]
        crossref.update((work["DOI"].lower(), work) for work in data["items"])
    with (ROOT / "data/ntd_taxa.csv").open(encoding="utf-8", newline="") as file:
        taxa = list(csv.DictReader(file))
    with gzip.open(CORPUS.parent / "landscape-openalex.json.gz", "rt", encoding="utf-8") as file:
        openalex = json.load(file)
    with EXCLUSIONS.open(encoding="utf-8", newline="") as file:
        exclusions = {(row["taxon"], row["doi"]) for row in csv.DictReader(file)}
    corpus = json.loads(CORPUS.read_text(encoding="utf-8"))
    with gzip.open(AUTHOR_ROLES, "rt", encoding="utf-8") as file:
        roles = json.load(file)
    if roles["corpus_as_of"] != corpus["status"]["as_of"]:
        raise SystemExit("Refresh the role metadata for this PLOS NTD corpus before ranking.")
    result = build(corpus, taxa, crossref, json.loads(args.publisher_dates.read_text(encoding="utf-8")),
                   openalex, roles["records"], exclusions)
    RANKINGS.write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print({key: value for key, value in result.items() if key != "organisms"})


if __name__ == "__main__":
    main()
