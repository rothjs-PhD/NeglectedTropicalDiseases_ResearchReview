#!/usr/bin/env python3
"""Add research resources, author rankings, and section navigation to organism pages."""

import csv
from html import escape
import json

from rank_organism_researchers import RANKINGS, ROOT


PROFILE_HEADINGS = {
    "organism-overview": "Organism overview",
    "experimental-capabilities": "Experimental capabilities",
    "primary-literature": "Primary literature and experimental systems",
    "related-organisms": "Related organisms in this atlas",
}
PROFILE_LINKS = (
    ("phylogeny-context", "Phylogeny"),
    ("organism-overview", "Overview"),
    ("experimental-capabilities", "Capabilities"),
    ("organism-assays", "Assays"),
    ("screening-datasets", "Screening datasets"),
    ("plos-ntd-authors", "PLOS NTD authors"),
    ("public-research-resources", "Research resources"),
    ("therapy", "Treatment"),
    ("development-pipeline", "Drug pipeline"),
    ("primary-literature", "Primary literature"),
    ("related-organisms", "Related organisms"),
)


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
    heading = ('<section class="card organism-research" id="plos-ntd-authors">'
               '<h2>Co-first and corresponding PLOS NTD authors</h2>')
    objectives = ", ".join(snapshot["research_objectives"][:-1]) + ", or " + snapshot["research_objectives"][-1]
    scope = (f'<p>Rankings use papers matched to <i>{escape(taxon)}</i> classified as '
             f'<strong>{escape(objectives)}</strong> under Research Objective.</p>')
    methods = '<p><a href="../publications/organism-research-methods.html">Ranking and identity methods</a></p>'
    if record is None:
        return heading + scope + '<p>Rankings are pending for this profile.</p>' + methods + '</section>'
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


def add_profile_navigation(html):
    for target, heading in PROFILE_HEADINGS.items():
        html = html.replace(f'<h2>{heading}</h2>', f'<h2 id="{target}">{heading}</h2>', 1)
    links = "".join(
        f'<a href="#{target}">{label}</a>'
        for target, label in PROFILE_LINKS if f'id="{target}"' in html
    )
    main = '<main class="shell">'
    nav = f'<nav class="organism-nav" aria-label="On this page">{links}</nav>'
    # Keep both rows in one sticky container even when the site links wrap.
    measure = """<script>
(() => {
 const bar = document.querySelector('.profile-navigation');
 const measure = () => document.documentElement.style.setProperty(
   '--profile-height', Math.ceil(bar.getBoundingClientRect().height) + 'px');
 measure();
 new ResizeObserver(measure).observe(bar);
 document.addEventListener('DOMContentLoaded', () => {
   const title = document.querySelector('.profile-header h1');
   if (!title) return;
   const compact = document.createElement('div');
   compact.className = 'compact-name';
   compact.setAttribute('aria-hidden','true');
   const selected = document.querySelector('.filters a[aria-current="page"]');
   compact.textContent = title.textContent + (selected?.dataset.key ? ' ' + selected.dataset.key : '');
   bar.querySelector('.shell').prepend(compact);
   const updateName = () => {
     const edge = bar.getBoundingClientRect().bottom;
     const box = title.getBoundingClientRect();
     const progress = Math.max(0, Math.min(1, (edge + 80 - box.top) / 80));
     title.style.transform = 'scale(' + (1 - progress * (1 - 21 / parseFloat(getComputedStyle(title).fontSize))) + ')';
     bar.classList.toggle('pinned-name', box.top <= edge);
   };
   addEventListener('scroll', updateName, {passive:true});
   addEventListener('resize', updateName);
   updateName();
 });
})();
</script>"""
    return html.replace('<header class="topbar">', '<div class="profile-navigation"><header class="topbar">', 1).replace(
        main, '<div class="shell">' + nav + '</div></div>' + measure + main, 1)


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
.research-category{color:#4b515a;font-size:.86em}
.profile-navigation{position:sticky;top:0;z-index:20;background:var(--paper)}
.profile-navigation>.shell{padding-block:0}
.profile-header h1{transform-origin:top left}
.compact-name{display:none;font-weight:750;font-size:21px;font-style:italic;padding:5px 10px;line-height:1.25}
.pinned-name .compact-name{display:block}
.pinned-name~main .profile-header h1{visibility:hidden}
@media(min-width:850px){
 .profile-navigation.pinned-name>.shell{display:flex;align-items:center}
 .pinned-name .compact-name{flex:none;max-width:40%}
 .pinned-name .organism-nav{min-width:0}
}
html{scroll-padding-top:calc(var(--profile-height, 115px) + 10px)}
@media(max-width:760px){
 .profile-navigation .topbar-inner{padding-block:8px;gap:6px}
 .profile-navigation .topbar nav{flex-wrap:nowrap;white-space:nowrap;overflow-x:auto;max-width:100%;padding-block:4px}
}
.organism-nav{display:flex;flex-wrap:nowrap;gap:4px;
 overflow-x:auto;scrollbar-width:thin;padding:5px 8px;background:#fff;
 border:1px solid var(--edge);border-radius:0 0 10px 10px;box-shadow:0 3px 12px #363b4114}
.organism-nav a{flex:none;white-space:nowrap;padding:9px 8px;border-radius:6px;color:#41474f}
.organism-nav a:hover,.organism-nav a:focus-visible{background:var(--soft);color:var(--ink)}
.organism-nav a:focus-visible{outline:2px solid var(--accent);outline-offset:-2px}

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
        path.write_text(add_profile_navigation(html), encoding="utf-8")
    from build_leishmania import build
    build(ROOT)
    print(f"Added organism researcher and resource sections from {len(entries)} resource associations.")


if __name__ == "__main__":
    main()
