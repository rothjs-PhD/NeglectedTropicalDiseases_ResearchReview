# PLOS NTD article-level corpus — acquisition and reliability

## Scope

**Target journal:** PLOS Neglected Tropical Diseases (ISSN 1935-2735; DOI stem 10.1371/journal.pntd.).
**Years:** journal inception (2007) through latest indexed publication.

This is an **article-level** publication census, not a count extrapolation from selected papers. Every article-type DOI found through the publisher's journal query is inventoried. Corrections, editorials, research articles, systematic reviews and other types remain distinguishable by the publisher's article type. Raw byline names in the first metadata pass are **not** disambiguated identities; no top-25 investigator rankings should be presented as verified until name collisions, ORCIDs and affiliation histories have been reconciled.

## What is deployed in this PR

- \`scripts/plos_corpus.py\`: SQLite schema for DOI-keyed articles, JATS content and version checksums, article-author relationships, affiliation junctions, sections, references, publisher DOI inventory and parse error reporting.
- \`scripts/bootstrap_plos_metadata.py\`: live API-key-free journal-wide enumeration via the **official PLOS Solr API**; retrieves DOI, title, date, publisher article type, author names and returned abstract fields. **No full text or affiliations are claimed from this bootstrap.** A failed pagination traversal aborts without publishing a partial dataset.
- \`scripts/build_plos_corpus_dashboard.py\`: full article list explorer with free text, year, type, PLOS DOI links and import completeness. It preserves the last validated publisher-derived catalog during normal website rebuilds without the large local database.
- \`.github/workflows/bootstrap-plos-corpus.yml\`: independent weekly/manual publisher metadata harvest and static Pages JSON update. It does **not** require OpenAlex or Europe PMC.
- \`tests/test_plos_corpus.py\`: controlled XML fixtures testing parsing, author order/affiliations, excluded journals, references, DOI import idempotence, and source audit.

Until the first successful source harvest the explorer deliberately displays an empty-state and no guessed publication statistics.

## One-time publisher XML acquisition

PLOS explicitly recommends bulk JATS access through **allofplos** rather than individual article-page scraping.

Official sources:
- https://plos.org/text-and-data-mining/
- https://github.com/PLOS/allofplos
- https://api.plos.org/text-and-data-mining.html

Plan **at least 30 GB free space** for the complete all-journal publisher archive and its extracted files. Prefer a local machine or adequate persistent-volume runner; standard GitHub-hosted Actions runners should not be presumed to have enough disk for the bulk archive.

Run:

\`\`\`sh
python -m pip install allofplos
python -m allofplos.update
python -c "from allofplos import get_corpus_dir; print(get_corpus_dir())"
python scripts/plos_corpus.py init
python scripts/plos_corpus.py import-xml /PATH/RETURNED/ABOVE
python scripts/plos_corpus.py inventory
python scripts/plos_corpus.py audit
python scripts/plos_corpus.py export
python scripts/build_plos_corpus_dashboard.py
\`\`\`

The \`import-xml\` command walks all publisher XML, includes only records with the PLOS NTD journal identity and correct DOI stem, and skips unchanged records via SHA-256. The importer preserves abstract, article type, full text sections, source XML checksums, author order, original institutional strings and reference citations. It does **not** currently extract funding details, figure captions, all nested paragraph content, contributor role semantics or robust author entity matching; these will be added in subsequent ingestion iterations. The XML file itself remains outside Git.

The \`inventory\` command enumerates official PLOS journal DOIs and records the set difference against XML articles. The \`audit\` report measures inventoried DOI coverage, abstract availability, parsed full text and XML failures. A corpus must not be called complete until missing DOI exceptions are investigated.

**Important:** \`bootstrap_plos_metadata.py\` produces a DOI-complete *metadata index* according to the publisher search API; it must not be confused with complete JATS full-text availability. Its author lists are byline names and should not yet be used to claim investigator identity or institutional productivity.

## Publishing

On merge, the metadata GitHub Action runs automatically on its initial workflow-file push to \`main\`; subsequent runs are scheduled weekly and can also be dispatched from Actions. It commits \`docs/publications/corpus-index.json\` and \`docs/publications/corpus.html\` to GitHub Pages. The site-building workflow links to this explorer from \`docs/publications/index.html\` and does not clear validated exports when SQLite is absent in the runner.

The metadata bootstrap produces a suitable early atlas explorer without requiring the 7+ GB archive. When XML is imported, regenerate the explorer on a machine with the database and publish its validated static JSON separately. The SQLite file and raw archive are intentionally Git-ignored.

The journal's original aggregate/OpenAlex-based report is left in place for historical comparison. It does not serve as the canonical publication census.

## Next scientific phases

1. Add XML article version provenance and corrections relationships; parse full text, tables, structured abstracts and supplementary material robustly.
2. Normalize author identities through ORCID, multiple institutional histories and verified disambiguation; produce top-25 rankings by unique journal articles.
3. Build reproducible, multilabel organism and study-class classifications using title, abstract and relevant JATS full-text evidence, with review confidence and classifier version.
4. Build evidence-linked disease × method × year visualization and richer treatment-stage indicators; maintain journal corpus distinct from broader author career bibliographies.
5. For the top 25 authors, expand beyond PLOS NTD into cross-journal career histories, with source-backed research lineages comparable in rigor to the detailed Wesley Van Voorhis tree.
