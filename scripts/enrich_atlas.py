#!/usr/bin/env python3
"""Enhance the generated NTD atlas with linked SVG tips and DOI-backed capability evidence.

Run AFTER build_site.py (and, if available, build_opentree.R). All links are
generated from versioned source data, never guessed from unnamed tree nodes.
"""
from pathlib import Path
import csv
import re
import xml.etree.ElementTree as ET
from html import escape

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
FIGURES = DOCS / "figures"
SITE = DOCS / "index.html"
SVG = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG)

def read_csv(filename):
    with (ROOT / "data" / filename).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))

def slug(name):
    return "".join(c.lower() if c.isalnum() else "-" for c in name).strip("-")

taxa = read_csv("ntd_taxa.csv")
references = read_csv("ntd_references.csv")
capabilities = read_csv("ntd_capability_evidence.csv")
coverage = read_csv("ntd_evidence_coverage.csv")
names = {r["taxon"] for r in taxa}
by_slug = {slug(n): n for n in names}
assert len(names) == len(by_slug) == len(taxa), "Taxon keys must be unique"
assert set(r["taxon"] for r in coverage) == names, "Coverage must include all organisms"
assert all(r["taxon"] in names for r in capabilities + references)
doi_by_taxon = {(r["taxon"], r["doi"]) for r in references}
assert all((r["taxon"], r["doi"]) in doi_by_taxon for r in capabilities), \
    "Every supported capability must reference a catalogued primary study"
assert {r["assessment"] for r in capabilities} <= {
    "Demonstrated in cited study", "Reviewed; direct evidence unverified"
}, "Invalid capability assessment"

CAPABILITIES = (
    "Targeted editing",
    "Stable transgenesis / transformation",
    "RNAi or CRISPRi",
    "Pooled screening",
    "Genome-scale screening",
    "Host infection model",
)
assert all(r["capability"] in CAPABILITIES for r in capabilities)
cap_lookup = {}
for r in capabilities:
    cap_lookup.setdefault((r["taxon"], r["capability"]), []).append(r)

def link_svg(filename):
    source = FIGURES / filename
    tree = ET.parse(source)
    root = tree.getroot()
    matched = set()

    def walk(parent):
        for node in list(parent):
            if node.tag == f"{{{SVG}}}text":
                label = "".join(node.itertext()).strip()
                if label in names:
                    idx = list(parent).index(node)
                    wrapper = ET.Element(f"{{{SVG}}}a", {
                        "href": f"../index.html#profile-{slug(label)}",
                        "aria-label": f"Open {label} research profile",
                        "class": "tip-profile-link",
                    })
                    title = ET.SubElement(wrapper, f"{{{SVG}}}title")
                    title.text = f"Open research profile: {label}"
                    parent.remove(node)
                    wrapper.append(node)
                    parent.insert(idx, wrapper)
                    matched.add(label)
                    continue
            walk(node)
    walk(root)
    if not matched:
        raise RuntimeError(f"No scientific-name tip labels found in {filename}")
    # Preserve links to actual organism profiles in the generated page.
    assert matched <= names
    tree.write(source, encoding="utf-8", xml_declaration=True)
    return matched

html = SITE.read_text(encoding="utf-8")
image_pattern = re.compile(r'<img src="figures/([^"]+\.svg)" alt="[^"]*">')
link_counts = {}
def embed(match):
    filename = match.group(1)
    labels = link_svg(filename)
    link_counts[filename] = len(labels)
    svg = (FIGURES / filename).read_text(encoding="utf-8")
    svg = re.sub(r'^<\?xml[^>]*\?>\s*', "", svg)
    # This SVG is now part of index.html, so use same-page profile anchors.
    svg = svg.replace('../index.html#profile-', '#profile-')
    return svg
html, replacements = image_pattern.subn(embed, html)
if replacements != 3:
    raise RuntimeError(f"Expected three atlas panels, observed {replacements}")

