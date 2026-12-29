# Molecular mechanism review · v1.16

29 December 2026 · Living review. The denominator is the current [therapeutic pipeline](../data/ntd_therapeutic_pipeline.csv). Add eligible therapies as evidence is verified. Recalculate totals after each build. A dated Git revision provides historical context without restricting additions.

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

## Batch 1 · Leishmania donovani

28 December 2026. The current pipeline has 15 records for this species, including three combinations and two regimen-specific repeat entries. The unit is a program or regimen within a taxon. Counts cannot be interpreted as independent molecules. The [review log](../data/ntd_mechanism_review_log.csv) and [bibliography](../data/ntd_mechanism_evidence.csv) link 79 publications and three structures to this batch. One paper is shared with Batch 3.

Searched web-indexed PubMed, PMC, publisher, DNDi and PDB records using species, visceral leishmaniasis, agent and alias terms with target, mechanism, structure, activity, susceptibility, pharmacology and trial terms. Followed up candidate mechanisms, competing interpretations and historical trial records. Search families included LXE408/GNF6702, GSK3494245/DDD01305143, DNDI-6899/GSK3186899/DDD853651, DNDI-6174/bc1, DNDI-0690/compound 79, fexinidazole/metabolites, DNDI-6148/CPSF3, AR-12/197/lysozyme, sitamaquine/complex II, amphotericin B/sterols, paromomycin/translation, miltefosine/lipid transport and antimonials/redox. Retained the final Gurysh paper in place of the overlapping preprint. Some records were available only through indexed summaries. This is single-reviewer curation without a claim of exhaustive full-text coverage.

* For a prodrug, the grade applies to the activation event named on the card. The final toxic partner may remain unidentified.
* For combinations, grade evidence for the joint explanation. C means that component evidence and/or interaction studies support a proposal. It does not downgrade an established individual drug or establish a shared target. U for resistance means that no regimen-specific molecular explanation met the threshold.
* For a repeated formulation, grade shared pharmacology consistently. Assess clinical outcomes separately. A laboratory resistance grade applies to the underlying drug in the indicated model. It does not explain a geographically specific patient outcome.
* Later publications can inform today's assessment. The dates in history distinguish evidence available at program decisions from subsequent reports. Dates refer to available reports unless specifically identified as study events.

## Batch 4 · Giardia duodenalis

28 December 2026. Reviewed all 12 current entries against 65 primary reports, including two papers shared with Batch 3. Searched web-indexed PubMed, PMC and journal records for Giardia duodenalis, G. intestinalis and G. lamblia with drug and series names, targets, biochemical activity, susceptibility, clinical response and resistance. Follow-up topics included kinase selectivity, MetRS, nitro drug activation, protein adducts, DNA damage, PFOR, tubulin binding, ribosome structures and quinacrine localization. Indexed abstracts and article excerpts were available unevenly. This single-reviewer search may miss material studies and does not establish priority.

For nitro drugs, distinguish evidence for activation from downstream injury. For kinase inhibitors, a chemical class or mammalian target alone leaves a parasite target unresolved. Clinical comparator papers and structural context are included as such. A shared bibliography entry can have different implications for each organism.

## Batch 8 · Schistosoma mansoni

28 December 2026. Reviewed all 15 pipeline entries using 49 journal articles and two explicitly labeled preprints. Searched web-indexed PubMed, PMC, publisher, trial and DNDi records by species, drug, series, identifier, activation, target, response and life stage. Followed evidence for praziquantel enantiomers and TRP channels, AR102 and aryl hydantoins, antimalarial combinations, macrocyclic lactones, oxamniquine derivatives and sulfotransferases, emodepside, M5493, PBT thiazoles, p97 and stem cell proliferation. Access included indexed abstracts and article excerpts. This single-reviewer assessment may miss material studies.

Grades apply to the exact scope identified on the card. Distinguish prodrug activation from downstream lesions, a compound from its metabolites, and individual drug evidence from explanations for a combination. For arpraziquantel the resistance grade concerns the active molecule. Keep related chemical series distinct. Preprints provide context only. Clinical studies spanning species require species-specific interpretation.

