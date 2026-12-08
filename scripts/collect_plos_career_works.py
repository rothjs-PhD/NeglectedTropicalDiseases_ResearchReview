#!/usr/bin/env python3
"""Collect cross-journal OpenAlex works for the PLOS NTD ranked cohort."""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import gzip
import json
from math import ceil
import os
from pathlib import Path
from time import sleep
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen

from collect_plos_openalex import OUT, entity_id

API = "https://api.openalex.org"
SELECT = "id,display_name,publication_date,doi,primary_topic,cited_by_count,primary_location,type"


def request(endpoint, params):
    key = os.environ.get("OPENALEX_API_KEY")
    if key:
        params["api_key"] = key
    for attempt in range(4):
        try:
            with urlopen(f"{API}/{endpoint}?{urlencode(params)}", timeout=40) as response:
                return json.load(response)
        except (HTTPError, URLError, TimeoutError, ValueError) as error:
            retry_after = error.headers.get("Retry-After", "") if isinstance(error, HTTPError) else ""
            daily_limit = retry_after.isdigit() and int(retry_after) > 60
            if daily_limit or attempt == 3 or getattr(error, "code", 0) in (400, 401, 403, 404):
                raise RuntimeError(f"OpenAlex {endpoint}: {type(error).__name__} "
                                   f"{getattr(error, 'code', '')}") from None
            sleep(2 ** attempt)


def read_profile(author, cache):
    author_id = entity_id(author["id"], "A")
    path = cache / f"{author_id}.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))

    identity = request(f"authors/{author_id}",
                       {"select": "id,display_name,orcid,last_known_institutions"})
    works = {}
    page = 1
    while True:
        response = request("works", {
            "filter": f"authorships.author.id:{author_id},type:article|review",
            "select": SELECT, "per_page": 200, "page": page,
            "sort": "publication_date:asc",
        })
        if not response["results"]:
            break
        for work in response["results"]:
            if not work.get("publication_date") or not work.get("display_name"):
                continue
            topic = work.get("primary_topic") or {}
            source = (work.get("primary_location") or {}).get("source") or {}
            works[work["id"]] = {
                "id": work["id"], "title": work["display_name"], "date": work["publication_date"],
                "doi": work.get("doi"), "type": work["type"], "topic": topic.get("display_name"),
                "topic_id": topic.get("id"), "venue": source.get("display_name"),
                "citations": work.get("cited_by_count", 0),
            }
        if page >= ceil(response["meta"]["count"] / 200):
            break
        page += 1

    if not works:
        raise RuntimeError(f"No dated publications for {author_id}")
    data = {
        "id": author_id, "identity": identity,
        "works": sorted(works.values(), key=lambda work: (work["date"], work["id"])),
    }
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    print(author_id, author["name"], len(works), flush=True)
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, required=True)
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    with gzip.open(OUT / "landscape-openalex.json.gz", "rt", encoding="utf-8") as file:
        authors = json.load(file)["top"]
    profiles = {}
    with ThreadPoolExecutor(max_workers=5) as pool:
        requests = {pool.submit(read_profile, author, args.cache): author for author in authors}
        for request in as_completed(requests):
            author = requests[request]
            try:
                profiles[author["id"]] = request.result()
            except RuntimeError as error:
                print(f'{author["id"]} {author["name"]}: {error}', flush=True)
    target = OUT / "career-works.json.gz"
    if target.exists():
        with gzip.open(target, "rt", encoding="utf-8") as saved:
            previous = json.load(saved)["authors"]
        if not (set(previous) & {author["id"] for author in authors}) <= profiles.keys():
            raise SystemExit("Refresh has lower cohort coverage than the existing snapshot.")
    if not profiles:
        raise SystemExit("No career records collected.")
    payload = json.dumps({
        "as_of": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "authors": dict(sorted(profiles.items())),
    }, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    temporary = target.with_suffix(".tmp")
    temporary.write_bytes(gzip.compress(payload, mtime=0))
    temporary.replace(target)


if __name__ == "__main__":
    main()
