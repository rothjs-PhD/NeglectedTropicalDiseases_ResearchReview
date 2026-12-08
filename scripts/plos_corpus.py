#!/usr/bin/env python3
"""PLOS NTD JATS XML -> auditable SQLite corpus; no API key required.

Usage:
  python scripts/plos_corpus.py init
  python scripts/plos_corpus.py import-xml /path/to/allofplos/corpus
  python scripts/plos_corpus.py inventory
  python scripts/plos_corpus.py export
  python scripts/plos_corpus.py audit

The allofplos publisher archive is downloaded separately with
  pip install allofplos && python -m allofplos.update
Raw XML remains outside Git. No scientific classifications are inferred.
"""
import argparse
import csv
import datetime as dt
import hashlib
import json
import os
import re
import sqlite3
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB = ROOT / "data" / "publications" / "ntd_corpus.sqlite"
EXPORT = ROOT / "data" / "publications" / "plos_corpus_export.json"
ISSN = "1935-2735"
JOURNAL = "plos neglected tropical diseases"
API = "https://api.plos.org/search"
STAMP = lambda: dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")

DDL = """
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS articles (
 doi TEXT PRIMARY KEY,
 title TEXT NOT NULL,
 journal TEXT NOT NULL,
 published TEXT,
 year INTEGER,
 article_type TEXT,
 abstract TEXT,
 author_summary TEXT,
 fulltext_available INTEGER NOT NULL DEFAULT 0,
 xml_sha256 TEXT,
 xml_source TEXT,
 license TEXT,
 updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS authors (
 author_id INTEGER PRIMARY KEY AUTOINCREMENT,
 original_name TEXT NOT NULL,
 orcid TEXT,
 UNIQUE(original_name,orcid)
);
CREATE TABLE IF NOT EXISTS authorships (
 doi TEXT NOT NULL REFERENCES articles(doi) ON DELETE CASCADE,
 position INTEGER NOT NULL,
 author_id INTEGER NOT NULL REFERENCES authors(author_id),
 corresponding INTEGER,
 PRIMARY KEY (doi, position)
);
CREATE TABLE IF NOT EXISTS affiliations (
 affiliation_id INTEGER PRIMARY KEY AUTOINCREMENT,
 affiliation_text TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS authorship_affiliations (
 doi TEXT NOT NULL,
 position INTEGER NOT NULL,
 affiliation_id INTEGER NOT NULL REFERENCES affiliations(affiliation_id),
 PRIMARY KEY (doi, position, affiliation_id),
 FOREIGN KEY (doi,position) REFERENCES authorships(doi,position) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS sections (
 doi TEXT NOT NULL REFERENCES articles(doi) ON DELETE CASCADE,
 position INTEGER NOT NULL,
 section_type TEXT,
 heading TEXT,
 body TEXT,
 PRIMARY KEY(doi,position)
);
CREATE TABLE IF NOT EXISTS article_references (
 doi TEXT NOT NULL REFERENCES articles(doi) ON DELETE CASCADE,
 position INTEGER NOT NULL,
 cited_doi TEXT,
 citation TEXT,
 PRIMARY KEY(doi,position)
);
CREATE TABLE IF NOT EXISTS publisher_inventory (
 doi TEXT PRIMARY KEY,
 indexed_date TEXT,
 inventoried_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS ingest_errors (
 source_path TEXT PRIMARY KEY,
 error TEXT NOT NULL,
 logged_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS article_year_idx ON articles(year);
CREATE INDEX IF NOT EXISTS auth_author_idx ON authorships(author_id);
CREATE INDEX IF NOT EXISTS inventory_date_idx ON publisher_inventory(indexed_date);
"""

def norm_doi(value):
    value = (value or "").strip().lower()
    value = re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:)", "", value)
    return value.rstrip("/")

def tag(el):
    return el.tag.rsplit("}", 1)[-1] if isinstance(el.tag, str) else ""

def child(el, name):
    return next((x for x in el if tag(x) == name), None) if el is not None else None

def children(el, name):
    return [x for x in el if tag(x) == name] if el is not None else []

def path(el, *names):
    for name in names:
        el = child(el, name)
        if el is None:
            break
    return el

def txt(el):
    return " ".join(" ".join(el.itertext()).split()) if el is not None else ""

def get_text_at(el, *names):
    return txt(path(el, *names))

