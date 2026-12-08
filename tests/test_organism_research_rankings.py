"""Check organism scope, author attribution, and the five-year ranking window."""

import unittest
from xml.etree import ElementTree as ET

from collect_plos_author_roles import authorship

from rank_organism_researchers import build


class OrganismRankingTests(unittest.TestCase):
    def test_organism_scope_identity_and_window(self):
        def work(index, year, title, author, abstract="", kind="Research Article"):
            return {"d": f"10.1371/journal.pntd.{index}", "y": year, "t": title,
                    "a": [author, "Uncredited Middle Author"], "x": abstract, "k": kind}

        records = [
            work(1, 2007, "Genetic diversity of Cryptosporidium parvum", "Jean P. Rivera"),
            work(2, 2021, "C. parvum pathogenesis and drug development", "Jean Rivera"),
            work(3, 2021, "Cryptosporidium parvum treatment efficacy", "Jean Rivera"),
            work(4, 2024, "Cryptosporidiosis prevalence", "Jean Rivera"),
            work(5, 2024, "C. hominis genotype distribution", "Jean Rivera"),
            work(6, 2025, "C. parvum pathogenesis", "Jean Rivera", kind="Correction"),
            work(7, 2026, "Cryptosporidiosis", "Jean Rivera",
                 "Background: C. parvum is common. Results: C. hominis genotype distribution varied."),
            work(8, 2026, "Cryptosporidium parvum prevalence", "Jean Rivera"),
            work(9, 2026, "C. parvum vaccine efficacy", "Jean Rivera"),
            work(10, 2026, "Cryptosporidium parvum in a field report", "Jean Rivera"),
        ]
        dates = {record["d"]: f'{record["y"]}-07-01' for record in records}
        dates[records[1]["d"]] = "2021-12-07"
        dates[records[2]["d"]] = "2021-12-06"
        affiliations = {"top": [{"name": "Jean P Rivera",
                                 "orcids": ["0000-0002-1825-0097"], "dois": ["1", "2"]}]}
        taxa = [{"taxon": f"Cryptosporidium {species}", "disease": "Cryptosporidiosis"}
                for species in ("parvum", "hominis")]
        roles = {record["d"]: [{"name": record["a"][0], "co_first": True, "corresponding": True}]
                 for record in records}
        snapshot = build({"status": {"as_of": "2026-12-08T02:54:19+00:00"}, "records": records},
                         taxa, {}, dates, affiliations, roles)
        parvum = snapshot["organisms"]["Cryptosporidium parvum"]
        hominis = snapshot["organisms"]["Cryptosporidium hominis"]
        self.assertEqual(snapshot["matched_dois"], 5)
        self.assertEqual(parvum["count"], 3)
        self.assertEqual(hominis["count"], 2)
        self.assertEqual(len(parvum["all_time"]), 1)
        self.assertEqual(parvum["all_time"][0]["count"], 3)
        self.assertEqual(parvum["recent"][0]["count"], 1)
        self.assertEqual(parvum["recent"][0]["latest"]["date"], "2021-12-07")
        self.assertEqual(parvum["recent"][0]["latest"]["roles"], ["Co-first author", "Corresponding author"])

    def test_jats_distinguishes_equal_first_and_equal_senior(self):
        def contributor(given, surname, references="", attributes=""):
            return (f'<contrib contrib-type="author" {attributes}><name>'
                    f'<given-names>{given}</given-names><surname>{surname}</surname></name>'
                    f'{references}</contrib>')

        equal_first = '<xref ref-type="fn" rid="first"/>'
        equal_senior = '<xref ref-type="fn" rid="senior"/>'
        correspond = '<xref ref-type="corresp" rid="mail"/>'
        byline = (
            contributor("First", "Example", equal_first)
            + contributor("Second", "Example", equal_first + correspond)
            + contributor("Middle", "Example")
            + contributor("Senior", "Example", equal_senior)
            + contributor("Final", "Example", equal_senior, 'corresp="yes"')
        )
        article = ET.fromstring(
            '<article><front><article-meta><article-id pub-id-type="doi">'
            '10.1371/journal.pntd.0000001</article-id><contrib-group>'
            + byline + '</contrib-group><author-notes>'
            '<fn id="first" fn-type="equal"><p>These authors contributed equally to this work.</p></fn>'
            '<fn id="senior" fn-type="equal"><p>These authors share senior authorship.</p></fn>'
            '<corresp id="mail">Correspondence</corresp></author-notes></article-meta></front></article>'
        )
        doi, roles = authorship(article)
        self.assertEqual(doi, "10.1371/journal.pntd.0000001")
        self.assertEqual([(row["position"], row["co_first"], row["corresponding"]) for row in roles],
                         [(0, True, False), (1, True, True), (4, False, True)])
        article.find("front/article-meta/author-notes/fn").clear()
        _, roles = authorship(article)
        self.assertEqual([row["position"] for row in roles], [1, 4])


if __name__ == "__main__":
    unittest.main()
