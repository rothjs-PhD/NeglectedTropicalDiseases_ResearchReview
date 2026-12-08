"""Render static researcher pages from the journal and career snapshots."""

from collections import Counter, defaultdict
import gzip
from html import escape
import json
from pathlib import Path
import re
import subprocess


ROOT = Path(__file__).resolve().parents[1]
PUBLICATIONS = ROOT / "docs/publications"
DOI_PREFIX = "10.1371/journal.pntd."
PLOS_STYLE = """
.profile-stats{display:flex;flex-wrap:wrap;gap:1.4rem;padding:0;list-style:none}
.profile-stats strong{display:block;font-size:1.45rem}
.career-lane{border-left:4px solid #287c69;padding:.2rem 0 .4rem .9rem;margin:1.2rem 0}
.career-lane h3{margin:0}
.career-lane ol{display:grid;grid-template-columns:repeat(auto-fit,minmax(165px,1fr));gap:9px;padding:0;list-style:none}
.career-lane li{background:#f1f7f4;border-radius:6px;padding:.65rem;overflow-wrap:anywhere}
.career-lane small{display:block;font-weight:650;margin-bottom:.35rem}
.activity{display:flex;gap:4px;overflow:auto;align-items:flex-end;padding:.75rem 0;list-style:none}
.activity li{flex:1;min-width:42px;text-align:center;font-size:.74rem}
.activity span{display:block;background:#287c69;border-radius:3px 3px 0 0;margin:2px 3px}
"""


def read_snapshot(path):
    if not path.exists():
        return {}
    with gzip.open(path, "rt", encoding="utf-8") as source:
        return json.load(source)


def e(value):
    return escape(str(value), quote=True)


def paper(title, url):
    return f'<a href="{e(url)}">{e(title)}</a>'


def career_link(work):
    return paper(work["title"], work["doi"] or work["id"])


def year(date):
    return date[:4]


def activities(works):
    counts = Counter(year(work["date"]) for work in works)
    peak = max(counts.values())
    bars = "".join(
        f'<li>{count:,}<span aria-hidden="true" style="height:{round(70 * count / peak, 1)}px"></span>{e(y)}</li>'
        for y, count in sorted(counts.items()) if int(y) >= int(max(counts)) - 19
    )
    return f'<ul class="activity" aria-label="Indexed works per observed year over the last 20 years">{bars}</ul>'


def research_map(works):
    topics = defaultdict(list)
    for work in works:
        if work.get("topic_id"):
            topics[(work["topic"], work["topic_id"])].append(work)
        for topic in work.get("topics", []):
            topics[(topic, None)].append(work)
    ordered = sorted(topics.items(), key=lambda item: (-len(item[1]), item[0][0]))
    lanes = []
    for (topic, topic_id), works_in_topic in ordered[:8]:
        first, last = works_in_topic[0], works_in_topic[-1]
        candidate = max(works_in_topic, key=lambda work: work["citations"])
        landmarks = [(first, "First observed publication")]
        if candidate["citations"] and candidate not in (first, last):
            landmarks.append((candidate, "Most cited indexed publication"))
        if last != first:
            landmarks.append((last, "Latest observed publication"))
        topic_link = paper(topic, topic_id) if topic_id else e(topic)
        events = "".join(
            f'<li><small>{e(label)} · {e(year(work["date"]))}</small>{career_link(work)}</li>'
            for work, label in landmarks
        )
        lanes.append(f'<div class="career-lane"><h3>{topic_link}</h3>'
                     f'<p class="note">{len(works_in_topic):,} indexed works · '
                     f'{e(year(first["date"]))}–{e(year(last["date"]))}</p><ol>{events}</ol></div>')
    return ("".join(lanes) or "<p>The publication index supplied no topic labels for these works.</p>")


