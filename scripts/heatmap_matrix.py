"""Populate and arrange the homepage NTD evidence matrix."""

from collections import defaultdict
import csv
from html import escape
import json
import re
from statistics import mean

from atlas_pipeline_stages import STAGES


GENOME_COLUMN = "Genome assembly"
GENOME_STATUS = {
    "mito": (0, "Mito only", "A mitochondrial genome is reported. No public nuclear reference was found in the reviewed sources."),
    "draft": (1, "Draft", "Nuclear contigs or scaffolds are available. A chromosome-scale reference was not established in the reviewed record."),
    "chromosome": (2, "Chr. scale", "A chromosome-scale assembly is available. Gaps, incomplete chromosome ends, or unplaced sequence may remain."),
    "complete": (3, "Complete", "A Complete Genome archive record or publication supports a complete representative chromosome set or viral genome."),
}
METHODS = (
    "Targeted editing", "Stable transgenesis", "RNAi / CRISPRi", "Infection model",
    "Biochemical assays", "Phenotypic screening", "Pooled screening", "Genome-scale screening",
)
MILESTONES = (*STAGES[:STAGES.index("Phase III")], "Phase II (unspecified)", *STAGES[STAGES.index("Phase III"):])
PRIORITY = (
    "Burden DALYs", "Research publications*", "Unique first or corresponding authors",
    "Research funding coverage", "R&D funding USD", "Neglect index", "Pipeline records", "Methods", "Papers",
)
COLUMN_GROUPS = (
    ("Tools and models", (GENOME_COLUMN, *METHODS)),
    ("Therapeutic milestones", MILESTONES),
    ("Burden and research coverage", PRIORITY),
)
COLUMNS = ("Organism", "Group", *(label for _, columns in COLUMN_GROUPS for label in columns))
REVERSED = {"Burden DALYs", "Neglect index"}
LOG_SCALES = set(MILESTONES) | {
    "Biochemical assays", "Phenotypic screening", "Pipeline records", "Papers",
    "Research publications*", "Unique first or corresponding authors", "Burden DALYs", "R&D funding USD",
}


def number(text):
    return int(text) if text else None


def percentile(value, values):
    below = sum(other < value for other in values)
    tied = values.count(value)
    return (below + (tied - 1) / 2) / (len(values) - 1) if len(values) > 1 else 0.5


def intensity_rows(inputs, publications):
    comparisons = {}
    for row in inputs.values():
        key = row["comparison_key"]
        if not key:
            continue
        burden, funding = number(row["burden_dalys"]), number(row["funding_usd"])
        count = publications["diseases_2023"].get(key)
        if burden and funding is not None and count is not None:
            values = (count * 100_000 / burden, funding / burden)
            if key in comparisons and comparisons[key] != values:
                raise ValueError(f"Inconsistent disease-level observations for {key}")
            comparisons[key] = values
    papers, funding = map(list, zip(*comparisons.values())) if comparisons else ([], [])
    return {
        key: (round(100 * (1 - mean((percentile(pub, papers), percentile(usd, funding)))), 1), pub, usd)
        for key, (pub, usd) in comparisons.items()
    }


def escape_text(value):
    return escape(str(value), quote=True)


def numeric_cell(value, note, display=None, scope=""):
    if value is None:
        return f'<td class="evidence-missing" title="{escape_text(note)}">—</td>'
    qualifier = f' <small>{escape_text(scope)}</small>' if scope else ""
    return (f'<td data-value="{value}" title="{escape_text(note)}">'
            f'{escape_text(display if display is not None else format(value, ","))}{qualifier}</td>')


def rows_by_taxon(csv_path):
    with csv_path.open(encoding="utf-8", newline="") as source:
        return list(csv.DictReader(source))


