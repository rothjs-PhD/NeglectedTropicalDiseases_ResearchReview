# Molecular mechanism review · v1.1

28 December 2026 · Living review. The denominator is the current [therapeutic pipeline](../data/ntd_therapeutic_pipeline.csv). Add eligible therapies as evidence is verified. Recalculate totals after each build. A dated Git revision provides historical context without restricting additions.

## How to read an entry

Each taxon and therapeutic name defines a review unit. The [review table](../data/ntd_molecular_mechanisms.csv) supersedes the legacy mechanism text for assessed rows. Earlier data remain available for continuity. The [bibliography](../data/ntd_mechanism_evidence.csv) uses stable keys to associate a paper with multiple rows. The scope and summary govern what that paper supports in each species. Dates in history are dated observations from the identified literature. They do not assert priority. An absent date means unverified.

Evaluate three claims independently. The target field names a direct partner or explicitly qualified candidate. The mechanism field asks whether that interaction explains activity. Resistance requires evidence explaining a difference in drug susceptibility. State the biological setting and separate experimental observations, natural variation and evidence from patients. Lack of clinical benefit alone establishes none of these claims.

| Grade | Display | Rule |
|---|---|---|
| A | ✓ Established | Independent convergent evidence supports causality for this precise claim. |
| B | ✓ Established | Strong direct evidence justifies the stated scope. Explain residual uncertainty. When the causal link remains speculative use C for that mechanism even if binding earns B. |
| C | ◇ Proposed | Experimental support with an unresolved causal step or credible competing explanation. |
| D | ◇ Proposed | Indirect evidence such as class or species analogy. |
| U | ? Unknown | Reviewed without sufficient evidence for a defensible assignment. Include disputed hypotheses in the text. |
| NA | — Not yet assessed | Pending review. Exclude from claims about biological unknowns. |

Classify only the named compound or stated series. Distinguish metabolites and combinations. Direct activity in a species does not transfer a mechanism from another species. Specify host and symbiont involvement when applicable. Keep trial outcomes and target grades independent. For a dated cessation, reconstruct knowledge from publications available by that date. A negative trial or safety report alone cannot date a program decision.

## Batch 3 · Cryptosporidium

Search date 28 December 2026. Search of indexed PubMed, PMC, publisher and structural records using genus, both species, compound names, series, target synonyms and terms for mechanism, binding, stage activity, resistance, clinical outcome and pharmacokinetics. Cross-check against Atlas citations and complementary studies. Include material direct evidence, contradictory studies and clinically informative or cross-species comparators. Link each material report identified, without a reference cap. Keep analog evidence separate. Prefer final papers over preprints. Deduplicate by PMID, DOI or structure identifier. Citation years use journal issue dates where available. The clofazimine trial appeared online in 2020 and in print in 2021.

Search families included nitazoxanide/tizoxanide, PFOR/PNO and amixicile, EDI048/KDU731 and PI4K, MMV665917 and triazolopyridazines, BKI-1708 and CDPK1, 2093 and MetRS, CpNMT, dual-active kinase inhibitors and Giardia, AN7973/AN3661 and CPSF3, clofazimine and NDH2, and paromomycin, geneticin and ribosomes.

The [log](../data/ntd_mechanism_review_log.csv) records review units and evidence keys. Access labels describe the material checked, including indexed abstracts and article excerpts. This is a single-pass literature assessment with targeted follow-up. Full texts were not uniformly accessible. No independent duplicate screening or exhaustive retrieval is implied. U means unresolved within this search. Recheck when new evidence appears.

KDU731 had supporting PI4K pharmacology before the 2024 safety report. Clofazimine's 2026 activation evidence was unavailable at its initial trial report. Do not infer individual causes of trial failure from later experimental results.

## Continuing the review

Read the [batch schedule](../data/ntd_mechanism_batch_tracker.csv) in execution order. Compare the current pipeline against the review table by taxon and molecule. Reopen any incomplete taxon. Next is batch 1, L. donovani, then 2A and 2B. Divide batches 26 and 27 into three manageable groups each at review time. The [candidate list](../data/ntd_mechanism_expansion_queue.csv) holds additional evidence pending integration. It is not an exclusion list.

For each batch verify species, source identifiers, evidence direction and mechanistic timeline. Preserve pipeline outcomes, structures and references. Rebuild individual and grouped profiles and verify filtered card counts and links before reporting publication.
