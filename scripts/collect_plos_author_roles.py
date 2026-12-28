#!/usr/bin/env python3
"""Collect author contribution roles from the PMC JATS copy of PLOS NTD papers."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import gzip
import json
from pathlib import Path
import re
from threading import Lock
from time import monotonic, sleep
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET

from rank_organism_researchers import AUTHOR_ROLES, CORPUS, EXCLUSIONS, ROOT, matching_taxa, patterns


API = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
_LATEST = 0.0
_GATE = Lock()


def download(endpoint, params, path):
    global _LATEST
    if path.exists():
        return path.read_bytes()
    url = API + endpoint + "?" + urlencode({**params, "tool": "ntd_research_atlas"})
    request = Request(url, headers={"Accept-Encoding": "gzip"})
    for attempt in range(4):
        try:
            with _GATE:
                sleep(max(0, _LATEST + 0.41 - monotonic()))
                _LATEST = monotonic()
            with urlopen(request, timeout=50) as response:
                data = response.read()
            if data[:2] == b"\x1f\x8b":
                data = gzip.decompress(data)
            if path.suffix == ".xml":
                root = ET.fromstring(data)
                if root.tag != "pmc-articleset":
                    raise ValueError(f"Unexpected XML root {root.tag}")
            else:
                json.loads(data)
            path.write_bytes(data)
            return data
        except (OSError, ValueError, ET.ParseError) as error:
            if attempt == 3 or getattr(error, "code", 0) in (400, 401, 403):
                raise
            sleep(2 ** attempt)


def batch_ids(ids, size):
    return [ids[index:index + size] for index in range(0, len(ids), size)]


def pmc_ids(cache, first, last):
    result = json.loads(download("esearch.fcgi", {
        "db": "pmc", "retmode": "json", "retmax": 10000,
        "term": f'"PLoS Negl Trop Dis"[journal] AND {first}:{last}[publication date]',
    }, cache / f"search-{first}-{last}.json"))["esearchresult"]
    ids = result["idlist"]
    if len(ids) != int(result["count"]):
        raise RuntimeError(f"Incomplete PMC search for {first}–{last}")
    return ids


def summary(ids, cache):
    data = json.loads(download("esummary.fcgi", {
        "db": "pmc", "id": ",".join(ids), "retmode": "json",
    }, cache / f"summary-{ids[0]}-{ids[-1]}.json"))["result"]
    return {
        identifier["value"].lower(): uid
        for uid in data["uids"]
        for identifier in data[uid].get("articleids", [])
        if identifier["idtype"] == "doi"
    }


def text(element):
    return " ".join("".join(element.itertext()).split()) if element is not None else ""


def authorship(article, include_first=False):
    """Return a publisher DOI and identified first-sharing or correspondence roles."""
    meta = article.find("front/article-meta")
    if meta is None:
        return None, None
    doi = text(meta.find("article-id[@pub-id-type='doi']")).lower()
    if not doi.startswith("10.1371/journal.pntd."):
        return None, None
    people = [item for group in meta.findall("contrib-group") for item in group.findall("contrib")
              if item.get("contrib-type") == "author"]
    notes = meta.findall("author-notes/*")
    correspondences = {item.get("id") for item in notes if item.tag == "corresp" and item.get("id")}
    equal_notes = {}
    for item in notes:
        if item.tag != "fn" or not item.get("id"):
            continue
        raw = text(item).lower()
        explicit_first = bool(re.search(r"\b(?:co[- ]first|joint first|equal first|shared? first|"
                                        r"share first|both first)\b", raw))
        equal = item.get("fn-type") == "equal" or bool(
            re.search(r"\b(?:contribut\w* equal(?:ly)?|equal(?:ly)? contribut\w*)\b", raw))
        senior = bool(re.search(r"\b(?:co[- ]senior|joint senior|senior authors?|last authors?)\b", raw))
        if (equal or explicit_first) and not (senior and not explicit_first):
            equal_notes[item.get("id")] = explicit_first
    groups = {key: set() for key in equal_notes}
    corresponding = set()
    leading_equal = set()
    for position, person in enumerate(people):
        for ref in person.findall("xref"):
            ids = (ref.get("rid") or "").split()
            if ref.get("ref-type") == "corresp" or any(identifier in correspondences for identifier in ids):
                corresponding.add(position)
            for identifier in ids:
                if identifier in groups:
                    groups[identifier].add(position)
        if person.get("corresp") == "yes":
            corresponding.add(position)
        if position == len(leading_equal) and person.get("equal-contrib") == "yes":
            leading_equal.add(position)

    shared_first = {pos for key, group in groups.items() if len(group) >= 2 and
                    (0 in group or equal_notes[key]) for pos in group}
    if not shared_first and len(leading_equal) >= 2:
        shared_first = leading_equal
    roles = []
    first = {0} if include_first and people else set()
    for position in sorted(shared_first | corresponding | first):
        person = people[position]
        name = person.find("name")
        if name is None:
            name = person.find("name-alternatives/name")
        if name is None:
            continue
        display = " ".join(filter(None, (text(name.find(tag)) for tag in ("prefix", "given-names", "surname", "suffix"))))
        if display:
            roles.append({"name": display, "position": position,
                          "co_first": position in shared_first, "corresponding": position in corresponding,
                          "orcid": text(person.find("contrib-id[@contrib-id-type='orcid']")).rsplit("/", 1)[-1]})
    return doi, roles


def fetch_roles(ids, cache):
    root = ET.fromstring(download("efetch.fcgi", {
        "db": "pmc", "retmode": "xml", "id": ",".join(ids),
    }, cache / f"xml-{ids[0]}-{ids[-1]}.xml"))
    return {doi: authors for doi, authors in map(authorship, root.findall("article")) if doi}


def target_records(corpus):
    with (ROOT / "data/ntd_taxa.csv").open(encoding="utf-8", newline="") as file:
        taxa = patterns(list(csv.DictReader(file)))
    with EXCLUSIONS.open(encoding="utf-8", newline="") as file:
        excluded = {(row["taxon"], row["doi"]) for row in csv.DictReader(file)}
    return {doc["d"] for doc in corpus["records"] if matching_taxa(doc, taxa, excluded)}


def fetch_publisher_role(doi, cache):
    path = cache / f'plos-{doi.rsplit(".", 1)[-1]}.xml'
    if path.exists():
        content = path.read_bytes()
    else:
        url = "https://journals.plos.org/plosntds/article/file?" + urlencode(
            {"id": doi, "type": "manuscript"})
        with urlopen(url, timeout=25) as response:
            content = response.read()
    found, rows = authorship(ET.fromstring(content))
    if found != doi:
        raise ValueError(f"Unexpected DOI for {doi}")
    if not path.exists():
        path.write_bytes(content)
    return rows


def fill_publisher_gaps(targets, records, cache):
    missing = sorted(doi for doi in targets if not records.get(doi))
    if len(missing) > 100:
        raise SystemExit(f"{len(missing)} records are missing. Use a bulk JATS source to close this gap.")
    for doi in missing:
        try:
            records[doi] = fetch_publisher_role(doi, cache)
        except (OSError, ValueError, ET.ParseError) as error:
            print(f"PLOS JATS unavailable for {doi}: {type(error).__name__} {getattr(error, 'code', '')}", flush=True)
        sleep(0.42)
    return len(missing)


def collect_pmc(targets, cache, years):
    doi_ids = {}
    role_records = {}
    ids = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(pmc_ids, cache, first, min(max(years), first + 3))
                   for first in range(min(years), max(years) + 1, 4)]
        for future in futures:
            ids.extend(future.result())
        summary_batches = batch_ids(sorted(set(ids), key=int), 350)
        for batch, mapping in enumerate(pool.map(lambda group: summary(group, cache), summary_batches), 1):
            doi_ids.update(mapping)
            if batch % 10 == 0 or batch == len(summary_batches):
                print(f"PMC DOI mapping: {batch}/{len(summary_batches)} batches", flush=True)
        groups = batch_ids(sorted({doi_ids[doi] for doi in targets & doi_ids.keys()}, key=int), 55)
        for batch, mapping in enumerate(pool.map(lambda group: fetch_roles(group, cache), groups), 1):
            role_records.update({doi: rows for doi, rows in mapping.items() if doi in targets})
            if batch % 10 == 0 or batch == len(groups):
                print(f"PMC contribution XML: {batch}/{len(groups)} batches, {len(role_records)} matching DOI records",
                      flush=True)
    return role_records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--fill-publisher-gaps", action="store_true",
                        help="Fill a small set of missing DOIs in the current snapshot from PLOS")
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    corpus = json.loads(CORPUS.read_text(encoding="utf-8"))
    as_of = corpus["status"]["as_of"]
    targets = target_records(corpus)
    source = "PMC JATS"
    if args.fill_publisher_gaps:
        with gzip.open(AUTHOR_ROLES, "rt", encoding="utf-8") as file:
            saved = json.load(file)
        if saved["corpus_as_of"] != as_of or saved["targets"] != len(targets):
            raise SystemExit("The author-role snapshot belongs to a different corpus.")
        role_records = saved["records"]
        source = saved["source"]
        before = (len(role_records), sum(bool(rows) for rows in role_records.values()))
        attempted = fill_publisher_gaps(targets, role_records, args.cache)
        print(f"Checked {attempted} remaining DOIs at PLOS.", flush=True)
        if (len(role_records), sum(bool(rows) for rows in role_records.values())) != before:
            source = "PMC and PLOS JATS"
    else:
        years = [doc["y"] for doc in corpus["records"] if doc["y"]]
        role_records = collect_pmc(targets, args.cache, years)
    if not targets or len(role_records) / len(targets) < 0.85:
        raise SystemExit(f"Unexpected journal XML coverage: {len(role_records)} / {len(targets)}.")
    payload = json.dumps({"corpus_as_of": as_of, "targets": len(targets),
                          "source": source, "records": role_records},
                         ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    temporary = AUTHOR_ROLES.with_suffix(".tmp")
    temporary.write_bytes(gzip.compress(payload.encode(), mtime=0))
    temporary.replace(AUTHOR_ROLES)
    print(f"Parsed role metadata for {len(role_records)} of {len(targets)} matched papers.")


if __name__ == "__main__":
    main()