def load_genome_assemblies(data_dir, taxa):
    rows = rows_by_taxon(data_dir / "ntd_genome_assemblies.csv")
    by_taxon = {row["taxon"]: row for row in rows}
    expected = {row["taxon"] for row in taxa if "reference" not in row["disease"].lower()}
    if len(by_taxon) != len(rows) or by_taxon.keys() != expected:
        raise ValueError("Genome evidence must contain one record per heatmap organism.")
    for row in rows:
        if row["status"] not in GENOME_STATUS or any(not row[key] for key in ("record", "evidence", "opportunity")):
            raise ValueError(f"Invalid genome assembly evidence for {row['taxon']}")
    return by_taxon


def genome_source_link(record):
    if re.fullmatch(r"GC[AF]_\d+\.\d+", record):
        url = f"https://www.ncbi.nlm.nih.gov/datasets/genome/{record}/"
    elif re.fullmatch(r"(?:NC_\d+|[A-Z]{2}\d+)\.\d+", record):
        url = f"https://www.ncbi.nlm.nih.gov/nuccore/{record}"
    elif record.startswith("https://"):
        url, record = record, "Source record"
    else:
        raise ValueError(f"Invalid genome evidence source: {record}")
    return f'<a href="{escape_text(url)}">{escape_text(record)}</a>'


def render_genome_audit(assemblies):
    legend = "".join(
        f"<li><strong>{label} ({rank})</strong> {definition}</li>"
        for rank, label, definition in GENOME_STATUS.values()
    )
    rows = []
    for taxon, row in sorted(assemblies.items()):
        label = GENOME_STATUS[row["status"]][1]
        source = genome_source_link(row["record"])
        if row["supporting_url"]:
            source += f' · <a href="{escape_text(row["supporting_url"])}">Supporting evidence</a>'
        rows.append(
            f'<tr><th scope="row"><i>{escape_text(taxon)}</i></th><td>{label}</td>'
            f'<td>{escape_text(row["evidence"])} {source}</td><td>{escape_text(row["opportunity"])}</td></tr>'
        )
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<title>Genome assembly evidence | NTD Research Atlas</title>'
        '<style>body{margin:0;background:#f6f7f8;color:#30343a;font:1rem/1.55 system-ui,sans-serif}'
        'main{max-width:73rem;margin:auto;padding:1.5rem}a{color:#41474f}'
        '.table-wrap{overflow:auto}table{width:100%;border-collapse:collapse;background:white}'
        'th,td{padding:.65rem;border-bottom:1px solid #dfe1e5;text-align:left;vertical-align:top}'
        'thead{background:#eef0f2}tbody th{min-width:10rem}</style></head><body>'
        '<main><nav><a href="index.html#capabilities">Return to the NTD Review Heatmap</a></nav>'
        '<h1>Genome assembly evidence</h1><p>Reviewed December 9, 2026. The audit covers the 45 heatmap organisms. '
        'We checked current NCBI Datasets GenBank and RefSeq assembly metadata for cellular organisms, '
        'RefSeq nucleotide records for viruses, and primary reports or specialist repositories when '
        'the archive label alone could misstate chromosome coverage. '
        '<a href="https://www.ncbi.nlm.nih.gov/datasets/docs/v2/glossary/#assembly-level">NCBI assembly-level definitions</a></p>'
        f'<h2>Status and heatmap filters</h2><ul>{legend}</ul>'
        '<p>The numbers are ordinal filter codes. Complete refers to evidence for at least one strain or isolate. '
        'An archive label of Complete Genome does not necessarily establish telomere-to-telomere resolution or '
        'include every organelle, plasmid, haplotype, or lineage. A high gene-completeness score or a zero gap count '
        'in unplaced contigs does not demonstrate a finished assembly. The opportunity column identifies remaining '
        'reference-assembly work. Genome status does not enter the neglect index.</p>'
        '<div class="table-wrap"><table><thead><tr><th scope="col">Organism</th><th scope="col">Status</th>'
        '<th scope="col">Reviewed evidence</th><th scope="col">Assembly opportunity</th></tr></thead><tbody>'
        + "".join(rows) + '</tbody></table></div></main></body></html>'
    )