## Batch 9 · Schistosoma haematobium, S. japonicum and S. mekongi

28 December 2026. Reviewed 11, three and two current entries respectively. The 16 entries draw on 59 distinct publications, including 40 additions to the bibliography. Reports may share cohorts. Searched web-indexed PubMed, PMC and journal records using species, drugs, synonyms, mechanisms, stage effects, susceptibility, receptor pharmacology and trial identifiers. Follow-up covered R-praziquantel, expressed TRPM channels, hydantoins, antimalarial combinations, macrocyclic lactones, oxamniquine derivatives, mefloquine and haem, SjHAT1 and DW-3-15. Single-reviewer assessment of indexed reports and available article excerpts. Full texts were not uniformly available.

Use direct receptor evidence only for the species tested. Separate tissue injury from demonstrated target engagement. In combinations the grade reflects evidence for the joint explanation. Keep DW-3-15 separate from the commercial inhibitor panel. The expansion queue records potential additions pending separate pipeline review.

## Batch 10 · Onchocerca volvulus · 28 December 2026

All 19 baseline entries assessed. The cumulative table contains 94 of 444 pairs. The schedule remains keyed by taxon. Derive completion by matching the exact taxon and molecule against the current pipeline and log.

Searches combined organism names, candidate codes and aliases (CC6166, flubentylosin, rifampin, DEC) with channel pharmacology, tubulin, secretion, embryogenesis, Wolbachia, autophagy, depletion, suboptimal response, resistance, trials and receptor structures. Sources included web-indexed PubMed records, article excerpts, trial records and DNDi. This is a single-reviewer assessment. Full-text coverage and historical priority are incomplete.

Grade direct recombinant inhibition separately from its role in whole-worm effects. For antibiotics, a proposed bacterial binding site can accompany an established effect of symbiont depletion. Distinguish skin microfilariae from nodule adults and temporary suppression from sterilization. Interpret genotype associations as candidate explanations. A registered arm establishes design only. Separate funding decisions from experimental outcomes. Keep newly identified monotherapies and related-species combinations in the expansion queue.

## Batch 11 · Lymphatic filariasis · 28 December 2026

Reviewed 10 Wuchereria bancrofti, seven Brugia malayi and three Brugia timori entries. Cumulative coverage is 114/444. Seven potential additions remain outside the denominator.

Searched indexed PubMed records and DNDi reports by species, therapeutic names and aliases, including DEC, triple therapy, AWZ1066S, flubentylosin, BSP and AsnRS. Follow-up searches covered channel electrophysiology, host clearance, microfilarial persistence, adult imaging, Wolbachia, autophagy, enzyme inhibition, antigen decline and β-tubulin selection. Single-reviewer synthesis from available abstracts, indexed reports and excerpts. Date sequences are documented milestones, not verified priority claims.

Grade experimental effects within their stated scope. Transient muscle excitation, bacterial depletion and enzyme inhibition have different evidentiary requirements from clinical cure. Separate the albendazole sulfone observation from the parent drug and related scaffolds from the original hits. Treat a protocol as study design only. A candidate allele in another regimen is indirect evidence at most. The 2025 TRP-2b report is explicitly marked as a preprint.

## Batch 12 · Intestinal nematodes · 28 December 2026

Assessed 11 Ascaris lumbricoides and nine Necator americanus entries. Total 134/444. Five candidates were queued separately.

Searches used indexed PubMed reports, regulatory information, sponsor material and trial records. Combined species and agent names, formulation and trial identifiers with ACR-16, cholinergic subtypes, SLO-1, chloride conductance, pharyngeal activity, tubulin, resistance, egg reduction and coadministration. Single-reviewer assessment from available reports, selected excerpts and abstracts. Historical dates identify documented observations without establishing priority.

Label pig Ascaris results as extrapolations. Separate a weak receptor response from a dominant whole-worm pathway and record an inactive receptor as negative evidence. Intrinsic differences in susceptibility do not establish treatment-selected resistance. Do not assign pooled hookworm outcomes to Necator alone or infer monotherapy activity from a coadministered formulation. Registry and product records describe scope. Dates for these records refer to updates or document identifiers.