def render_journal_map(journal, labels):
    branches = defaultdict(list)
    for record in sorted(journal, key=lambda record: (record["y"], record["d"])):
        if not record["y"]:
            continue
        for organism in labels[record["d"]]["organisms"]:
            branches[organism].append(record)
    groups = sorted(branches.items(), key=lambda item: (-len(item[1]), item[0]))
    lanes = []
    for organism, records in groups[:6]:
        first, last = records[0], records[-1]
        papers = [(first, "Earliest observed year")]
        if last != first:
            papers.append((last, "Latest observed year"))
        events = "".join(
            f'<li><small>{label} · {record["y"]}</small>'
            f'{paper(record["t"], "https://doi.org/" + record["d"])}</li>'
            for record, label in papers
        )
        lanes.append(f'<div class="career-lane"><h3>{e(organism)}</h3>'
                     f'<p class="note">{len(records):,} matching journal DOIs</p><ol>{events}</ol></div>')
    return "".join(lanes) or "<p>The available journal text yielded no organism labels.</p>"


def journal_labels(records):
    script = """
import {readFileSync} from 'node:fs';
import {createClassifier} from './docs/publications/landscape-model.mjs';
const taxa = JSON.parse(readFileSync('./docs/publications/landscape-taxa.json', 'utf8'));
const classify = createClassifier(Object.keys(taxa));
const rows = JSON.parse(readFileSync(0, 'utf8'));
process.stdout.write(JSON.stringify(Object.fromEntries(rows.map(row => [row.d, classify(row)]))));
"""
    result = subprocess.run(["node", "--input-type=module", "-e", script], cwd=ROOT,
                            input=json.dumps(records), capture_output=True, text=True,
                            encoding="utf-8", check=True)
    return json.loads(result.stdout)


def render_profile(author, rank, journal, labels, career, as_of):
    author_id = author["id"]
    name = author["name"]
    orcids = [value for value in author["orcids"]
              if re.fullmatch(r"\d{4}-\d{4}-\d{4}-\d{3}[\dX]", value)]
    links = [paper("OpenAlex author record", f"https://openalex.org/{author_id}")]
    links.extend(paper(f"ORCID {value}", f"https://orcid.org/{value}") for value in orcids)
    works = (career or {}).get("works", [])
    source = (career or {}).get("source", "OpenAlex")
    identity = (career or {}).get("identity", {})
    institutions = [
        paper(item["display_name"], item["id"]) for item in identity.get("last_known_institutions", [])
        if item.get("display_name") and item.get("id")
    ]
    body = f'<h1>{e(name)}</h1><p>{" · ".join(links)}</p>'
    if institutions:
        body += f'<p>Last known affiliations in OpenAlex · {" · ".join(institutions)}</p>'
    body += ('<ul class="profile-stats">'
             f'<li><strong>{rank}</strong>PLOS NTD publication rank</li>'
             f'<li><strong>{len(journal):,}</strong>Distinct PLOS NTD DOIs</li>')
    if works:
        body += (f'<li><strong>{len(works):,}</strong>Cross-journal records</li>'
                 f'<li><strong>{e(year(works[0]["date"]))}–{e(year(works[-1]["date"]))}</strong>'
                 f'Publication years in {e(source)}</li>')
    body += (
        '</ul><section class="card"><h2>PLOS NTD research map</h2>'
        '<p>Branches show commonly mentioned organisms in this author’s journal papers. '
        'Links show a paper from the earliest and latest matching years. '
        'A title or abstract can mention an organism in background or as a comparator.</p>'
        + render_journal_map(journal, labels) + '</section>'
    )
    if works:
        orcid = (identity.get("orcid") or "").rsplit("/", 1)[-1]
        identity_note = ("This bibliography uses records linked to the ORCID above. Coverage depends on which works carry that identifier in the source."
                         if source in {"ORCID", "Europe PMC"} else
                         "The journal authorship snapshot and OpenAlex author record report the same ORCID."
                         if orcid in orcids else
                         "The OpenAlex author record does not corroborate an ORCID from the journal snapshot.")
        latest = "".join(
            f'<li><time>{e(work["date"])}</time> · {career_link(work)}'
            f'{(" · " + e(work["venue"])) if work["venue"] else ""}</li>'
            for work in reversed(works[-8:])
        )
        topic_source = ("Organism and research labels inferred from titles define the branches and may overlap."
                        if source in {"ORCID", "Europe PMC"} else "OpenAlex primary topics define the branches.")
        body += (
            '<section class="card"><h2>Cross-journal research map</h2>'
            f'<p>{topic_source} Each branch marks the '
            'first and latest observed publications, with the most cited paper shown separately when it falls '
            'between those endpoints. Project continuity and each author’s contribution still require paper-level review.</p>'
            + research_map(works) + '</section>'
            '<section class="card"><h2>Recent publication activity</h2>'
            '<p class="note">Indexed works per observed year over the last 20 years.</p>'
            + activities(works) + '<h3>Latest indexed publications</h3><ul>' + latest + '</ul></section>'
            f'<p class="note">{e(source)} snapshot {e(as_of[:10])}. {identity_note} '
            'Individual works and institutional histories remain to be independently verified.</p>'
        )
    else:
        body += '<p>Cross-journal publication history has yet to be collected for this record.</p>'
    bibliography = "".join(
        f'<li>{e(record["y"])} · {paper(record["t"], "https://doi.org/" + record["d"])}</li>'
        for record in sorted(journal, key=lambda record: (-(record["y"] or 0), record["t"]))
    )
    return (body + '<section class="card" id="journal-bibliography"><h2>PLOS NTD bibliography</h2>'
            '<p>Publisher DOI census joined to OpenAlex authorships.</p><ol>' + bibliography + '</ol></section>')