def render_matrix(matrix, taxa, data_dir, active, assay_counts, screen_counts, assemblies):
    """Keep the existing capability markup and rebuild the other cells by heading."""
    sources = {row["taxon"]: row for row in rows_by_taxon(data_dir / "ntd_heatmap_burden_funding.csv")}
    publications = json.loads((data_dir / "ntd_heatmap_publications.json").read_text(encoding="utf-8"))
    intensity = intensity_rows(sources, publications)
    pipeline = defaultdict(lambda: defaultdict(set))
    for row in rows_by_taxon(data_dir / "ntd_pipeline_enrichment.csv"):
        stage = row["stage_detail"]
        pipeline[row["taxon"]]["Phase II (unspecified)" if stage == "Phase II" else stage].add(row["molecule"])
    reviewed_assays = {r["taxon"] for r in rows_by_taxon(data_dir / "ntd_assay_coverage.csv")
                      if r["assessment"] in {"Reviewed without confirmed examples", "Both assay categories reviewed"}}
    assays = defaultdict(lambda: defaultdict(set))
    for row in rows_by_taxon(data_dir / "ntd_assays.csv"):
        assays[row["taxon"]][row["assay_type"]].add(row["assay_name"])

    header = re.search(r"(<thead><tr>)(.*?)(</tr></thead>)", matrix, re.S)
    original_columns = [re.sub(r"<[^>]+>", "", x) for x in re.findall(r"<th\b[^>]*>(.*?)</th>", header[2], re.S)]
    if not set(original_columns) <= set(COLUMNS):
        raise ValueError("The new heatmap must retain all existing columns.")
    headings = []
    for label in COLUMNS:
        scale = "log" if label in LOG_SCALES else "linear"
        attributes = ""
        if label in LOG_SCALES or label in REVERSED or label == "Methods":
            direction = "lower" if label in REVERSED else "higher"
            attributes = f' data-scale="{scale}" data-green="{direction}"'
        heading = escape_text(label)
        if label not in ("Organism", "Group"):
            heading = f'<span class="angled-heading">{heading}</span>'
        headings.append(f'<th scope="col"{attributes}>{heading}</th>')
    column_groups = '<colgroup span="2"></colgroup>' + "".join(
        f'<colgroup span="{len(columns)}"></colgroup>' for _, columns in COLUMN_GROUPS
    )
    group_headings = '<td colspan="2"></td>' + "".join(
        f'<th scope="colgroup" colspan="{len(columns)}">{escape_text(label)}</th>'
        for label, columns in COLUMN_GROUPS
    )
    matrix = (
        matrix[:header.start()] + column_groups
        + f'<thead><tr class="heatmap-groups">{group_headings}</tr>'
        + '<tr class="heatmap-columns">' + "".join(headings) + header[3] + matrix[header.end():]
    )
    taxa_by_slug = {re.sub(r"[^a-z0-9]+", "-", row["taxon"].lower()).strip("-"): row for row in taxa}
    method_scores = {}

    def render(match):
        attributes, content = match.groups()
        href = re.search(r'href="(organisms/([^"]+?)\.html)"', content)
        if not href:
            return match[0]
        item = taxa_by_slug[href[2]]
        name, disease = item["taxon"], item["disease"]
        method_scores[name] = int(re.search(r'data-score="(\d+)"', attributes)[1])
        if "reference" in disease.lower():
            return ""
        row = sources[name]
        cells = re.findall(r"<t[hd]\b[^>]*>.*?</t[hd]>", content, re.S)
        values = dict(zip(original_columns, cells, strict=True))
        genome = assemblies[name]
        rank, label, _ = GENOME_STATUS[genome["status"]]
        note = f'{genome["evidence"]} {genome["opportunity"]}'
        values[GENOME_COLUMN] = (
            f'<td class="genome-assembly" data-value="{rank}" title="{escape_text(note)}">{label}</td>'
        )
        if item["status"] == "WHO NTD":
            values["Organism"] = re.sub(r'(<a\b[^>]*>)(.*?)(</a>)', r'\1<strong class="who-ntd">\2</strong>\3',
                                        values["Organism"], count=1, flags=re.S)
        for label in METHODS:
            if label in values:
                values[label] = values[label].replace('class="method yes"', 'class="method yes evidence-level high"')
                values[label] = values[label].replace('class="method unknown"', 'class="method unknown evidence-missing"')
        for label, key in (("Biochemical assays", "Biochemical"), ("Phenotypic screening", "Phenotypic")):
            number_of_studies = len(assays[name][key])
            if not number_of_studies and name in reviewed_assays:
                values[label] = '<td class="method reviewed" title="Direct assay evidence unconfirmed in the reviewed sources">Reviewed</td>'
                continue
            values[label] = numeric_cell(number_of_studies or None, "Source-linked Atlas examples; unassessed if blank.")
        stages = pipeline[name]
        for label in MILESTONES:
            count = len(stages[label])
            values[label] = numeric_cell(count if any(stages.values()) else None,
                                         "Recorded Atlas programs at this reported milestone. Zero means none in the curated records.")
        observed = publications["organisms"].get(name)
        pending = "Organism-level bibliography counts are pending for this profile."
        papers = observed["papers"] if observed else None
        authors = observed["authors"] if observed else None
        values["Research publications*"] = numeric_cell(
            papers, "Distinct organism-matched original research DOIs in PLOS NTD since 2007." if observed else pending)
        authorship = (f'{observed["first"]} first or co-first authors and {observed["corresponding"]} '
                      'corresponding authors. Individuals in both roles count once.') if observed else pending
        values["Unique first or corresponding authors"] = numeric_cell(authors, authorship)
        burden, funding = number(row["burden_dalys"]), number(row["funding_usd"])
        values["Burden DALYs"] = numeric_cell(
            burden, f'WHO GHE 2023, global all ages, both sexes · {row["burden_cause"] or "No separately matched WHO estimate"}',
            scope="disease")
        values["R&D funding USD"] = numeric_cell(
            funding, f'G-FINDER reported R&D in 2023 US dollars · {row["funding_scope"] or "No separately mapped figure"}',
            f'${funding:,}' if funding is not None else None, scope="disease")
        values["Research funding coverage"] = (
            f'<td class="funding-coverage{" evidence-missing" if funding is None else ""}" '
            f'title="{escape_text(row["funding_scope"] or "No separately mapped 2023 funding figure")}">'
            f'{escape_text(row["funding_coverage"])}</td>')
        result = intensity.get(row["comparison_key"])
        score, pub, usd = result if result else (None, None, None)
        note = (f'2023 · {pub:.3g} PLOS NTD papers per 100,000 DALYs · ${usd:.3g} reported R&D per DALY · '
                f'{row["comparison_key"]}' if result else "Comparable 2023 disease scope and inputs unavailable")
        values["Neglect index"] = numeric_cell(score, note)
        for field, value in (("publications", papers), ("authors", authors),
                             ("burden", burden), ("funding", funding), ("neglect", score)):
            attributes = re.sub(fr'\bdata-{field}="[^"]*"', f'data-{field}="{value if value is not None else ""}"', attributes)
            if field == "authors":
                attributes += f' data-authors="{value if value is not None else ""}"'
        profile = href[1]
        # Older Cryptosporidium profiles redirected to the JavaScript genus view.
        if href[2].startswith("cryptosporidium-"):
            profile += "?view=static-v2"
            values["Organism"] = values["Organism"].replace(
                f'href="{href[1]}"', f'href="{profile}"', 1)
        prefix = (f'<tr tabindex="0" role="link" aria-label="Open {escape_text(name)} research profile" '
                  f'data-href="{profile}" data-has-assay="{int(assay_counts[name]>0)}" '
                  f'data-has-screen="{int(screen_counts[name]>0)}" data-has-active="{int(active[name]>0)}" ')
        return prefix + attributes + ">" + "".join(values[label] for label in COLUMNS) + "</tr>"

    matrix = re.sub(r"<tr ([^>]+)>(.*?)</tr>", render, matrix, flags=re.S)
    return matrix, method_scores, len(intensity)
