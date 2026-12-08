#!/usr/bin/env python3
"""Add public resource listings and PLOS NTD author rankings to organism pages."""

import csv
from html import escape
import json

from rank_organism_researchers import RANKINGS, ROOT


def read(name):
    with (ROOT / "data" / name).open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def author_table(authors, title):
    if not authors:
        return f"<h3>{escape(title)}</h3><p>No matching authors in this period.</p>"
    rows = []
    for author in authors:
        article = author["latest"]
        year = article["year"]
        link = "https://doi.org/" + article["doi"]
        roles = " · ".join(article["roles"])
        rows.append(
            f'<tr><th scope="row">{escape(author["name"])}</th><td>{author["count"]:,}</td>'
            f'<td><a href="{escape(link)}">{escape(article["title"])}</a> ({year})'
            f'<br><small class="research-category">{escape(roles)}</small></td></tr>'
        )
    return (f'<h3>{escape(title)}</h3><div class="organism-ranking-scroll"><table>'
            '<thead><tr><th scope="col">Researcher</th><th scope="col">Qualifying papers</th>'
            '<th scope="col">Latest qualifying paper</th></tr></thead><tbody>'
            + "".join(rows) + '</tbody></table></div>')


def author_panel(taxon, snapshot):
    record = snapshot["organisms"].get(taxon)
    if record is None:
        return ""
    heading = ('<section class="card organism-research" id="plos-ntd-authors">'
               '<h2>Co-first and corresponding PLOS NTD authors</h2>')
    objectives = ", ".join(snapshot["research_objectives"][:-1]) + ", or " + snapshot["research_objectives"][-1]
    scope = (f'<p>Rankings use papers matched to <i>{escape(taxon)}</i> classified as '
             f'<strong>{escape(objectives)}</strong> under Research Objective.</p>')
    methods = '<p><a href="../publications/organism-research-methods.html">Ranking and identity methods</a></p>'
    if not record["count"]:
        return heading + scope + '<p>No papers in the journal census met these criteria.</p>' + methods + '</section>'
    return (
        heading + scope
        + f'<p>Article XML checked for {record["role_coverage"]:,} of {record["count"]:,} qualifying papers. '
          'Each paper counts once per qualifying author.</p>'
        + author_table(record["all_time"], f'Top 5 all time ({snapshot["first_year"]}–{snapshot["latest_year"]})')
        + author_table(record["recent"], f'Top 5 in the last five years ({snapshot["recent_start"]}–{snapshot["snapshot_date"]})')
        + methods + '</section>'
    )


def resource_panel(resources):
    if not resources:
        return ""
    rows = []
    for item in resources:
        if not item["url"].startswith("https://"):
            raise ValueError(f'Invalid source link for {item["name"]}')
        rows.append(f'<li><a href="{escape(item["url"])}">{escape(item["name"])}</a>'
                    f' <span class="research-category">{escape(item["category"])}</span>'
                    f'<p>{escape(item["description"])}</p></li>')
    return ('<section class="card organism-research" id="public-research-resources">'
            '<h2>Public research initiatives and resources</h2><ul>' + "".join(rows) + '</ul></section>')


def main():
    snapshot = json.loads(RANKINGS.read_text(encoding="utf-8"))
    entries = read("ntd_public_research_resources.csv")
    anchor = '<section class="clinical-panel" id="therapy">'
    styles = """
.organism-research .organism-ranking-scroll{overflow-x:auto}
.organism-research table th,.organism-research table td{padding:.55rem}
.organism-research table td:nth-child(2){text-align:right;font-variant-numeric:tabular-nums}
.organism-research table th:first-child{min-width:8rem}
.organism-research li{margin:.55rem 0}
.organism-research li p{margin:.15rem 0}
.research-category{color:#52665f;font-size:.86em}
"""
    for row in read("ntd_taxa.csv"):
        taxon = row["taxon"]
        slug = taxon.lower().replace(" ", "-")
        path = ROOT / "docs/organisms" / f"{slug}.html"
        html = path.read_text(encoding="utf-8")
        if anchor not in html:
            raise ValueError(f"Therapy section missing for {taxon}")
        resources = [entry for entry in entries if row[entry["scope"]] == entry["key"]]
        sections = author_panel(taxon, snapshot) + resource_panel(resources)
        html = html.replace(anchor, sections + anchor, 1).replace("</style>", styles + "</style>", 1)
        path.write_text(html, encoding="utf-8")
    print(f"Added organism researcher and resource sections from {len(entries)} resource associations.")


if __name__ == "__main__":
    main()