def article_date(meta):
    dates = [e for e in meta.iter() if tag(e) == "pub-date"]
    dates.sort(key=lambda x: 0 if x.get("pub-type") == "epub" or x.get("publication-format") == "electronic" else 1)
    for el in dates:
        y = get_text_at(el, "year")
        if y and y.isdigit():
            m = get_text_at(el, "month").zfill(2) if get_text_at(el, "month").isdigit() else "01"
            d = get_text_at(el, "day").zfill(2) if get_text_at(el, "day").isdigit() else "01"
            return f"{y}-{m}-{d}", int(y)
    return None, None

def parse_xml(raw):
    root = ET.fromstring(raw)
    if tag(root) != "article":
        raise ValueError("Not a JATS article")
    front = child(root, "front")
    meta = path(front, "article-meta")
    journal_meta = path(front, "journal-meta")
    if meta is None or journal_meta is None:
        raise ValueError("Missing JATS journal or article metadata")
    journal = get_text_at(journal_meta, "journal-title-group", "journal-title") or get_text_at(journal_meta, "journal-title")
    journal_issns = [txt(e) for e in journal_meta.iter() if tag(e) == "issn"]
    # Strict match: avoid importing PLOS ONE and other journals in the allofplos archive.
    if JOURNAL not in journal.lower() and ISSN not in journal_issns:
        return None
    ids = [e for e in meta.iter() if tag(e) == "article-id" and e.get("pub-id-type") == "doi"]
    doi = norm_doi(txt(ids[0])) if ids else ""
    if not doi.startswith("10.1371/journal.pntd."):
        raise ValueError(f"Unexpected or missing PLOS NTD DOI: {doi}")
    title = get_text_at(meta, "title-group", "article-title")
    if not title:
        raise ValueError(f"No title for {doi}")
    published, year = article_date(meta)
    abstracts = [e for e in meta if tag(e) == "abstract"]
    abstract = txt(next((a for a in abstracts if a.get("abstract-type") not in ("summary", "author")), abstracts[0] if abstracts else None))
    summary = txt(next((a for a in abstracts if a.get("abstract-type") in ("summary", "author")), None))
    if not summary:
        for e in meta.iter():
            if tag(e) == "abstract" and "author" in (e.get("abstract-type") or "").lower():
                summary = txt(e)
                break
    licensing = next((x for x in meta.iter() if tag(x) == "license"), None)
    affiliations = {}
    for e in meta.iter():
        if tag(e) == "aff" and e.get("id"):
            affiliations[e.get("id")] = txt(e)
    authors = []
    for contrib in meta.iter():
        if tag(contrib) != "contrib" or contrib.get("contrib-type") != "author":
            continue
        surname, given = get_text_at(contrib, "name", "surname"), get_text_at(contrib, "name", "given-names")
        name = (" ".join([given, surname])).strip() or get_text_at(contrib, "collab")
        if not name:
            continue
        ids = [x for x in contrib.iter() if tag(x) == "contrib-id" and (x.get("contrib-id-type") or "").lower() == "orcid"]
        orcid = txt(ids[0]).replace("https://orcid.org/", "") if ids else None
        linked = [affiliations[x.get("rid")] for x in contrib.iter() if tag(x) == "xref" and x.get("ref-type") == "aff" and x.get("rid") in affiliations]
        authors.append((name, orcid, contrib.get("corresp") == "yes", list(dict.fromkeys(linked))))
    sections = []
    body = child(root, "body")
    if body is not None:
        for sec in body.iter():
            if tag(sec) == "sec":
                heading = get_text_at(sec, "title")
                paragraphs = [txt(p) for p in sec if tag(p) in ("p", "list", "table-wrap", "fig")]
                body_text = "\n".join(p for p in paragraphs if p)
                if body_text:
                    sections.append((sec.get("sec-type"), heading, body_text))
        if not sections:
            sections.append(("body", "", txt(body)))
    refs = []
    ref_list = next((x for x in root.iter() if tag(x) == "ref-list"), None)
    if ref_list is not None:
        for ref in ref_list.iter():
            if tag(ref) != "ref":
                continue
            cited = next((x for x in ref.iter() if tag(x) == "pub-id" and x.get("pub-id-type") == "doi"), None)
            refs.append((norm_doi(txt(cited)) if cited is not None else None, txt(ref)))
    return dict(doi=doi,title=title,journal=journal,published=published,year=year,
                article_type=root.get("article-type"),abstract=abstract,author_summary=summary,
                fulltext_available=bool(body is not None and txt(body)),
                license=txt(licensing),authors=authors,sections=sections,references=refs)

def connect(db):
    db.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(db))
    con.execute("PRAGMA foreign_keys=ON")
    con.executescript(DDL)
    return con

