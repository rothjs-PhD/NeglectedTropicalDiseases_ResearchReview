"""Check organism scope, author attribution, and the five-year ranking window."""

import unittest

from rank_organism_researchers import build


class OrganismRankingTests(unittest.TestCase):
    def test_organism_scope_identity_and_window(self):
        def work(index, year, title, author, abstract="", kind="Research Article"):
            return {"d": f"10.1371/journal.pntd.{index}", "y": year, "t": title,
                    "a": [author], "x": abstract, "k": kind}

        records = [
            work(1, 2007, "Cryptosporidium parvum", "Jean P. Rivera"),
            work(2, 2021, "C. parvum", "Jean Rivera"),
            work(3, 2021, "Cryptosporidium parvum", "Jean Rivera"),
            work(4, 2024, "Cryptosporidiosis prevalence", "Jean Rivera"),
            work(5, 2024, "C. hominis", "Jean Rivera"),
            work(6, 2025, "C. parvum", "Jean Rivera", kind="Correction"),
            work(7, 2026, "Cryptosporidiosis", "Jean Rivera",
                 "Background: C. parvum is common. Results: C. hominis predominated."),
        ]
        dates = {record["d"]: f'{record["y"]}-07-01' for record in records}
        dates[records[1]["d"]] = "2021-12-07"
        dates[records[2]["d"]] = "2021-12-06"
        affiliations = {"top": [{"name": "Jean P Rivera",
                                 "orcids": ["0000-0002-1825-0097"], "dois": ["1", "2"]}]}
        taxa = [{"taxon": f"Cryptosporidium {species}", "disease": "Cryptosporidiosis"}
                for species in ("parvum", "hominis")]
        snapshot = build({"status": {"as_of": "2026-12-08T02:54:19+00:00"}, "records": records},
                         taxa, {}, dates, affiliations)
        parvum = snapshot["organisms"]["Cryptosporidium parvum"]
        hominis = snapshot["organisms"]["Cryptosporidium hominis"]
        self.assertEqual(parvum["count"], 3)
        self.assertEqual(hominis["count"], 2)
        self.assertEqual(len(parvum["all_time"]), 1)
        self.assertEqual(parvum["all_time"][0]["count"], 3)
        self.assertEqual(parvum["recent"][0]["count"], 1)
        self.assertEqual(parvum["recent"][0]["latest"]["date"], "2021-12-07")


if __name__ == "__main__":
    unittest.main()
