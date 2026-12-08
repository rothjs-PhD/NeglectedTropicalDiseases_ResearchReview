# PLOS NTD Research Landscape

[Open the dashboard](publications/landscape.html) or [search the publisher index](publications/corpus.html).

## Corpus and unit of analysis

The committed census contains 13,513 distinct publisher-indexed PLOS NTD DOIs and 12,303 abstract excerpts. The existing export capped abstracts at 1,200 characters. The current exporter preserves complete available abstracts and carries forward publisher ORCIDs and affiliation strings when they exist in SQLite. The dashboard runs against the same DOI census as the article explorer. A CSV export captures the active selection and rule version.

## Classification

Version 1.0 applies case-insensitive rules to the title and abstract. It records organism mentions, study methods, research objectives, and therapeutic-development stages separately. Multiple labels can apply to the same DOI. An organism mentioned in background text or as a comparator can count alongside the focal organism. A phase or clinical trial may be referenced by an article about a different study. Experimental screening requires explicit experimental screen language. Population and diagnostic screening appear under a separate method. A high-throughput assay by itself does not establish that a screen was run.

Publisher article types remain filterable, including corrections, retractions and editorials. Scientific rules skip corrections, retractions, expressions of concern, and editorial notes. Missing abstracts, possible truncation, unresolved labels, and experimental screening or stage assignments are review flags. A label count measures what the rules found in the indexed text.

## Pilot manual review

Ten articles were selected uniformly without replacement from the committed census using Python's `random.Random(772).sample(records, 10)`. The pilot used available titles and abstracts to annotate 18 focal organism, method, and objective labels. `node tests/test_plos_landscape.mjs` compares the frozen labels against the classifier and prints exact misses. The initial run recovered **14 of 18** focal labels. Vocabulary gaps included Crimean-Congo hemorrhagic fever virus, gambiense human African trypanosomiasis, and Yersinia pestis. The rules also missed the focal mechanistic finding in the Crimean-Congo hemorrhagic fever paper. This is a small recall check. Precision, background-mention attribution, stage accuracy, and corpus-wide accuracy remain unmeasured. Separate regression cases exercise clinical trials and the distinction between a high-throughput assay and a screen.

In this snapshot, 8,132 DOIs received organism labels, 5,313 method labels, 7,424 objective labels, and 145 stage labels. Review flags appear on 13,044 records, in large part because of the old abstract export limit. Flags can be filtered individually.

## Affiliations and researcher identity

The [OpenAlex authorship index](https://help.openalex.org/data/authorships/) supplies institution IDs and externally disambiguated author IDs. The collector queries ISSN 1935-2735 in year batches and joins on the exact publisher DOI. Each DOI contributes once to each institutional affiliation or author ID. A multi-institution paper can contribute to several institutions. The committed OpenAlex snapshot joined 13,489 of 13,513 census DOIs and supplied institution matches for 13,058. It includes 117,334 authorship records with valid OpenAlex author IDs, across 62,021 distinct IDs. These counts reflect OpenAlex coverage and grouping.

The leaderboard ranks author IDs by distinct journal DOIs and includes ties at rank 25. Each result links to its OpenAlex record, available ORCIDs, and the observed PLOS NTD bibliography. Audit the cutoff and possible author splits or merges before using the order as a definitive ranking. The journal history and first and last observed dates cover this journal. A career genealogy requires cross-journal bibliographies and manual review of project continuity.

The publisher export itself has no ORCIDs or affiliations. The accompanying byline audit groups names by Unicode normalization, case, and spacing to help surface discrepancies with OpenAlex. When source ORCIDs are present, the publisher identity summary counts checksum-valid identities. Missing identifiers still require corroboration using coauthors, affiliations, and publication histories.

Refresh the OpenAlex snapshot against the current publisher census with a fresh cache directory. An optional `OPENALEX_API_KEY` increases the request budget.

```bash
python scripts/collect_plos_openalex.py --cache /tmp/plos-openalex-new
```