def ingest_one(con, filename):
    raw = filename.read_bytes()
    doc = parse_xml(raw)
    if doc is None:
        return "other_journal"
    checksum = hashlib.sha256(raw).hexdigest()
    old = con.execute("SELECT xml_sha256 FROM articles WHERE doi=?", (doc["doi"],)).fetchone()
    if old and old[0] == checksum:
        return "unchanged"
    with con:
        con.execute("""INSERT INTO articles
         (doi,title,journal,published,year,article_type,abstract,author_summary,fulltext_available,xml_sha256,xml_source,license,updated_at)
         VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)
         ON CONFLICT(doi) DO UPDATE SET title=excluded.title,journal=excluded.journal,
         published=excluded.published,year=excluded.year,article_type=excluded.article_type,
         abstract=excluded.abstract,author_summary=excluded.author_summary,
         fulltext_available=excluded.fulltext_available,xml_sha256=excluded.xml_sha256,
         xml_source=excluded.xml_source,license=excluded.license,updated_at=excluded.updated_at""",
         (doc["doi"],doc["title"],doc["journal"],doc["published"],doc["year"],doc["article_type"],
          doc["abstract"],doc["author_summary"],int(doc["fulltext_available"]),checksum,str(filename),
          doc["license"],STAMP()))
        for table in ("authorship_affiliations","authorships","sections","article_references"):
            con.execute(f"DELETE FROM {table} WHERE doi=?", (doc["doi"],))
        for position, (name,orcid,corresponding,affs) in enumerate(doc["authors"],1):
            # Names plus optional ORCID are ingest identities, NOT disambiguated people.
            row = con.execute("SELECT author_id FROM authors WHERE original_name=? AND orcid IS ?",(name,orcid)).fetchone()
            if row:
                author_id = row[0]
            else:
                cur = con.execute("INSERT INTO authors(original_name,orcid) VALUES(?,?)",(name,orcid))
                author_id = cur.lastrowid
            con.execute("INSERT INTO authorships(doi,position,author_id,corresponding) VALUES(?,?,?,?)",
                        (doc["doi"],position,author_id,int(corresponding)))
            for a in affs:
                con.execute("INSERT OR IGNORE INTO affiliations(affiliation_text) VALUES(?)",(a,))
                aff_id = con.execute("SELECT affiliation_id FROM affiliations WHERE affiliation_text=?",(a,)).fetchone()[0]
                con.execute("INSERT INTO authorship_affiliations(doi,position,affiliation_id) VALUES(?,?,?)",(doc["doi"],position,aff_id))
        con.executemany("INSERT INTO sections(doi,position,section_type,heading,body) VALUES(?,?,?,?,?)",
                        [(doc["doi"],i+1,*x) for i,x in enumerate(doc["sections"])])
        con.executemany("INSERT INTO article_references(doi,position,cited_doi,citation) VALUES(?,?,?,?)",
                        [(doc["doi"],i+1,*x) for i,x in enumerate(doc["references"])])
    return "updated" if old else "new"

def import_xml(con, source, limit=None):
    if not source.exists():
        raise FileNotFoundError(source)
    paths = ([source] if source.is_file() else source.rglob("*.xml"))
    counts = Counter()
    for i, filename in enumerate(paths):
        if limit is not None and i >= limit:
            break
        try:
            counts[ingest_one(con, filename)] += 1
        except (ValueError, ET.ParseError, OSError, sqlite3.DatabaseError) as e:
            counts["errors"] += 1
            with con:
                con.execute("INSERT OR REPLACE INTO ingest_errors VALUES(?,?,?)",(str(filename),str(e),STAMP()))
        if (i+1) % 1000 == 0:
            print(f"Processed {i+1} XML files: {dict(counts)}",flush=True)
    print("Import summary:",json.dumps(dict(counts),sort_keys=True))

