#!/usr/bin/env python3
"""Join OpenAlex journal authorships and institutions to the publisher DOI census."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import gzip
import json
import os
from pathlib import Path
import re
from time import sleep
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/publications"
API = "https://api.openalex.org/works"


def snapshot(cache, first, last):
    cache.mkdir(parents=True, exist_ok=True)
    page_number = 1
    while True:
        filename = cache / f"{page_number:03}.json"
        if filename.exists():
            data = json.loads(filename.read_text())
        else:
            params = {
                "filter": f"primary_location.source.issn:1935-2735,publication_year:{first}-{last}",
                "select": "doi,authorships",
                "per_page": 200, "page": page_number,
            }
            if os.environ.get("OPENALEX_API_KEY"):
                params["api_key"] = os.environ["OPENALEX_API_KEY"]
            for attempt in range(3):
                try:
                    with urlopen(API + "?" + urlencode(params), timeout=45) as response:
                        data = json.load(response)
                    break
                except (HTTPError, URLError, TimeoutError, ValueError) as error:
                    if attempt == 2 or getattr(error, "code", 0) in (400, 401, 403):
                        raise RuntimeError(f"OpenAlex {first}–{last}, page {page_number}: {type(error).__name__} "
                                           f"{getattr(error, 'code', '')}") from None
                    sleep(2 ** (attempt + 1))
            filename.write_text(json.dumps(data), encoding="utf-8")
            print(f"{first}–{last}, page {page_number}: {len(data['results'])} records", flush=True)
        yield from data["results"]
        if len(data["results"]) < 200:
            break
        page_number += 1


def entity_id(value, prefix):
    key = (value or "").rsplit("/", 1)[-1]
    return key if re.fullmatch(prefix + r"[1-9]\d*",
                               key) else None


def build(works, publisher):
    joined = set()
    institutions = {}
    doi_institutions = {}
    author_dois = defaultdict(set)
    author_names = defaultdict(Counter)
    author_orcids = defaultdict(set)
    authorship_count = 0
    for work in works:
        doi = (work.get("doi") or "").lower().removeprefix("https://doi.org/")
        if doi not in publisher or doi in joined:
            continue
        joined.add(doi)
        orgs = set()
        for link in work["authorships"]:
            author = link.get("author") or {}
            key = entity_id(author.get("id"), "A")
            if key:
                authorship_count += 1
                author_dois[key].add(doi)
                name = author.get("display_name") or link.get("raw_author_name") or key
                author_names[key][name] += 1
                if author.get("orcid"):
                    author_orcids[key].add(author["orcid"].rsplit("/", 1)[-1])
            for institution in link.get("institutions", []):
                org = entity_id(institution.get("id"), "I")
                if org and institution.get("display_name"):
                    institutions[org] = institution["display_name"]
                    orgs.add(org)
        if orgs:
            doi_institutions[doi] = sorted(orgs)
    ranking = sorted(author_dois, key=lambda key: (-len(author_dois[key]), key))
    cutoff = len(author_dois[ranking[min(24, len(ranking) - 1)]]) if ranking else 0
    top = []
    for key in ranking:
        if len(author_dois[key]) < cutoff:
            break
        top.append({
            "id": key, "name": author_names[key].most_common(1)[0][0],
            "orcids": sorted(author_orcids[key]),
            "dois": sorted(author_dois[key]),
        })
    return {
        "as_of": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "publisher_dois": len(publisher), "matched_dois": len(joined),
        "matched_with_institution": len(doi_institutions),
        "resolved_authorships": authorship_count, "author_ids": len(author_dois),
        "top": top, "institutions": institutions, "doi_institutions": doi_institutions,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, required=True,
                        help="Empty directory for a fresh harvest or same directory to resume")
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    records = json.loads((OUT / "corpus-index.json").read_text())["records"]
    publisher = {record["d"] for record in records}
    years = [record["y"] for record in records if record["y"]]
    if not years:
        raise SystemExit("A dated publisher census is required.")
    first, last = min(years), max(years)

    def harvest(start):
        end = min(start + 2, last)
        return list(snapshot(args.cache / f"{start}-{end}", start, end))

    with ThreadPoolExecutor(max_workers=6) as pool:
        data = build((work for batch in pool.map(harvest, range(first, last + 1, 3))
                      for work in batch), publisher)
    if not publisher or data["matched_dois"] / len(publisher) < 0.95:
        raise SystemExit("OpenAlex match coverage below 95%; review source before replacing the snapshot.")
    # Compact DOI suffixes and dictionary indices avoid repeating institution identifiers.
    orgs = sorted(data["institutions"])
    indices = {org: index for index, org in enumerate(orgs)}
    def suffix(doi):
        return doi.removeprefix("10.1371/journal.pntd.")

    mapping = data.pop("doi_institutions")
    data["institutions"] = [[org, data["institutions"][org]] for org in orgs]
    data["doi_institutions"] = {
        suffix(doi): sorted(indices[org] for org in links) for doi, links in sorted(mapping.items())
    }
    for author in data["top"]:
        author["dois"] = [suffix(doi) for doi in author["dois"]]
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    target = OUT / "landscape-openalex.json.gz"
    temporary = target.with_suffix(".tmp")
    temporary.write_bytes(gzip.compress(payload, mtime=0))
    temporary.replace(target)
    print({key: value for key, value in data.items() if isinstance(value, int)})


if __name__ == "__main__":
    main()