## Batch 13 · Four nematode profiles · 28 December 2026

Reviewed 10 Trichuris trichiura, five Strongyloides stercoralis, four Ancylostoma ceylanicum and one Dracunculus medinensis entries. Cumulative coverage is 154/444. The expansion queue contains additional candidates for review, including indirect model evidence.

Searches combined species names, regimens, trial identifiers and source DOIs with oxantel receptors, SLO-1, GluCl, tubulin variation, larval responses, immune status, drug interactions, geographic efficacy, species identity and canine or ferret outcomes. Indexed PubMed reports and publisher excerpts were assessed by one reviewer. Access and chronology are incomplete. Dates indicate observations, not verified priority.

Preserve Trichuris spp. outcomes as reported. Reconsider older morphology-based attributions in light of T. incognita without reassigning participants retrospectively. Grade a laboratory resistance phenotype separately from evidence for its molecular cause. Treat additional ivermectin doses as a schedule hypothesis. Distinguish worm fertility, larval infectivity, adult clearance and symptom relief. Historical comparator arms and surrogate-only combinations stay outside the denominator.

## Batch 14 · Liver flukes

28 December 2026. Searched indexed PubMed, PMC, journal and ClinicalTrials.gov records by species, compound and metabolite with terms for tubulin, channel function, tegument, uptake, resistance, efficacy, developmental stage and animal model. Matched ten pipeline entries. Record dates as earliest located observations. Access to older reports sometimes stopped at indexed metadata. No discontinuation decision was verified.

Assign B to direct activation of recombinant Cs.TRPM_PZQ and C to the causal link to worm clearance. Keep the mapped dominant triclabendazole resistance phenotype (B within the genetic study) separate from identification of its causal gene. The contribution of iron to OZ78 activation has experimental support despite an unknown molecular target. Separate the 1975 rabbit evidence for hexachlorophene from its later screen and the 2024 hamster monotherapies from rat combination therapy. Historical animal evidence informs the highest demonstrated stage without asserting ongoing development.

## Batch 15 · Echinococcus

28 December 2026. Compared 10 alveolar and 7 cystic disease entries against PubMed, PMC, publisher, conference and preprint records using species and drug names with aliases, benzimidazole metabolites, tubulin, germinative cells, pharmacokinetics, resistance, respiration, viability, relapse and host immunity. Retain historical E. granulosus labels at species-complex level where genotyping is unavailable. No documented program cessation was inferred from an animal result.

Separate intestinal worms, protoscoleces, germinal cells, intact cysts, host imaging and recurrence. Functional inhibition or uncoupling can earn B in isolated cells without establishing a specific binding partner or explaining cure. For the combination the grade applies to the joint assignment. For albendazole in alveolar disease C for resistance denotes proposed intrinsic cellular tolerance, based partly on an explicitly flagged 2026 preprint. Regrowth alone does not establish acquired resistance. Record online year for advance publication and flag subsequent issue year. Count corrections as linked records, never independent experiments.

## Batch 16 · Taenia solium

29 December 2026. Matched six pipeline entries. Searched indexed PubMed, PMC, publisher and ClinicalTrials.gov records by species, compound, metabolite and combinations with taeniasis, cysticercosis, evagination, secretion, calcium, tubulin, GST kinetics, resistance, pharmacokinetics, treatment failure and clearance. Separate adult expulsion, tissue cyst viability, imaging, inflammatory outcomes and seizures. Distinguish pig muscle from brain, and clinical exposure changes from direct combination effects. Mixed Taenia cohorts and related cestode experiments require explicit qualification. Grade i7 B for biochemical target inhibition and U for the mechanism of whole-parasite activity. No verified program cessation was identified. Registry year denotes the reviewed update.

## Batch 6 · Trypanosoma cruzi