def inventory(con, rows=500):
    """Publisher Solr DOI inventory, independent of XML and author resolution."""
    cursor = "*"
    seen = set()
    count = 0
    while True:
        query = {"q":'journal:"PLOS Neglected Tropical Diseases"',"fq":"doc_type:full","fl":"id,publication_date",
                 "rows":str(rows),"sort":"id asc","cursorMark":cursor,"wt":"json"}
        url = API + "?" + urllib.parse.urlencode(query)
        with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"NTD-Research-Atlas/1.0"}),timeout=90) as h:
            result = json.load(h)
        docs = result["response"]["docs"]
        with con:
            for d in docs:
                doi = norm_doi(d.get("id"))
                if not re.fullmatch(r"10\.1371/journal\.pntd\.\d+", doi):
                    continue
                date = d.get("publication_date")
                con.execute("INSERT INTO publisher_inventory(doi,indexed_date,inventoried_at) VALUES(?,?,?) ON CONFLICT(doi) DO UPDATE SET indexed_date=excluded.indexed_date,inventoried_at=excluded.inventoried_at",
                            (doi,date,STAMP()))
                seen.add(doi)
        count += len(docs)
        print(f"Publisher inventory: {count} / {result['response']['numFound']} indexed records",flush=True)
        next_cursor = result.get("nextCursorMark")
        if not docs or not next_cursor or next_cursor == cursor:
            break
        cursor = next_cursor
        time.sleep(.18)
    # Only prune stale inventory after a complete successful publisher traversal.
    with con:
        con.execute("CREATE TEMP TABLE valid_inventory(doi TEXT PRIMARY KEY)")
        con.executemany("INSERT INTO valid_inventory VALUES(?)",[(d,) for d in seen])
        con.execute("DELETE FROM publisher_inventory WHERE doi NOT IN (SELECT doi FROM valid_inventory)")
    return len(seen)

def report(con):
    def scalar(sql):
        return con.execute(sql).fetchone()[0]
    total = scalar("SELECT count(*) FROM articles")
    inventoried = scalar("SELECT count(*) FROM publisher_inventory")
    missing = scalar("SELECT count(*) FROM publisher_inventory i LEFT JOIN articles a ON a.doi=i.doi WHERE a.doi IS NULL")
    extras = scalar("SELECT count(*) FROM articles a LEFT JOIN publisher_inventory i ON i.doi=a.doi WHERE i.doi IS NULL")
    return {
        "as_of":STAMP(),"article_count":total,"publisher_inventory_count":inventoried,
        "missing_from_xml":missing if inventoried else None,
        "xml_without_inventory":extras if inventoried else None,
        "publisher_coverage_pct":round(100*(inventoried-missing)/inventoried,2) if inventoried else None,
        "abstracts":scalar("SELECT count(*) FROM articles WHERE length(abstract)>0"),
        "fulltext_parsed":scalar("SELECT count(*) FROM articles WHERE fulltext_available=1"),
        "authorship_records":scalar("SELECT count(*) FROM authorships"),
        "distinct_ingest_name_keys":scalar("SELECT count(*) FROM authors"),
        "unresolved_parse_errors":scalar("SELECT count(*) FROM ingest_errors"),
        "annual":[{"year":y,"count":n} for y,n in con.execute("SELECT year,count(*) FROM articles WHERE year IS NOT NULL GROUP BY year ORDER BY year")],
        "article_types":[{"type":t or "unspecified","count":n} for t,n in con.execute("SELECT article_type,count(*) FROM articles GROUP BY article_type ORDER BY count(*) DESC")]
    }

def export(con, target, max_rows=None):
    data = report(con)
    query = """SELECT doi,title,published,year,article_type,abstract,author_summary,fulltext_available
               FROM articles ORDER BY published DESC, doi"""
    if max_rows is not None:
        query += " LIMIT " + str(int(max_rows))
    data["records"]=[]
    for doi,title,published,year,atype,abstract,summary,fulltext in con.execute(query):
        names = [name for (name,) in con.execute("""SELECT a.original_name FROM authorships au
          JOIN authors a ON a.author_id=au.author_id WHERE au.doi=? ORDER BY au.position""",(doi,))]
        data["records"].append({"doi":doi,"title":title,"published":published,"year":year,
          "article_type":atype,"abstract":abstract or "","author_summary":summary or "",
          "fulltext":bool(fulltext),"authors":names})
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(json.dumps(data,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
    print(f"Exported {len(data['records'])} article records to {target}")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("command",choices=["init","import-xml","inventory","export","audit"])
    p.add_argument("source",nargs="?",type=Path)
    p.add_argument("--database",type=Path,default=DEFAULT_DB)
    p.add_argument("--output",type=Path,default=EXPORT)
    p.add_argument("--limit",type=int)
    args=p.parse_args()
    with connect(args.database) as con:
        if args.command=="import-xml":
            if args.source is None: p.error("import-xml requires source path")
            import_xml(con,args.source,args.limit)
        elif args.command=="inventory":
            inventory(con)
        elif args.command=="export":
            export(con,args.output,args.limit)
        elif args.command=="audit":
            print(json.dumps(report(con),indent=2))
        else:
            print("Initialized",args.database)
if __name__=="__main__":
    main()
