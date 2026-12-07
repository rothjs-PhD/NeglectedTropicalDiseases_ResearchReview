# Minimal deterministic validation of the NTD source data.
# Run from the repository root: source("scripts/check_data.R")
data <- read.csv("data/ntd_taxa.csv", stringsAsFactors=FALSE, check.names=FALSE)
required <- c("panel", "lineage", "subgroup", "disease", "taxon",
              "status", "genetic_tools", "model_system", "note", "include")
stopifnot(all(required %in% names(data)))
stopifnot(nrow(data) > 0L)
stopifnot(!anyNA(data$taxon), all(nzchar(trimws(data$taxon))))
stopifnot(!anyDuplicated(data$taxon))
stopifnot(all(data$panel %in% c("Eukaryota", "Bacteria", "Viruses")))
stopifnot(all(data$include %in% c("yes", "no")))
stopifnot(all(data$status %in% c("WHO NTD", "Context", "Candidate / context")))
stopifnot(all(data$genetic_tools %in%
  c("Established", "Developing", "Partial", "Limited", "Not applicable")))
stopifnot(all(data$model_system %in% c("Established", "Partial", "Limited")))
exceptions <- read.csv("data/ntd_exceptions.csv", stringsAsFactors=FALSE)
stopifnot(all(c("disease", "reason") %in% names(exceptions)))
stopifnot(!anyDuplicated(exceptions$disease))
cat("Validated", nrow(data), "taxa and", nrow(exceptions), "exceptions.\n")
