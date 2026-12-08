"""Small self-contained fixtures for the JATS importer (no network required)."""
import importlib.util
from unittest.mock import patch
import tempfile
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("plos_corpus",ROOT/"scripts"/"plos_corpus.py")
corpus=importlib.util.module_from_spec(spec)
spec.loader.exec_module(corpus)

XML=b"""<?xml version="1.0" encoding="UTF-8"?>
<article article-type="research-article">
 <front><journal-meta><journal-title-group><journal-title>PLOS Neglected Tropical Diseases</journal-title></journal-title-group><issn pub-type="epub">1935-2735</issn></journal-meta>
 <article-meta>
  <article-id pub-id-type="doi">10.1371/journal.pntd.0000001</article-id>
  <title-group><article-title>Experimental malaria drug-screen platform</article-title></title-group>
  <pub-date pub-type="epub"><day>03</day><month>2</month><year>2008</year></pub-date>
  <contrib-group>
   <contrib contrib-type="author" corresp="yes"><name><surname>Example</surname><given-names>Ada</given-names></name>
      <contrib-id contrib-id-type="orcid">https://orcid.org/0000-0002-0000-0001</contrib-id>
      <xref ref-type="aff" rid="aff1"/></contrib>
   <contrib contrib-type="author"><name><surname>Second</surname><given-names>Ben</given-names></name>
      <xref ref-type="aff" rid="aff1"/></contrib>
  </contrib-group>
  <aff id="aff1">Example University, New York</aff>
  <abstract><p>We investigated experimental methods for drug discovery.</p></abstract>
  <permissions><license><license-p>Creative Commons Attribution</license-p></license></permissions>
 </article-meta></front>
 <body><sec sec-type="methods"><title>Methods</title><p>A plate-based screen was performed.</p></sec>
 <sec sec-type="results"><title>Results</title><p>Several compounds were discovered.</p></sec></body>
 <back><ref-list><ref id="R1"><element-citation><article-title>Earlier work</article-title><pub-id pub-id-type="doi">10.1234/test</pub-id></element-citation></ref></ref-list></back>
</article>"""

class CorpusTests(unittest.TestCase):
    def test_parse_jats(self):
        doc=corpus.parse_xml(XML)
        self.assertEqual(doc["doi"],"10.1371/journal.pntd.0000001")
        self.assertEqual(doc["published"],"2008-02-03")
        self.assertEqual(len(doc["authors"]),2)
        self.assertEqual(doc["authors"][0][0],"Ada Example")
        self.assertEqual(doc["authors"][0][3],["Example University, New York"])
        self.assertEqual(doc["sections"][0][1],"Methods")
        self.assertEqual(doc["references"][0][0],"10.1234/test")
        self.assertTrue(doc["fulltext_available"])

    def test_other_journal_excluded(self):
        self.assertIsNone(corpus.parse_xml(XML.replace(
            b"PLOS Neglected Tropical Diseases",b"PLOS ONE").replace(
            b"1935-2735",b"1932-6203")))

    def test_idempotent_update_and_reconciliation(self):
        with tempfile.TemporaryDirectory() as d:
            directory=Path(d)
            filename=directory/"article.xml"
            filename.write_bytes(XML)
            with corpus.connect(directory/"db.sqlite") as con:
                self.assertEqual(corpus.ingest_one(con,filename),"new")
                self.assertEqual(corpus.ingest_one(con,filename),"unchanged")
                self.assertEqual(con.execute("SELECT count(*) FROM articles").fetchone()[0],1)
                self.assertEqual(con.execute("SELECT count(*) FROM authorships").fetchone()[0],2)
                self.assertEqual(con.execute("SELECT count(*) FROM authorship_affiliations").fetchone()[0],2)
                updated=XML.replace(b"Several compounds were discovered.",b"One compound was discovered.")
                filename.write_bytes(updated)
                self.assertEqual(corpus.ingest_one(con,filename),"updated")
                self.assertEqual(con.execute("SELECT count(*) FROM sections").fetchone()[0],2)
                with con:
                    con.execute("INSERT INTO publisher_inventory VALUES(?,?,?)",(
                      "10.1371/journal.pntd.0000001","2008-02-03",corpus.STAMP()))
                self.assertEqual(corpus.report(con)["publisher_coverage_pct"],100.0)
                corpus.export(con,directory/"out.json")
                self.assertTrue((directory/"out.json").exists())

    def test_publisher_filter_rejects_partial_documents(self):
        bootstrap_spec=importlib.util.spec_from_file_location("bootstrap_plos_metadata",ROOT/"scripts"/"bootstrap_plos_metadata.py")
        import sys
        sys.modules["plos_corpus"]=corpus
        bootstrap=importlib.util.module_from_spec(bootstrap_spec)
        bootstrap_spec.loader.exec_module(bootstrap)
        def fake_request(params):
            self.assertEqual(params["fq"],"doc_type:full")
            return {"response":{"numFound":2,"docs":[
              {"id":"10.1371/journal.pntd.0000001/abstract","title":"Not a real article"},
              {"id":"10.1371/journal.pntd.0000001","title":"Full source article","publication_date":"2008-02-03","author":["Ada Example"]}]},
              "nextCursorMark":params["cursorMark"]}
        with tempfile.TemporaryDirectory() as d, patch.object(bootstrap,"request",side_effect=fake_request):
            db=Path(d)/"db.sqlite"
            self.assertEqual(bootstrap.collect(db),1)
            with corpus.connect(db) as con:
                self.assertEqual(con.execute("SELECT count(*) FROM articles").fetchone()[0],1)
                self.assertEqual(con.execute("SELECT doi FROM articles").fetchone()[0],
                                 "10.1371/journal.pntd.0000001")

if __name__=="__main__":
    unittest.main()
