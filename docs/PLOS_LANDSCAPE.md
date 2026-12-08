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

There are no publisher ORCIDs or affiliation strings in the current committed snapshot. The affiliation filter enables itself when source strings are present. These strings require institution reconciliation before they support institution-level rankings.

The byline audit groups names by Unicode normalization, case, and spacing and counts distinct DOIs. Candidate groups can be split across people with the same name or fail to capture variants and aliases. ORCID grouping uses checksum-valid identifiers carried by publisher authorships and groups across name variants. Missing author identifiers still require corroboration using affiliations, coauthors, and publication histories. The dashboard displays the first 25 byline groups as an audit queue. Their journal bibliographies are a starting point for review. Disambiguated rankings and cross-journal research genealogies require additional evidence.
