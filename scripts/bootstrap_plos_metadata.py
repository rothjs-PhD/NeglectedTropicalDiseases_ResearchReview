#!/usr/bin/env python3
"""Bootstrap complete article metadata from PLOS Solr without downloading bulk XML.

This creates real, source-resolved journal DOI records (not synthetic counts).
It is a metadata-only bootstrap; XML ingestion will subsequently upgrade rows to
full-text and article-author affiliation records. A snapshot is only exported on
a successful full publisher traversal; partial API failures abort publication.
"""
import argparse
import json
import re
import sqlite3
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

from plos_corpus import API, DEFAULT_DB, STAMP, connect, norm_doi, report

def request(query):
    url=API+"?"+urllib.parse.urlencode(query)
    for attempt in range(5):
        try:
            req=urllib.request.Request(url,headers={"User-Agent":"NTD-Research-Atlas/1.0 scientific literature census"})
            with urllib.request.urlopen(req,timeout=90) as response:
                return json.load(response)
        except (OSError,ValueError):
            if attempt==4:
                raise
            time.sleep(min(30,2**attempt))

def date_string(value):
    if isinstance(value,list):
        value=value[0] if value else ""
    return str(value or "")[:10]

def unpack(value):
    if isinstance(value,list):
        return value[0] if value else ""
    return value or ""

def iterate(rows=400):
    cursor="*"
    count=0
    while True:
        params={"q":'journal:"PLOS Neglected Tropical Diseases"',
          "fq":"doc_type:full",
          "fl":"id,title,title_display,publication_date,author,article_type,abstract",
          "rows":str(rows),"sort":"id asc","cursorMark":cursor,"wt":"json"}
        data=request(params)
        response=data.get("response",{})
        works=response.get("docs",[])
        count+=len(works)
        print(f"Publisher metadata: {count} / {response.get('numFound','?')}",flush=True)
        yield works
        nxt=data.get("nextCursorMark")
        if not works or not nxt or nxt==cursor:
            if response.get("numFound") is None:
                raise RuntimeError("PLOS response missing numFound; refusing unverifiable corpus")
            if count < int(response["numFound"]):
                raise RuntimeError(f"Incomplete Solr cursor traversal: {count} of {response['numFound']}")
            break
        cursor=nxt
        time.sleep(.17)

def collect(db):
    # Transaction across the full crawl ensures failed requests don't publish
    # partially updated metadata to the canonical database.
    with connect(db) as con:
        seen=set()
        con.execute("BEGIN")
        for page in iterate():
            for item in page:
                doi=norm_doi(item.get("id"))
                # Solr indexes partial documents too; only true article DOIs qualify.
                if not re.fullmatch(r"10\.1371/journal\.pntd\.\d+",doi):
                    continue
                if doi in seen:
                    continue
                seen.add(doi)
                published=date_string(item.get("publication_date"))
                title=unpack(item.get("title")) or unpack(item.get("title_display"))
                if not title:
                    raise ValueError(f"Missing publisher title: {doi}")
                authors=item.get("author") or []
                if isinstance(authors,str):
                    authors=[authors]
                typ=unpack(item.get("article_type"))
                abstract=unpack(item.get("abstract"))
                con.execute("""INSERT INTO articles(doi,title,journal,published,year,article_type,
                   abstract,author_summary,fulltext_available,updated_at)
                   VALUES(?,?,?,?,?,?,?,?,0,?)
                   ON CONFLICT(doi) DO UPDATE SET
                   title=CASE WHEN articles.xml_sha256 IS NULL THEN excluded.title ELSE articles.title END,
                   published=CASE WHEN articles.xml_sha256 IS NULL THEN excluded.published ELSE articles.published END,
                   year=CASE WHEN articles.xml_sha256 IS NULL THEN excluded.year ELSE articles.year END,
                   abstract=CASE WHEN articles.xml_sha256 IS NULL THEN excluded.abstract ELSE articles.abstract END,
                   article_type=CASE WHEN articles.xml_sha256 IS NULL THEN excluded.article_type ELSE articles.article_type END,
                   updated_at=excluded.updated_at""",
                    (doi,title,"PLOS Neglected Tropical Diseases",published,
                     int(published[:4]) if len(published)>=4 and published[:4].isdigit() else None,
                     typ,abstract,"",STAMP()))
                has_xml=con.execute("SELECT xml_sha256 FROM articles WHERE doi=?",(doi,)).fetchone()[0]
                if not has_xml:
                    con.execute("DELETE FROM authorship_affiliations WHERE doi=?",(doi,))
                    con.execute("DELETE FROM authorships WHERE doi=?",(doi,))
                    for pos,name in enumerate(authors,1):
                        name=str(name).strip()
                        if not name:
                            continue
                        row=con.execute("SELECT author_id FROM authors WHERE original_name=? AND orcid IS NULL",(name,)).fetchone()
                        if row:
                            aid=row[0]
                        else:
                            aid=con.execute("INSERT INTO authors(original_name,orcid) VALUES(?,NULL)",(name,)).lastrowid
                        con.execute("INSERT INTO authorships VALUES(?,?,?,NULL)",(doi,pos,aid))
                con.execute("""INSERT INTO publisher_inventory VALUES(?,?,?)
                    ON CONFLICT(doi) DO UPDATE SET indexed_date=excluded.indexed_date,
                    inventoried_at=excluded.inventoried_at""",(doi,published,STAMP()))
        if not seen:
            raise RuntimeError("Publisher returned zero PLOS NTD records")
        con.execute("CREATE TEMP TABLE found(doi TEXT PRIMARY KEY)")
        con.executemany("INSERT INTO found VALUES(?)",[(x,) for x in seen])
        con.execute("DELETE FROM publisher_inventory WHERE doi NOT IN (SELECT doi FROM found)")
        con.commit()
        result=report(con)
        print(json.dumps(result,indent=2))
        if result["publisher_coverage_pct"] != 100.0:
            raise RuntimeError("Metadata bootstrap did not reconcile to publisher inventory")
    return len(seen)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--database",type=Path,default=DEFAULT_DB)
    args=parser.parse_args()
    print("Imported DOI records:",collect(args.database))
