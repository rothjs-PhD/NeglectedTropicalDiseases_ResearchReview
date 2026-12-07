#!/usr/bin/env Rscript
# Reconstruct auditable Open Tree of Life synthetic subtrees for cellular NTD taxa.
# For publication: these are evolutionary relationships from a synthetic tree,
# NOT sequence-inferred or time-calibrated evolutionary branch lengths.

options(stringsAsFactors = FALSE)
need <- c("rotl", "ape", "ggtree", "ggtreeExtra", "ggplot2", "readr", "dplyr", "tidyr")
missing <- need[!vapply(need, requireNamespace, logical(1), quietly = TRUE)]
if (length(missing)) stop("Install missing R packages: ", paste(missing, collapse=", "))
library(ggplot2)

dir.create("outputs", showWarnings=FALSE)
dir.create("docs/figures", recursive=TRUE, showWarnings=FALSE)
tab <- readr::read_csv("data/ntd_taxa.csv", show_col_types=FALSE)
stopifnot(!anyDuplicated(tab$taxon))
tab <- tab[tab$include == "yes", , drop=FALSE]

build_panel <- function(panel) {
  rows <- tab[tab$panel == panel, , drop=FALSE]
  if (nrow(rows) < 2) stop("Insufficient taxa for ", panel)
  message("Resolving ", panel, ": ", nrow(rows), " submitted names")
  res <- rotl::tnrs_match_names(rows$taxon, do_approximate_matching=FALSE)
  fields <- c("search_string", "ott_id")
  if (!all(fields %in% colnames(res))) {
    stop("Unexpected TNRS response: ", paste(colnames(res), collapse=", "))
  }
  res <- as.data.frame(res)
  # Preserve all diagnostics and explicitly reject duplicate matches.
  readr::write_csv(res, paste0("outputs/opentree_resolution_", tolower(panel), ".csv"))
  names_available <- !is.na(res$ott_id) & !duplicated(res$search_string) &
    !duplicated(res$search_string, fromLast=TRUE)
  res <- res[names_available, , drop=FALSE]
  matched <- match(tolower(trimws(rows$taxon)), tolower(trimws(res$search_string)))
  good <- !is.na(matched)
  if (!all(good)) message("No exact unique taxonomic match: ",
                         paste(rows$taxon[!good], collapse="; "))
  subset <- rows[good, , drop=FALSE]
  subset$ott_id <- as.integer(res$ott_id[matched[good]])
  if (anyDuplicated(subset$ott_id)) {
    stop("Distinct taxa mapped to the same OTT ID: review TNRS report")
  }
  # 'is_in_tree' can report taxa missing from the current synthetic topology.
  in_tree <- rotl::is_in_tree(subset$ott_id)
  if (is.data.frame(in_tree)) {
    if (!"in_tree" %in% colnames(in_tree)) stop("Unknown is_in_tree schema")
    available <- as.logical(in_tree$in_tree)
  } else {
    available <- as.logical(in_tree)
  }
  if (length(available) != nrow(subset)) stop("Open Tree placement response length mismatch")
  if (anyNA(available)) stop("Indeterminate synthetic-tree membership")
  if (any(!available)) message("Not placed in synthetic tree: ",
                                paste(subset$taxon[!available], collapse="; "))
  subset <- subset[available, , drop=FALSE]
  if (nrow(subset) < 2) stop("Too few placed taxa for ", panel)
  minimum_coverage <- if (panel == "Bacteria") 0.50 else 0.75
  if (nrow(subset)/nrow(rows) < minimum_coverage) {
    stop("Too few taxa placed in ", panel, " synthetic tree: ", nrow(subset),
         "/", nrow(rows), " (required proportion ", minimum_coverage, ")")
  }
  if (nrow(subset) != nrow(rows)) {
    warning("INCOMPLETE Open Tree taxon coverage for ", panel, ": ",
            nrow(subset), "/", nrow(rows),
            "; inspect outputs/opentree_inclusion_", tolower(panel), ".csv")
  }
  resolved <- data.frame(
    taxon=rows$taxon, matched=good,
    ott_id=NA_integer_, in_synthetic_tree=FALSE)
  resolved$ott_id[good] <- as.integer(res$ott_id[matched[good]])
  resolved$in_synthetic_tree[match(subset$taxon, rows$taxon)] <- TRUE
  readr::write_csv(resolved, paste0("outputs/opentree_inclusion_", tolower(panel), ".csv"))

  tr <- rotl::tol_induced_subtree(ott_ids=subset$ott_id, label_format="id")
  ids <- sub("^ott", "", tr$tip.label)
  if (!all(grepl("^[0-9]+$", ids))) {
    stop("Unexpected synthetic tip format; cannot safely relabel: ",
         paste(tr$tip.label, collapse="; "))
  }
  ix <- match(as.integer(ids), subset$ott_id)
  if (anyNA(ix) || anyDuplicated(ix) || length(ix) != nrow(subset)) {
    stop("Open Tree tips did not match exactly the requested taxa")
  }
  tr$tip.label <- subset$taxon[ix]
  tr$edge.length <- NULL
  ape::write.tree(tr, file=paste0("outputs/opentree_", tolower(panel), ".nwk"))

  metadata <- subset[, c("taxon", "status", "genetic_tools", "model_system")]
  names(metadata) <- c("label", "status", "genetic_tools", "model_system")
  order_levels <- c("Limited", "Partial", "Developing", "Established", "Not applicable")
  tracks <- tidyr::pivot_longer(metadata, cols=c("genetic_tools","model_system"),
                               names_to="metric", values_to="maturity")
  tracks$metric <- factor(tracks$metric,
                          levels=c("genetic_tools","model_system"),
                          labels=c("Genetics","Models"))
  tracks$maturity <- factor(tracks$maturity, levels=order_levels)

  p <- ggtree::ggtree(tr, layout="rectangular", branch.length="none",
                      linewidth=0.55, color="#333333")
  p <- ggtree::`%<+%`(p, metadata)
  p <- p +
    ggtree::geom_tippoint(mapping=ggplot2::aes(shape=status),
                          size=2.0, color="#222222") +
    ggtree::geom_tiplab(size=2.9, family="Arial", align=TRUE, offset=0.5) +
    ggplot2::scale_shape_manual(values=c("WHO NTD"=16,"Context"=1,
                              "Candidate / context"=2), drop=FALSE) +
    ggtreeExtra::geom_fruit(
      data=tracks, geom=geom_tile,
      mapping=ggplot2::aes(y=label, x=metric, fill=maturity),
      offset=0.15, pwidth=0.2) +
    ggplot2::scale_fill_manual(
      values=c("Limited"="#eeeeee","Partial"="#bdbdbd",
               "Developing"="#888888","Established"="#373737",
               "Not applicable"="#ffffff"), drop=FALSE) +
    ggplot2::labs(
      title=paste(panel, "— Open Tree of Life synthetic topology"),
      subtitle=paste0(nrow(subset), "/", nrow(rows),
                      " sampled taxa placed; branch lengths not evolutionary time"),
      caption="Source: Open Tree synthetic tree via rotl. Unplaced taxa documented in outputs/.") +
    ggtree::theme_tree() +
    ggplot2::theme(text=ggplot2::element_text(family="Arial"),
                   plot.title=ggplot2::element_text(face="bold",size=15),
                   plot.caption=ggplot2::element_text(size=8),
                   legend.position="bottom")
  height <- max(7, nrow(subset)*0.36 + 2.5)
  stem <- paste0("ntd_", tolower(panel), "_opentree")
  ggplot2::ggsave(paste0("outputs/", stem, ".png"), plot=p,
                  width=17, height=height, dpi=220, limitsize=FALSE)
  ggplot2::ggsave(paste0("outputs/", stem, ".pdf"), plot=p,
                  device=grDevices::cairo_pdf, width=17, height=height, limitsize=FALSE)
  ggplot2::ggsave(paste0("docs/figures/", stem, ".svg"), plot=p,
                  width=17, height=height, limitsize=FALSE)
  message("Saved validated synthetic topology: ", stem)
  invisible(tr)
}
for (panel in c("Eukaryota", "Bacteria")) build_panel(panel)
about <- rotl::tol_about()
about_report <- capture.output(str(about, max.level=2))
writeLines(about_report, "outputs/opentree_synthesis_metadata.txt")
writeLines(c("Open Tree of Life synthetic topology generated with rotl.",
             paste("Retrieved:", format(Sys.time(), tz="UTC", usetz=TRUE)),
             paste("R version:", R.version.string),
             paste("rotl version:", as.character(utils::packageVersion("rotl"))),
             paste("ggtree version:", as.character(utils::packageVersion("ggtree"))),
             paste("ggtreeExtra version:", as.character(utils::packageVersion("ggtreeExtra")))),
           "outputs/opentree_provenance.txt")
