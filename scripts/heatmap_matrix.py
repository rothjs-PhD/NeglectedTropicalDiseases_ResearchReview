"""Populate and arrange the homepage NTD evidence matrix."""

from collections import defaultdict
import csv
from html import escape
import json
import re
from statistics import mean

from atlas_pipeline_stages import STAGES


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
    ("Tools and models", METHODS),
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


def render_matrix(matrix, taxa, data_dir, active, assay_counts, screen_counts):
    """Keep the existing capability markup and rebuild the other cells by heading."""
    sources = {row["taxon"]: row for row in rows_by_taxon(data_dir / "ntd_heatmap_burden_funding.csv")}
    publications = json.loads((data_dir / "ntd_heatmap_publications.json").read_text(encoding="utf-8"))
    intensity = intensity_rows(sources, publications)
    pipeline = defaultdict(lambda: defaultdict(set))
    for row in rows_by_taxon(data_dir / "ntd_pipeline_enrichment.csv"):
        stage = row["stage_detail"]
        pipeline[row["taxon"]]["Phase II (unspecified)" if stage == "Phase II" else stage].add(row["molecule"])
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
        if item["status"] == "WHO NTD":
            values["Organism"] = re.sub(r'(<a\b[^>]*>)(.*?)(</a>)', r'\1<strong class="who-ntd">\2</strong>\3',
                                        values["Organism"], count=1, flags=re.S)
        for label in METHODS:
            if label in values:
                values[label] = values[label].replace('class="method yes"', 'class="method yes evidence-level high"')
                values[label] = values[label].replace('class="method unknown"', 'class="method unknown evidence-missing"')
        for label, key in (("Biochemical assays", "Biochemical"), ("Phenotypic screening", "Phenotypic")):
            number_of_studies = len(assays[name][key])
            values[label] = numeric_cell(number_of_studies or None, "Source-linked Atlas examples; unassessed if blank.")
        stages = pipeline[name]
        for label in MILESTONES:
            count = len(stages[label])
            values[label] = numeric_cell(count if any(stages.values()) else None,
                                         "Recorded Atlas programs at this reported milestone. Zero means none in the curated records.")
        observed = publications["organisms"][name]
        values["Research publications*"] = numeric_cell(observed["papers"], "Distinct organism-matched original research DOIs in PLOS NTD since 2007.")
        values["Unique first or corresponding authors"] = numeric_cell(
            observed["authors"], f'{observed["first"]} first or co-first authors and {observed["corresponding"]} corresponding authors. Individuals in both roles count once.')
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
        for field, value in (("publications", observed["papers"]), ("authors", observed["authors"]),
                             ("burden", burden), ("funding", funding), ("neglect", score)):
            attributes = re.sub(fr'\bdata-{field}="[^"]*"', f'data-{field}="{value if value is not None else ""}"', attributes)
            if field == "authors":
                attributes += f' data-authors="{value}"'
        prefix = (f'<tr tabindex="0" role="link" aria-label="Open {escape_text(name)} research profile" '
                  f'data-href="{href[1]}" data-has-assay="{int(assay_counts[name]>0)}" '
                  f'data-has-screen="{int(screen_counts[name]>0)}" data-has-active="{int(active[name]>0)}" ')
        return prefix + attributes + ">" + "".join(values[label] for label in COLUMNS) + "</tr>"

    matrix = re.sub(r"<tr ([^>]+)>(.*?)</tr>", render, matrix, flags=re.S)
    return matrix, method_scores, len(intensity)
