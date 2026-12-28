# Pipeline names and structures

The [audit table](data/ntd_drug_audit.csv) covers 314 distinct pipeline labels across 444 organism entries on December 27, 2026. Counts include combinations and study regimens. They are not counts of unique compounds.

Use molecule as the stable key for [structure records](data/ntd_compound_structures.csv), milestones, outcomes and pipeline evidence. Use display_name for the public headings. A name source documents an expanded label or synonym. Generic name unconfirmed means no reliable generic mapping was established in this pass. A chemical identifier or another development code alone does not establish an INN. Program examples illustrate one indication per label.

Filter structure_review to locate gaps.

- Unresolved covers 18 labels with no exact depiction verified. See program_example for the evidence to review.
- Partial identifies nine entries with selected components shown. See structure_note for scope.
- Biologic, Series and Mixture or polymer identify 27 labels that lack one representative small-molecule drawing.
- Added, Existing and Extended to two more organisms track coverage. Paromomycin previously had organism-specific records only on two of four pages.

Regimens display ingredient structures independently of dose, schedule, excipients and formulation. The chemical_form field records selected salts, isomers, prodrugs and representative components. PubChem images load on demand. Image references were checked in rendered HTML and do not guarantee availability of the external image service. The existing published RTI-197 drawing remains local.

The rebuilt species pages contain depictions on 394 of 444 cards, including partial entries, up from 133. Grouped genus pages reuse species cards and are excluded from this count. For future updates, recheck both the source identifier and the displayed component on every affected species page.
