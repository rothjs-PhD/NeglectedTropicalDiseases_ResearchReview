#!/usr/bin/env python3
"""Collect ORCID-linked cross-journal histories with Europe PMC."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import gzip
import json
from pathlib import Path
import re
from time import sleep
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen

from collect_plos_openalex import OUT


API = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"


def fetch(params):
    for attempt in range(3):
        try:
            with urlopen(f"{API}?{urlencode(params)}", timeout=40) as response:
                return json.load(response)
        except (HTTPError, URLError, TimeoutError, ValueError):
            if attempt == 2:
                raise
            sleep(2 ** attempt)


def publications(orcid):
    cursor = "*"
    while cursor:
        data = fetch({
            "query": f"AUTHORID:{orcid} ",
            "format": "json", "resultType": "lite", "pageSize": 100,
            "cursorMark": cursor,
        })
        yield from data["resultList"]["result"]
        next_cursor = data.get("nextCursorMark")
        cursor = next_cursor if next_cursor != cursor else None


def collect(author, cache):
    author_id = author["id"]
    filename = cache / f"{author_id}.json"
    if filename.exists():
        return json.loads(filename.read_text(encoding="utf-8"))
    orcids = author["orcids"]
    works = {}
    if len(orcids) == 1 and re.fullmatch(r"\d{4}-\d{4}-\d{4}-\d{3}[\dX]", orcids[0]):
        for row in publications(orcids[0]):
            title = row.get("title")
            date = row.get("firstPublicationDate") or row.get("pubYear")
            year = (date or "")[:4]
            journal = row.get("journalTitle")
            excluded_types = {"published erratum", "retracted publication", "retraction of publication"}
            types = set(row.get("pubType", "").lower().split("; "))
            if not title or not re.fullmatch(r"\d{4}", year) or not journal or types & excluded_types:
                continue
            url = f'https://europepmc.org/article/{row["source"]}/{row["id"]}'
            doi = row.get("doi")
            headings = (row.get("meshHeadingList") or {}).get("meshHeading", [])
            topics = sorted({heading["descriptorName"] for heading in headings
                             if heading.get("majorTopic_YN") == "Y" and heading.get("descriptorName")})
            work = {
                "id": url, "title": title, "date": date, "venue": journal,
                "doi": f"https://doi.org/{doi}" if doi else None,
                "topics": topics, "citations": row.get("citedByCount", 0),
            }
            works[doi.lower() if doi else url] = work
    profile = {
        "id": author_id, "source": "Europe PMC", "orcid": orcids[0] if len(orcids) == 1 else None,
        "works": sorted(works.values(), key=lambda work: (work["date"], work["id"])),
    }
    filename.write_text(json.dumps(profile, ensure_ascii=False), encoding="utf-8")
    print(author["name"], len(works), flush=True)
    return profile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("author_ids", nargs="*")
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    with gzip.open(OUT / "landscape-openalex.json.gz", "rt", encoding="utf-8") as file:
        authors = json.load(file)["top"]
    if args.author_ids:
        authors = [author for author in authors if author["id"] in args.author_ids]
    with ThreadPoolExecutor(max_workers=5) as pool:
        profiles = list(pool.map(lambda author: collect(author, args.cache), authors))

    target = OUT / "career-epmc.json.gz"
    temporary = target.with_suffix(".tmp")
    payload = json.dumps({
        "as_of": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "authors": {profile["id"]: profile for profile in profiles},
    }, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    temporary.write_bytes(gzip.compress(payload, mtime=0))
    temporary.replace(target)


if __name__ == "__main__":
    main()