def build_ranked_profiles(out, document):
    ranking = read_snapshot(PUBLICATIONS / "landscape-openalex.json.gz")
    if not ranking.get("top"):
        return ""
    openalex = read_snapshot(PUBLICATIONS / "career-works.json.gz")
    orcid = read_snapshot(PUBLICATIONS / "career-orcid.json.gz")
    epmc = read_snapshot(PUBLICATIONS / "career-epmc.json.gz")
    corpus = json.loads((PUBLICATIONS / "corpus-index.json").read_text(encoding="utf-8"))
    articles = {record["d"]: record for record in corpus["records"]}
    ranked_dois = {DOI_PREFIX + suffix for author in ranking["top"] for suffix in author["dois"]}
    labels = journal_labels([articles[doi] for doi in sorted(ranked_dois)])
    title_works = [work for snapshot in (orcid, epmc)
                   for author_id, profile in snapshot.get("authors", {}).items()
                   if author_id not in openalex.get("authors", {}) for work in profile["works"]]
    title_labels = journal_labels([{"d": str(index), "t": work["title"]}
                                   for index, work in enumerate(title_works)]) if title_works else {}
    for index, work in enumerate(title_works):
        work_labels = title_labels[str(index)]
        work["topics"] = work_labels["organisms"] or work_labels["objectives"]

    rows = []
    previous_count = None
    for position, author in enumerate(ranking["top"], start=1):
        count = len(author["dois"])
        if count != previous_count:
            rank = position
        previous_count = count
        journal = [articles[DOI_PREFIX + suffix] for suffix in author["dois"]]
        author_id = author["id"]
        if not re.fullmatch(r"A[1-9]\d*", author_id):
            raise ValueError(f"Unexpected OpenAlex ID {author_id!r}")
        filename = f"oa-{author_id.lower()}.html"
        profile = None
        as_of = ""
        for snapshot in (openalex, orcid, epmc):
            candidate = snapshot.get("authors", {}).get(author_id)
            if candidate and candidate["works"]:
                profile = candidate
                as_of = snapshot["as_of"]
                break
        body = render_profile(author, rank, journal, labels, profile, as_of)
        (out / filename).write_text(document(f'{author["name"]} | PLOS NTD', body), encoding="utf-8")
        rows.append(f'<a href="{filename}">{e(author["name"])}'
                    f'<div class="note">Rank {rank} · {count:,} journal DOIs</div></a>')
    return (
        '<section class="card" id="plos-ranked"><h2>Leading PLOS NTD authors</h2>'
        f'<p>{len(rows)} researchers qualify for the top 25 positions when all cutoff ties are included. '
        f'The provisional ranking uses distinct publisher DOIs per OpenAlex author ID. '
        'Each profile lists its journal bibliography and available cross-journal research history. '
        '<a href="../publications/landscape.html#resolved">Explore the journal analysis</a>.</p>'
        '<div class="directory">' + "".join(rows) + '</div></section>'
    )