# Embed a six-method evidence matrix. "Not assessed" is not equivalent to "Not possible".
h = ['<section id="capability-matrix"><h2>Evidence-linked research capabilities</h2>',
     '<p>Each demonstrated capability links to a primary experimental report. '
     'Unassessed does not mean unavailable. Ratings in the original taxonomy '
     'dataset remain separate provisional assessments.</p>',
     '<div class="table-container"><table class="matrix-table"><thead><tr><th>Organism</th>']
h.extend('<th>' + escape(c) + '</th>' for c in CAPABILITIES)
h.append('</tr></thead><tbody>')
for r in sorted(taxa, key=lambda a: a["taxon"].casefold()):
    name = r["taxon"]
    h.append(f'<tr><th><a href="#profile-{slug(name)}"><em>{escape(name)}</em></a></th>')
    for capability in CAPABILITIES:
        matches = cap_lookup.get((name, capability), [])
        if matches:
            links = ', '.join(
                f'<a href="https://doi.org/{escape(e["doi"], quote=True)}" '
                f'target="_blank" rel="noopener noreferrer" title="{escape(e["evidence_note"], quote=True)}">'
                f'{escape(e["doi"])}</a>' for e in matches
            )
            status = ("Demonstrated" if any(e["assessment"] == "Demonstrated in cited study" for e in matches)
                      else "Reviewed · direct evidence unverified")
            h.append(f'<td><strong>{status}</strong><div class="note">{links}</div></td>')
        else:
            h.append('<td class="not-assessed">Not assessed</td>')
    h.append('</tr>')
h.append('</tbody></table></div></section>')

# Supplement organism profiles with capability summaries and review coverage.
for name in names:
    sid = slug(name)
    method_rows = [r for r in capabilities if r["taxon"] == name]
    summary = ['<div class="method-summary"><h4>Evidence-backed methods</h4>']
    if method_rows:
        summary.append('<ul>')
        for row in method_rows:
            summary.append(
                f'<li><strong>{escape(row["capability"])}</strong>: '
                f'{escape(row["evidence_note"])} '
                f'(<a href="https://doi.org/{escape(row["doi"],quote=True)}">'
                f'{escape(row["doi"])}</a>)</li>'
            )
        summary.append('</ul>')
        summary.append('<p class="note">Partial evidence coverage; this is not an exhaustive methods audit.</p>')
    else:
        summary.append('<p class="note">Not yet assessed. No conclusion about genetic tractability.</p>')
    summary.append('</div>')
    pattern = re.compile(
        r'(<article\b[^>]*\bid="profile-' + re.escape(sid) + r'"[^>]*>.*?)(</article>)',
        flags=re.DOTALL
    )
    html, count = pattern.subn(lambda m: m.group(1) + "".join(summary) + m.group(2), html)
    if count != 1:
        raise RuntimeError(f"Expected one profile for {name}; got {count}")

html = html.replace('<h2 id="profiles">', "".join(h) + '<h2 id="profiles">', 1)
html = html.replace('<a href="#profiles">Evidence-linked profiles</a>',
                    '<a href="#capability-matrix">Capability matrix</a> · '
                    '<a href="#profiles">Evidence-linked profiles</a>')
html = html.replace('</style>', '''
.matrix-table td,.matrix-table th{min-width:135px;white-space:normal}
.matrix-table td{font-size:12px}
.matrix-table .note{font-size:10px;overflow-wrap:anywhere}
.matrix-table .not-assessed{color:#858585}
.method-summary{border-top:1px solid #ddd;margin-top:16px}
.figure svg{display:block;width:100%;min-width:900px;height:auto}
.figure svg a text{cursor:pointer;text-decoration:underline}
</style>''', 1)
SITE.write_text(html, encoding="utf-8")
print("Linked SVG tips:", link_counts)
print("Capability matrix:", len(names), "organisms x", len(CAPABILITIES),
      "capabilities;", len(capabilities), "source-backed observations.")
