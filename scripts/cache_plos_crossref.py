#!/usr/bin/env python3
"""Cache Crossref PLOS NTD article dates and authorships."""

import argparse
import json
from pathlib import Path
from time import sleep
from urllib.parse import urlencode
from urllib.request import Request, urlopen


ENDPOINT = "https://api.crossref.org/journals/1935-2735/works"
USER_AGENT = "NTDResearchAtlas/1.0 (https://github.com/rothjs-PhD/NeglectedTropicalDiseases_ResearchReview)"
PAGE_SIZE = 500


def fetch(cursor):
    params = {"rows": PAGE_SIZE, "cursor": cursor, "select": "DOI,author,published"}
    request = Request(ENDPOINT + "?" + urlencode(params), headers={"User-Agent": USER_AGENT})
    for attempt in range(4):
        try:
            with urlopen(request, timeout=30) as response:
                return json.load(response)
        except (OSError, ValueError) as error:
            if attempt == 3 or getattr(error, "code", 0) in (400, 401, 403):
                raise
            sleep(1 + attempt * 2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path, help="Use a new directory to refresh the data")
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    cursor = "*"
    page = 1
    while True:
        path = args.cache / f"{page:02}.json"
        if path.exists():
            raw = json.loads(path.read_text(encoding="utf-8"))
        else:
            raw = fetch(cursor)
            path.write_text(json.dumps(raw), encoding="utf-8")
        data = raw["message"]
        print(f'Crossref page {page}: {len(data["items"])} records', flush=True)
        if len(data["items"]) < PAGE_SIZE:
            break
        page += 1
        cursor = data["next-cursor"]


if __name__ == "__main__":
    main()