29 December 2026. Matched all seven baseline therapies. Searched PubMed, PMC, publisher and registry records, DNDi, Novartis and European project reports by organism, aliases, metabolites, activation, molecular targets, resistance, persistence, pharmacokinetics, relapse, trial names and development decisions. See the [program decision review](chagas_program_decisions.md) for chronology, competing explanations and additional queue candidates.

Grade activation separately from the terminal toxic lesion and distinguish laboratory resistance from clinical recurrence. Use the trial-specific PCR definition and time window. Patient withdrawal, a negative endpoint, a sponsor hold and an explicit decision to stop a regimen have separate meanings. Record the first verified public report without assigning an unobserved internal date. Keep combination arms and subsequent sponsor activity distinct. Supplemental decision sources live in the evidence register and narrative without creating additional baseline entries.

## Batch 7 · African trypanosomiasis

29 December 2026. Matched seven therapies. Searched PubMed, PMC, publisher records, DNDi, WHO and SEC by subspecies, stage, drug names, metabolites, uptake, activation, resistance, toxicity and development status. Separate parasite entry from lethal targets, component susceptibility from regimen failure and sponsor decisions from clinical guidance. See the [program decision review](hat_program_decisions.md) for scope and limitations.

## Batch 2A · Old World Leishmania

29 December 2026. Matched 7 infantum, 2 major and 8 tropica entries. Searched PubMed, PMC, publisher records, indexed trial summaries and DNDi by species, aliases, targets, susceptibility, clinical outcomes, delivery, discontinuation and sponsor status. Separate isolate activity from direct target evidence, veterinary observations from human outcomes and formulation effects from the active drug. Count shared trial events once. See the [program decision review](old_world_leishmania_program_decisions.md) for chronology and access limits.

## Batch 2B · New World Leishmania

29 December 2026. Matched all 14 pipeline entries: one mexicana, four panamensis, five braziliensis and four guyanensis. Cumulative coverage is 232/444. Searched web-indexed PubMed, PMC, journals, sponsor records and indexed registry mirrors by species (including historical subspecies names), active ingredients, aliases and formulations with terms for uptake, lipid and redox metabolism, chromosomal somy, AQP1, MRPA, ABCA3, Ros3, proteasomes, ribosomes, sterols, pentamidine, clinical response and explicit trial/program discontinuation. Followed negative and competing mechanistic evidence through 2026 where located. Material reports are linked by persistent identifiers. This is a single-reviewer assessment of indexed abstracts, publisher excerpts and selected article passages, not an exhaustive or independently replicated full-text systematic search. Some publication author/DOI metadata require further verification; PMID or DOI links identify those records.

Distinguish transport-dependent resistance from lethal binding targets. A for L. braziliensis miltefosine and L. guyanensis SbIII refers to convergent evidence in studied isolates or experimental lines, not universal clinical prediction. Host ABCA3 is a disposition modifier. Formulation failure is not evidence of resistance to an active molecule. Count the two-species Anfoleish program once and distinguish the terminated Bahia/Manaus registry record from the independent Manaus open trial. Do not assign later CYP5122A1 findings to the historical decision. See [New World program decisions](new_world_leishmania_program_decisions.md) and the [structured decision table](../data/ntd_new_world_leishmania_program_decisions.csv).

## Continuing the review

Read the [batch schedule](../data/ntd_mechanism_batch_tracker.csv) in execution order. Compare the current pipeline against the review table by taxon and molecule. Reopen any incomplete taxon. Batches 3, 1, 2A, 2B, 4, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15 and 16 have been assessed. The scheduled helminth reviews are complete. All scheduled Leishmania reviews are complete. Resume with batch 5 (Entamoeba histolytica). Batch 17 begins the ectoparasites. Divide batches 26 and 27 into three manageable groups each at review time. The [candidate list](../data/ntd_mechanism_expansion_queue.csv) holds additional evidence pending integration. It is not an exclusion list.

For each batch verify species, source identifiers, evidence direction and mechanistic timeline. Preserve pipeline outcomes, structures and references. Rebuild individual and grouped profiles and verify filtered card counts and links before reporting publication.
