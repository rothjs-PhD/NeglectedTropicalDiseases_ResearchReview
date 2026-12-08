#!/usr/bin/env python3
"""Collect public ORCID-listed journal works for the PLOS NTD ranked cohort."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import gzip
import json
from pathlib import Path
import re
from urllib.request import Request, urlopen

from collect_plos_openalex import OUT


def download(orcid):
    request = Request(f"https://pub.orcid.org/v3.0/{orcid}/works",
                      headers={"Accept": "application/json"})
    with urlopen(request, timeout=30) as response:
        return json.load(response)


def read_works(author, cache):
    author_id = author["id"]
    orcids = author["orcids"]
    if len(orcids) != 1 or not re.fullmatch(r"\d{4}-\d{4}-\d{4}-\d{3}[\dX]", orcids[0]):
        return None
    orcid = orcids[0]
    path = cache / f"{orcid}.json"
    if path.exists():
        data = json.loads(path.read_text(encoding="utf-8"))
    else:
        data = download(orcid)
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    works = {}
    for group in data["group"]:
        for work in group["work-summary"]:
            if work["type"] != "journal-article":
                continue
            date = work.get("publication-date") or {}
            year = (date.get("year") or {}).get("value", "")
            if not re.fullmatch(r"\d{4}", year):
                continue
            date = "-".join(date[part]["value"] for part in ("year", "month", "day") if date.get(part))
            title = ((work.get("title") or {}).get("title") or {}).get("value")
            if not title:
                continue
            doi = next((item["external-id-value"] for item in
                        (work.get("external-ids") or {}).get("external-id", [])
                        if item["external-id-type"] == "doi" and item.get("external-id-relationship") == "self"), None)
            url = f'https://orcid.org/{orcid}#works'
            venue = (work.get("journal-title") or {}).get("value")
            key = (doi or title + " " + year).lower()
            works[key] = {
                "id": url, "title": title, "date": date, "venue": venue,
                "doi": f"https://doi.org/{doi}" if doi else None, "citations": 0,
            }
            break
    print(author["name"], len(works), flush=True)
    return {
        "id": author_id, "source": "ORCID", "orcid": orcid,
        "works": sorted(works.values(), key=lambda work: (work["date"], work["title"])),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, required=True)
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    with gzip.open(OUT / "landscape-openalex.json.gz", "rt", encoding="utf-8") as file:
        authors = json.load(file)["top"]
    openalex = OUT / "career-works.json.gz"
    if openalex.exists():
        with gzip.open(openalex, "rt", encoding="utf-8") as file:
            completed = json.load(file)["authors"]
        authors = [author for author in authors if author["id"] not in completed]
    with ThreadPoolExecutor(max_workers=6) as pool:
        profiles = list(pool.map(lambda author: read_works(author, args.cache), authors))
    payload = json.dumps({
        "as_of": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "authors": {profile["id"]: profile for profile in profiles if profile is not None},
    }, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    target = OUT / "career-orcid.json.gz"
    temporary = target.with_suffix(".tmp")
    temporary.write_bytes(gzip.compress(payload, mtime=0))
    temporary.replace(target)


if __name__ == "__main__":
    main()
