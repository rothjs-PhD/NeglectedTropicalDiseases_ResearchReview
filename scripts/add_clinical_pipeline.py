#!/usr/bin/env python3
"""Enhance tree-first organism profiles with source-linked clinical and R&D panels.

Run after build_site.py, build_portal.py, and restructure_portal.py.
A missing record must render 'Not yet curated', never an inferred therapy or
a fictional pipeline candidate. All stages come from controlled vocabulary.
"""
from collections import Counter, defaultdict
from html import escape
from pathlib import Path
import csv
import json
import re
from urllib.parse import urlsplit

from atlas_pipeline_stages import STAGES, pipeline_key

ROOT=Path(__file__).resolve().parents[1]
DOCS=ROOT/"docs"
PAGES=DOCS/"organisms"

def readcsv(name):
    with (ROOT/"data"/name).open(encoding="utf-8",newline="") as handle:
        return list(csv.DictReader(handle))
def E(text):
    return escape(str(text or ""),quote=True)
def slug(text):
    return re.sub(r"[^a-z0-9]+","-",text.casefold()).strip("-")
taxa=[r for r in readcsv("ntd_taxa.csv") if r["include"].casefold()=="yes"]
clinical=readcsv("ntd_clinical_evidence.csv")
pipeline=readcsv("ntd_therapeutic_pipeline.csv")
enrichment=readcsv("ntd_pipeline_enrichment.csv")
molecular=readcsv("ntd_molecular_resistance.csv")
assays=readcsv("ntd_assays.csv")
coverage={row["taxon"]: row for row in readcsv("ntd_pipeline_coverage.csv")}
reviewed_assays = {r["taxon"] for r in readcsv("ntd_assay_coverage.csv")
                  if r["assessment"] in {"Reviewed without confirmed examples", "Both assay categories reviewed"}}
reports = readcsv("ntd_unphased_reports.csv")

def unphased_html(name):
    items = "".join(
        f'<li><a href="{E(r["url"])}">{E(r["agent"])} ({E(r["year"])})</a> — {E(r["summary"])}</li>'
        for r in reports if r["taxon"] == name
    )
    if not items:
        return ""
    return ('<h3>Additional human studies</h3><p>No numbered phase verified. '
            'These reports are excluded from the stage counts.</p><ul>' + items + '</ul>')

milestones=defaultdict(list)
for row in readcsv("ntd_therapeutic_milestones.csv"):
    assert row["source_url"].startswith("https://") and row["year"].isdigit()
    assert row.get("advancement_basis", "") in {"", "event", "report"}
    milestones[(row["taxon"],row["molecule"])].append(row)
molecular_by={(r["taxon"],r["molecule"]):r for r in molecular}
assert len(molecular_by)==len(molecular)==len(enrichment)
assert set(molecular_by)=={(r["taxon"],r["molecule"]) for r in enrichment}
assert all(r["assay_type"] in ("Biochemical","Phenotypic") for r in assays)
assert all(r["source_url"].startswith("https://") and r["taxon"] in {t["taxon"] for t in readcsv("ntd_taxa.csv")} for r in assays)
assays_by=defaultdict(list)
for record in assays:
    assays_by[record["taxon"]].append(record)
extra={(r["taxon"],r["molecule"]):r for r in enrichment}
assert len(extra)==len(enrichment),"Duplicate molecule/organism metadata rows"
assert set(extra)=={(r["taxon"],r["molecule"]) for r in pipeline},"Every curated pipeline program needs an enrichment record"
assert set(milestones) <= set(extra), "Milestone refers to an unknown program"
assert all(not r["pubchem_cid"] or r["pubchem_cid"].isdigit() for r in enrichment)
assert all(r["stage_detail"] in STAGES+["Phase II"] for r in enrichment)
names={r["taxon"] for r in taxa}
assert len(names)==len(taxa)
assert {r["taxon"] for r in clinical} == names == coverage.keys()
assert all(r["taxon"] in names for r in pipeline)
assert len({r["taxon"] for r in clinical})==len(clinical)
assert all(r["stage"] in STAGES+["Phase II"] for r in pipeline)
assert all(r["source_url"].startswith("https://") for r in pipeline)
assert all(r["review_status"] == "Reference" or r["therapeutic_source_url"] for r in clinical)
assert all(
    not url or url.startswith("https://")
    for r in clinical
    for url in (r["therapeutic_source_url"], r.get("additional_therapeutic_source_url"))
)
assert all(r["program_type"] in ("Investigational","Established treatment","Research lead","Historical trial") for r in pipeline)
clinical_by={r["taxon"]:r for r in clinical}
with (ROOT / "data" / "ntd_clinical_literature.json").open(encoding="utf-8") as handle:
    literature_by = json.load(handle)
literature_topics = {
    "efficacy": "Clinical efficacy",
    "resistance": "Resistance and treatment failure",
    "practice": "Evidence that could change practice",
}
clinical_review_taxa = {row["taxon"] for row in clinical if row["review_status"] != "Reference"}
if set(literature_by) != clinical_review_taxa:
    raise ValueError("Clinical literature coverage does not match the treatment profiles")
for taxon, review in literature_by.items():
    if set(review) != set(literature_topics):
        raise ValueError(f"Incomplete clinical literature review for {taxon}")
    for topic, finding in review.items():
        sources = finding["sources"]
        if not finding["summary"].strip() or not sources or any(
            not source["label"].strip() or urlsplit(source["url"]).scheme != "https"
            or not urlsplit(source["url"]).netloc for source in sources
        ):
            raise ValueError(f"Missing summary or invalid clinical citation for {taxon}: {topic}")
pipeline_by=defaultdict(list)
for r in pipeline:
    pipeline_by[r["taxon"]].append(r)

audit_rows = readcsv("ntd_drug_audit.csv")
drug_audit = {row["molecule"]: row for row in audit_rows}
assert len(drug_audit) == len(audit_rows)
assert all(row["display_name"] and (row["display_name"] == row["molecule"] or
           row["name_source"].startswith("https://")) for row in audit_rows)

def display_name(record):
    key = record["molecule"]
    return drug_audit.get(key, {}).get("display_name", key)

structures_by_molecule = defaultdict(list)
published_structures = {}
structure_keys = set()
for row in readcsv("ntd_compound_structures.csv"):
    key = (row["molecule"], row["component"])
    if key in structure_keys:
        raise ValueError(f"Duplicate compound structure row: {key}")
    structure_keys.add(key)
    if row["verification_status"] == "verified":
        if not re.fullmatch(r"[1-9][0-9]*", row["pubchem_cid"]):
            raise ValueError(f"Verified compound structure needs a numeric PubChem CID: {key}")
        if not row["structure_source_url"].startswith("https://"):
            raise ValueError(f"Verified compound structure needs an HTTPS source: {key}")
        structures_by_molecule[row["molecule"]].append(row)
    elif row["verification_status"] == "published_depiction":
        if row["component"] or not row["structure_source_url"].startswith("https://"):
            raise ValueError(f"Published compound depiction needs a whole-molecule HTTPS source: {key}")
        published_structures[row["molecule"]] = row

css="""
/* All phylogeny labels visible at default fit; no nested scrollbar. */
#phylogeny .tree-frame{height:auto!important;max-height:none!important;min-height:0!important;
 overflow:visible!important;display:flex;justify-content:center;align-items:center}
#phylogeny .tree-frame svg{display:block;width:100%;height:auto;max-height:none;min-width:880px!important}
#phylogeny .tree-frame{overflow-x:auto!important}
#phylogeny .tree-tabs{margin-bottom:12px}
.return-to-tree{display:inline-flex;align-items:center;gap:7px;padding:8px 12px;
 border:1px solid #dfe1e5;border-radius:8px;background:#f6f7f8;text-decoration:none;
 color:#41474f;font-weight:700;font-size:13px}
.return-to-tree:hover{background:#eef0f2}
.clinical-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px;margin:20px 0}
.clinical-panel{border:1px solid var(--edge);border-radius:12px;padding:22px;background:#fff;min-width:0}
.clinical-panel h2{font-size:21px;line-height:1.2}
.clinical-panel p{font-size:14px;line-height:1.65}
.clinical-panel .source{font-size:12px;overflow-wrap:anywhere}
.clinical-panel .review-date{font-size:11px;color:var(--muted)}
.clinical-literature{border-top:1px solid var(--edge);margin-top:16px;padding-top:14px}
.clinical-literature h3{font-size:16px;margin:0 0 10px}
.clinical-literature dt{font-size:13px;font-weight:750}
.clinical-literature dd{margin:0 0 12px}
.clinical-literature dd p{margin:4px 0}
.clinical-empty{border-left:4px solid #d5b46f;background:#faf8ef;padding:12px;color:#735f30;font-size:13px}
.pipeline-panel{border:1px solid var(--edge);border-radius:12px;padding:22px;background:#fff;margin:20px 0}
.pipeline-head{display:flex;gap:18px;flex-wrap:wrap;justify-content:space-between;align-items:start}
.pipeline-stages{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:5px;margin:14px 0 6px}
.pipeline-stage{min-width:0;padding:11px 3px;text-align:center;font-size:11px;font-weight:650;
 background:#f2f3f5;color:#585f68;border:1px solid #e8eaed;border-radius:5px}
.pipeline-candidate{--tone:#41474f;--tint:#eef0f2}
.pipeline-candidate[data-tone=active]{--tone:#562681;--tint:#f3edfa}
.pipeline-candidate[data-tone=failure]{--tone:#994300;--tint:#fff0e2}
.pipeline-stage.current,.pipeline-status{background:var(--tone);color:#fff;border-color:var(--tone)}
.pipeline-stage.current{box-shadow:0 0 0 2px var(--tint);font-weight:800}
.pipeline-candidate{padding:18px 0;border-bottom:1px solid var(--edge)}
.pipeline-candidate:last-child{border-bottom:0}
.pipeline-candidate h3{margin:0 0 5px;font-size:18px}
.pipeline-candidate p{margin:8px 0;color:#41474f;font-size:13px}
.pipeline-candidate .stage-note{font-size:12px;color:var(--muted)}
.pipeline-pill{font-size:11px;font-weight:750;padding:4px 9px;border-radius:20px;
 background:#eef0f2;color:#41474f;display:inline-block}
.pipeline-candidate .pipeline-pill{background:var(--tint);color:var(--tone)}
.pipeline-scope{font-size:12px;background:#f6f7f8;border-radius:6px;padding:10px;margin:9px 0}
.pipeline-legend{font-size:12px;color:var(--muted)}
.pipeline-stage-scroll{overflow-x:auto;max-width:100%;padding:5px 0}
.pipeline-stages{grid-template-columns:repeat(13,minmax(82px,1fr));min-width:1090px}
.pipeline-stage.undifferentiated{background:var(--tint);color:var(--tone);border:1px dashed var(--tone)}
.pipeline-stage{font-size:10px;padding:12px 6px;white-space:normal}
.pipeline-count-chart{margin:18px 0;padding:16px;border:1px solid var(--edge);border-radius:12px;background:white}
.pipeline-count-chart figcaption{font-size:17px;font-weight:750;color:#30343a}
.pipeline-count-chart .pipeline-counts{grid-template-columns:repeat(14,minmax(76px,1fr));min-width:1116px;margin:0;gap:4px}
.pipeline-count-column{display:grid;grid-template-rows:76px 52px 76px;gap:0;padding:21px 0}
.pipeline-counts:not(:has(.failure[tabindex="0"])) .pipeline-count-column{grid-template-rows:76px 52px 0;padding-bottom:2px}
.pipeline-count-track{position:relative;display:flex;justify-content:center;align-items:flex-end;color:#572882}
.pipeline-count-above{display:flex;min-width:0;align-items:stretch;justify-content:center}
.pipeline-count-above .pipeline-count-track{flex:1;min-width:0}
.pipeline-count-above .pipeline-count-track[tabindex="-1"]{display:none}
.pipeline-count-track.other{color:#485461}
.pipeline-count-track.other .pipeline-count-bar{background:#7b8794}
.pipeline-count-track:focus-visible{outline:2px solid #384454;outline-offset:-2px}
.pipeline-count-track.failure{align-items:flex-start;color:#ac5104}
.pipeline-count-number{position:absolute;bottom:calc(var(--bar-height) + 2px);font-size:14px;line-height:18px;font-weight:750}
.failure .pipeline-count-number{bottom:auto;top:calc(var(--bar-height) + 2px)}
.pipeline-count-bar{height:var(--bar-height);width:54%;max-width:54px;background:#652d91;border-radius:4px 4px 0 0}
.failure .pipeline-count-bar{background:#d96a0c;border-radius:0 0 4px 4px}
.pipeline-count-column .pipeline-stage{display:grid;place-items:center;text-align:center;white-space:normal;overflow-wrap:anywhere;padding:4px 2px;font-size:12px;line-height:1.18;border-radius:4px;background:#eff0f3;color:#343940}
.outcome-key{display:grid;grid-template-columns:minmax(0,1.45fr) repeat(2,minmax(0,1fr));gap:14px;margin:14px 0;font-size:14px;line-height:1.4}
.outcome-key .therapy-heading{display:flex;justify-content:space-between;align-items:center;padding:7px 10px;border-radius:6px;font-weight:650}
.outcome-key .therapy-list{list-style:none;padding:0;margin:3px 0 0}
.outcome-key .therapy-list li{margin:0;padding:0;border-bottom:1px solid #e7e9ec}
.therapy-list a{display:flex;align-items:baseline;justify-content:space-between;gap:10px;padding:7px 6px;color:#292d33;text-decoration:none}
.therapy-list span{min-width:0;overflow-wrap:anywhere;font-weight:550}
.therapy-list .therapy-year{font-size:13px;min-width:5ch;text-align:right;font-variant-numeric:tabular-nums}
.therapy-list small{margin-left:auto;flex:none;font-size:12px;color:#535960}
.therapy-list a:hover,.therapy-list a:focus-visible{background:#f5f6f8;text-decoration:underline}
.pipeline-candidate[id]{scroll-margin-top:110px}
.pipeline-candidate:target{outline:2px solid var(--tone);outline-offset:3px}
@media(max-width:850px){.outcome-key{grid-template-columns:1fr;gap:9px}}
.outcome-key b{margin-left:6px;font-variant-numeric:tabular-nums}
.outcome-key .up,.pipeline-candidate [data-outcome=active]{background:#f3edfa;color:#562681}
.outcome-key .down,.pipeline-candidate [data-outcome=failure]{background:#fff0e2;color:#994300}
.outcome-key .other,.pipeline-candidate [data-outcome=other]{background:#eef0f2;color:#41474f}
.pipeline-candidate .outcome-note{padding:9px 12px;border-radius:5px;border-left:4px solid currentColor;font-size:14px}
.outcome-note a{color:inherit;text-decoration:underline}
.pipeline-count-chart .outcome-help,.outcome-other{font-size:14px;line-height:1.5;margin:6px 0;color:#505760}
.outcome-other summary{cursor:pointer;font-weight:650}
.molecule-detail{display:grid;grid-template-columns:minmax(0,1fr) 220px;gap:18px;margin:14px 0}
.molecule-structure{border:1px solid var(--edge);border-radius:9px;padding:10px;text-align:center;align-self:start;background:#fff}
.molecule-structure img{width:100%;height:auto;max-width:190px;aspect-ratio:1;object-fit:contain}
.molecule-structure img.published-structure{aspect-ratio:auto;margin:6px 0}
.molecule-structure a{font-size:11px;overflow-wrap:anywhere}
.molecule-structure small{font-size:10px;display:block;color:var(--muted)}
.molecule-structure summary{cursor:pointer;font-size:12px;font-weight:650}
.ingredient-grid{display:grid;gap:10px;margin-top:8px}
.ingredient-grid>div+div{border-top:1px solid var(--edge);padding-top:10px}
.ingredient-grid small:first-child{font-size:12px;font-weight:650;color:#333}
@media(min-width:950px){
 .molecule-detail:has(.ingredient-grid){grid-template-columns:minmax(0,1fr) min(40%,390px)}
 .ingredient-grid{grid-template-columns:repeat(2,minmax(0,1fr))}
 .ingredient-grid>div+div{border:0;padding:0}
}
.pipeline-meta{display:grid;grid-template-columns:110px 1fr;gap:7px;font-size:12px;line-height:1.55}
.pipeline-meta dt{font-weight:700;color:var(--muted)}.pipeline-meta dd{margin:0;overflow-wrap:anywhere}
.pipeline-status{display:inline-block;font-size:11px;border-radius:20px;padding:3px 9px;margin-left:7px}
.pipeline-meta .program-status{color:var(--tone);font-weight:700}
.experimental-assays{border-top:1px solid var(--edge);margin-top:18px;padding-top:18px}
.experimental-assays h3{font-size:17px;margin:14px 0 10px}
.experimental-assays .assay{padding:12px;background:#fafafb;border:1px solid var(--edge);border-radius:8px;margin:9px 0}
.experimental-assays .assay strong{font-size:13px}
.experimental-assays .assay p{font-size:12px;margin:5px 0}
.assay-kind{font-size:10px;font-weight:700;color:#4b515a;text-transform:uppercase;letter-spacing:.05em}
.resistance-detail{font-size:14px;background:#f6f7f8;border:1px solid var(--edge);border-radius:8px;padding:12px;margin:12px 0}
.resistance-detail h4{margin:0 0 7px;font-size:16px}
.resistance-detail p{margin:7px 0;line-height:1.5}
.resistance-detail small{display:block;color:var(--muted)}
.pipeline-candidate .resistance-detail :not(h4){font-size:inherit}
@media(max-width:650px){.molecule-detail{grid-template-columns:1fr}.molecule-structure{max-width:250px}}
@media(max-width:820px){
 .clinical-grid{grid-template-columns:1fr}
 .pipeline-panel,.clinical-panel{padding:15px}
 .pipeline-stage{font-size:9px;padding:9px 2px}
}
"""
def clinical_literature(name):
    review = literature_by.get(name)
    if not review:
        return ""
    findings = []
    for topic, title in literature_topics.items():
        finding = review[topic]
        links = " · ".join(
            f'<a href="{E(source["url"])}" target="_blank" rel="noopener noreferrer">'
            f'{E(source["label"])}</a>'
            for source in finding["sources"]
        )
        findings.append(
            f'<dt>{E(title)}</dt><dd><p>{E(finding["summary"])}</p>'
            f'<p class="source">{links}</p></dd>'
        )
    return (
        '<div class="clinical-literature" id="clinical-literature">'
        '<h3>Clinical literature</h3><dl>' + "".join(findings) + '</dl></div>'
    )


def panels(name):
    """Treatment guidance only; diagnostic information is intentionally omitted."""
    item = clinical_by.get(name)
    if item:
        sources = [
            f'<a href="{E(url)}" target="_blank" rel="noopener noreferrer">{label}</a>'
            for url, label in (
                (item["therapeutic_source_url"], "Treatment guidance and source"),
                (item.get("additional_therapeutic_source_url"), "Additional treatment source"),
            )
            if url
        ]
        source_links = '<p class="source">' + ' · '.join(sources) + '</p>' if sources else ""
        care = (
            f'<p>{E(item["first_line_therapy"])}</p>'
            f'<div class="pipeline-scope">{E(item["clinical_notes"])}</div>'
            + source_links
            + f'<p class="review-date">Treatment guidance reviewed: {E(item["reviewed_on"])}</p>'
            + clinical_literature(name)
        )
    else:
        care = ('<p class="clinical-empty">Not yet curated for this organism. '
                'First-line treatment is not assigned without a clinical reference.</p>')
    return (
        '<section class="clinical-panel" id="therapy">'
        '<span class="eyebrow">Clinical management</span>'
        '<h2>First-line therapy</h2>' + care + '</section>'
    )


def timeline(stage):
    # Undifferentiated Phase II occupies the IIa/IIb region without falsely
    # asserting that either subphase was completed or separately conducted.
    cells=[]
    for st in STAGES:
        uncertain=stage=="Phase II" and st in ("Phase IIa","Phase IIb")
        current=st==stage
        cls=(" current" if current else "")+(" undifferentiated" if uncertain else "")
        cls+=(" approved" if st=="Approved" else "")
        cells.append(f'<div class="pipeline-stage{cls}">{E(st)}</div>')
    hint=("Phase II (IIa versus IIb not reported)" if stage=="Phase II" else stage)
    return (f'<div class="stage-note">Reported milestone: <strong>{E(hint)}</strong></div>'
            '<div class="pipeline-stage-scroll"><div class="pipeline-stages" '
            f'role="img" aria-label="Reported development stage: {E(hint)}">'
            +"".join(cells)+'</div></div>')


# Only reviewed, stage-specific exceptions change the default direction.
outcomes = {}
for row in readcsv("ntd_pipeline_outcomes.csv"):
    key = row["taxon"], row["molecule"]
    if (key in outcomes or key not in extra or row["stage"] != extra[key]["stage_detail"]
            or row.get("stage_attained", "") not in {"", "yes", "no"}
            or (row.get("stage_attained") == "no" and row["outcome"] != "other")
            or row["outcome"] not in {"failure", "other", "active"}
            or not row["reason"].strip() or not row["source_url"].startswith("https://")):
        raise ValueError(f"Review pipeline outcome for {key}")
    outcomes[key] = row


def outcome_for(record):
    key = record["taxon"], record["molecule"]
    if key in outcomes:
        return outcomes[key]["outcome"]
    status = extra[key]["program_status"]
    if record["program_type"] == "Historical trial" or re.search(
        r"\b(terminated|halted|suspended|deprioritized|on hold|discontinued|withdrawn|unverified|historical|negative)\b", status, re.I
    ):
        return "other"
    return "active"


def plotted_stage(record):
    key = record["taxon"], record["molecule"]
    if outcomes.get(key, {}).get("stage_attained") == "no":
        return None
    return extra[key]["stage_detail"]


def outcome_note(record):
    group = outcome_for(record)
    row = outcomes.get((record["taxon"], record["molecule"]))
    label = {"failure":"Reported failure", "other":"Other or unresolved",
             "active":"Active or presumed active"}[group]
    if plotted_stage(record) is None:
        label = "Outside the bars"
    if group == "active" and record["program_type"] == "Established treatment":
        label = "Established use or approval"
    evidence = (f' · {E(row["reason"])} <a href="{E(row["source_url"])}">Source</a>'
                if row else "")
    return (f'<p class="outcome-note" data-outcome="{group}">'
            f'<strong>{label}</strong>{evidence}</p>')


def advancement(record):
    history = milestones.get((record["taxon"], record["molecule"]), ())
    return max((r for r in history if r.get("advancement_basis")),
               key=lambda r: (int(r["year"]), r["advancement_basis"] == "event"),
               default=None)


def advancement_label(row):
    if not row:
        return "—"
    suffix = "*" if row["advancement_basis"] == "report" else ""
    return E(row["year"]) + suffix


def stage_count_chart(candidates):
    groups = defaultdict(list)
    outside = []
    for record, _ in candidates:
        stage = plotted_stage(record)
        if stage is None:
            outside.append(display_name(record))
        else:
            groups[outcome_for(record), stage].append(display_name(record))
    scale = max(map(len, groups.values()), default=1)
    stages = STAGES.copy()
    stages.insert(stages.index("Phase IIb") + 1, "Phase II")

    def track(group, stage):
        names = groups[group, stage]
        label = {"failure": "Reported failures", "other": "Other or unresolved",
                 "active": "Active, presumed active or established"}[group]
        title = f'{stage} · {label} ({len(names)}) ' + ', '.join(names)
        return (f'<div class="pipeline-count-track {group}" title="{E(title)}" '
                f'aria-label="{E(title)}" role="img" tabindex="{0 if names else -1}" '
                f'style="--bar-height:{100*len(names)/scale:.6g}%">'
                f'<span class="pipeline-count-number">{len(names) or ""}</span>'
                '<span class="pipeline-count-bar" aria-hidden="true"></span></div>')

    columns = []
    for stage in stages:
        label = "Phase II (unspecified)" if stage == "Phase II" else stage
        columns.append('<div class="pipeline-count-column"><div class="pipeline-count-above">'
                       +track("active",stage)+track("other",stage)+'</div>'
                       +f'<div class="pipeline-stage">{E(label)}</div>'
                       +track("failure",stage)+'</div>')
    assert sum(map(len, groups.values())) + len(outside) == len(candidates)
    items = defaultdict(list)
    for index, (record, _) in enumerate(candidates, 1):
        stage = plotted_stage(record)
        key = outcome_for(record) if stage else "outside"
        latest = advancement(record) if stage else None
        hint = latest["evidence"] if latest else "No verified advancement year in the Atlas"
        items[key].append(
            f'<li><a href="#therapy-{index}"><span>{E(display_name(record))}</span>'
            f'<small>{E(stage or "Stage unverified")}</small>'
            f'<strong class="therapy-year" title="{E(hint)}">{advancement_label(latest)}</strong></a></li>'
        )

    def summary(key, color, label):
        entries = items[key]
        listing = '<ul class="therapy-list">' + ''.join(entries) + '</ul>' if entries else ''
        return (f'<div class="therapy-group" data-group="{key}">'
                f'<div class="therapy-heading {color}">{label} <b>{len(entries)}</b></div>'
                f'{listing}</div>')

    details = ('<div class="outcome-other">Outside the bars (' + str(len(outside)) + ')'
               '<ul class="therapy-list">' + ''.join(items["outside"]) + '</ul></div>' if outside else '')
    return (
        '<figure class="pipeline-count-chart">'
        f'<figcaption id="pipeline-count-caption">{len(candidates) - len(outside)} distinct entries by highest documented stage</figcaption>'
        '<p class="outcome-help">Year of latest documented progress for this organism and therapy. '
        '* marks the year results were reported when the event date is unknown. '
        'A dash means no year is verified. The year may differ from when the highest stage was first reached.</p>'
        '<div class="outcome-key">'
        + summary("active", "up", "↑ Active, presumed active or established")
        + summary("failure", "down", "↓ Reported failures")
        + summary("other", "other", "↑ Other or unresolved")
        + '</div>'
        + '<div class="pipeline-stage-scroll" tabindex="0" role="region" aria-labelledby="pipeline-count-caption">'
        '<div class="pipeline-stages pipeline-counts">'
        + "".join(columns) + '</div></div>'
        + '<p class="outcome-help">Purple shows active, presumed active or established entries. '
        'Gray shows the last documented stage of paused, discontinued, historical or uncertain programs. '
        'Orange marks a reported negative result or safety failure for the studied use. '
        'A gap in reporting alone never counts as failure.</p>'
        + details + '</figure>'
    )


def chemical_card(record):
    note = drug_audit.get(record["molecule"], {}).get("structure_note", "")
    structures = structures_by_molecule.get(record["molecule"], [])
    if not structures and record["pubchem_cid"]:
        structures = [{"pubchem_cid": record["pubchem_cid"], "component": "",
                       "chemical_form": "", "structure_source_url": "", "source_locator": ""}]
    if not structures:
        published = published_structures.get(record["molecule"])
        if published:
            asset = Path("figures/structures") / f'{slug(record["molecule"])}.png'
            depiction = ""
            if (DOCS / asset).is_file():
                url = f"../{asset.as_posix()}"
                depiction = (
                    f'<a href="{E(url)}" target="_blank" rel="noopener noreferrer" '
                    f'aria-label="Open full-size structure of {E(record["molecule"])}">'
                    f'<img class="published-structure" src="{E(url)}" loading="lazy" '
                    f'alt="2D chemical structure of {E(record["molecule"])}"></a>'
                )
            return ('<div class="molecule-structure">'
                    + depiction +
                    f'<a href="{E(published["structure_source_url"])}" target="_blank" rel="noopener noreferrer">'
                    f'{E(published["source_locator"])}</a>'
                    '</div>')
        message = note or "Chemical structure not yet verified."
        source = ""
        if drug_audit.get(record["molecule"], {}).get("structure_review") == "Unresolved":
            source = f'<a href="{E(record["evidence_source"])}" target="_blank" rel="noopener noreferrer">Review source</a>'
        return f'<div class="molecule-structure"><small>{E(message)}</small>{source}</div>'
    depictions = []
    for structure in structures:
        cid = E(structure["pubchem_cid"])
        name = structure["component"] or record["molecule"]
        image_url = f'https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cid/{cid}/PNG?image_size=300x300'
        compound_url = f'https://pubchem.ncbi.nlm.nih.gov/compound/{cid}'
        form = structure["chemical_form"]
        source_url = structure["structure_source_url"]
        source_label = structure["source_locator"] or "Structure source"
        component = f'<small>{E(name)}</small>' if structure["component"] else ""
        form_label = f'<small>{E(form)}</small>' if form else ""
        source_link = ""
        if source_url and source_url != compound_url:
            source_link = (f'<small><a href="{E(source_url)}" target="_blank" '
                           f'rel="noopener noreferrer">{E(source_label)}</a></small>')
        depictions.append(
            '<div>' + component
            + f'<img src="{image_url}" width="190" height="190" loading="lazy" '
            f'alt="2D chemical structure of {E(name)}">'
            f'<a href="{compound_url}" target="_blank" rel="noopener noreferrer">'
            f'View verified PubChem compound CID {cid}</a>' + form_label + source_link + '</div>'
        )
    message = f'<small>{E(note)}</small>' if note else ""
    if len(depictions) > 1:
        return (f'<div class="molecule-structure">{message}<details open>'
                f'<summary>{len(depictions)} ingredient structures</summary>'
                '<div class="ingredient-grid">' + "".join(depictions) + '</div></details></div>')
    return '<div class="molecule-structure">' + message + "".join(depictions) + '</div>'


def clinical_trials(record):
    raw=record["trial_ids"].strip()
    if not raw:
        return 'No registry identifier curated for this program.'
    links=[]
    for tid in raw.split(";"):
        tid=tid.strip()
        if tid.startswith("NCT") and len(tid)==11 and tid[3:].isdigit():
            links.append(f'<a href="https://clinicaltrials.gov/study/{E(tid)}" '
                         'target="_blank" rel="noopener noreferrer">'+E(tid)+'</a>')
        else:
            links.append(E(tid))
    return " · ".join(links)


def assay_panel(name):
    """Source-backed assay examples belong to the organism, not generic method score."""
    examples=assays_by.get(name,[])
    groups={"Biochemical":[],"Phenotypic":[]}
    for a in examples:
        groups[a["assay_type"]].append(a)
    out='<div class="experimental-assays" id="organism-assays">'
    out+='<h3>Available biochemical assays and phenotypic screens</h3>'
    out+='<p class="subtitle">Source-backed examples, with experimental stage and readout. '
    out+='Not yet curated means no conclusion about availability.</p>'
    for kind,heading in (("Biochemical","Biochemical and target-functional assays"),
                         ("Phenotypic","Phenotypic screening and susceptibility assays")):
        out+='<h3>'+heading+'</h3>'
        if not groups[kind] and name in reviewed_assays:
            out+='<p>Reviewed · no direct species-specific assay confirmed in the studies examined.</p>'
        elif not groups[kind]:
            out+='<p class="subtitle">No '+kind.lower()+' assay curated for this species yet.</p>'
        for r in groups[kind]:
            out+='<div class="assay"><span class="assay-kind">'+E(r["assay_type"])+'</span>'
            out+='<p><strong>'+E(r["assay_name"])+'</strong></p>'
            out+='<p><strong>System:</strong> '+E(r["experimental_system"])+'</p>'
            out+='<p><strong>Readout:</strong> '+E(r["readout"])+'</p>'
            out+='<p><strong>Throughput:</strong> '+E(r["screening_scale"])+'</p>'
            out+='<p><strong>Scope:</strong> '+E(r["evidence_scope"])+'</p>'
            out+='<a class="doi" href="'+E(r["source_url"])+'" target="_blank" '
            out+='rel="noopener noreferrer">Original experimental publication</a></div>'
    return out+'</div>'


# The current pipeline is the denominator. Legacy fields remain for unreviewed agents.
reviews = readcsv("ntd_molecular_mechanisms.csv")
review_by = {(r["taxon"], r["molecule"]): r for r in reviews}
evidence = readcsv("ntd_mechanism_evidence.csv")
papers = {r["id"]:r for r in evidence}
assert len(review_by)==len(reviews) and review_by.keys() <= molecular_by.keys()
assert len(papers)==len(evidence)
assert all(r["sources"] and set(r["sources"].split()) <= papers.keys() for r in reviews)
assert all(p["url"].startswith("https://") for p in evidence)
labels = {"Established":("✓","#6938A5"), "Proposed":("◇","#A68AD4"),
          "Unknown":("?","#747984"), "Not yet assessed":("—","#B8BDC6")}
def certainty(grade):
    return {"A":"Established","B":"Established","C":"Proposed","D":"Proposed",
            "U":"Unknown","NA":"Not yet assessed"}[grade]

def mark(label):
    symbol,color = labels[label]
    return f'<b aria-hidden="true" style="color:{color}">{symbol}</b> {label}'

def mechanism_summary(name,candidates):
    counts = Counter(certainty(review_by.get((name,r["molecule"]),{}).get("moa_grade","NA"))
                     for r,_ in candidates)
    if not candidates:
        return ""
    badges = "".join(f'<span>{mark(label)} <strong>{counts[label]}</strong></span>' for label in labels)
    return (f'<div class="moa-overview"><h4>Mechanism confidence · {E(name)}</h4>'
            f'<div style="display:flex;gap:1em;flex-wrap:wrap">{badges}</div></div>')

def review_html(r):
    def grade(key):
        g=r[key+"_grade"]
        return mark(certainty(g))+" · "+E(g)
    citations=[]
    for key in r["sources"].split():
        p=papers[key]
        link = f'<a href="{E(p["url"])}">{E(p["title"])}</a>'
        doi = f'<a href="https://doi.org/{E(p["doi"])}">DOI</a>' if p["doi"] else ""
        citations.append(f'<li><strong>{E(p["first_author"])} · {E(p["year"])}</strong> {link} '
                         f'{E(p["journal"])} · {doi}<br>{E(p["evidence"])}<small>{E(p["access"])}</small></li>')
    return (f'<div class="resistance-detail mechanism-review" style="overflow-wrap:anywhere"><h4>Molecular mechanism</h4>'
            f'<p><strong>Target</strong> · {grade("target")}<br>{E(r["target"])}</p>'
            f'<p><strong>Mechanism</strong> · {grade("moa")}<br>{E(r["summary"])}</p>'
            f'<small>{E(r["scope"])} · Reviewed {E(r["reviewed"])}</small>'
            f'<details><summary>Mechanistic history and sources ({len(citations)})</summary>'
            f'<p>{E(r["history"])}</p><ol>{"".join(citations)}</ol></details>'
            f'<details><summary>Resistance · {grade("resistance")}</summary><p>{E(r["resistance"])}</p></details>'
            '<small>A convergent · B strong direct · C supportive · D indirect · U unresolved · '
            '<a href="https://github.com/rothjs-PhD/NeglectedTropicalDiseases_ResearchReview/blob/main/methodology/molecular_mechanism_review.md">Review method</a></small></div>')

def target_line(name,r,metadata):
    reviewed=review_by.get((name,r["molecule"]))
    if reviewed:
        return mark(certainty(reviewed["moa_grade"]))+" · "+E(reviewed["target"])
    return mark("Not yet assessed")+" · Prior annotation · "+E(metadata["mechanism"])


def molecular_panel(name,molecule):
    if (name,molecule) in review_by:
        return review_html(review_by[name,molecule])
    m=molecular_by[(name,molecule)]
    out='<div class="resistance-detail"><h4>Target and drug-resistance evidence</h4>'
    for k,title in (("molecular_target","Molecular target"),("mechanism_of_action","Mechanism of action"),
                    ("resistance_mechanism","Resistance mechanism")):
        out+='<p><strong>'+title+':</strong> '+E(m[k])+'</p>'
    out+='<p><strong>Target evidence:</strong> '+E(m["target_evidence_level"])
    if m["target_source_url"]:
        out+=' · <a href="'+E(m["target_source_url"])+'" target="_blank" rel="noopener noreferrer">Target study</a>'
    out+='</p><p><strong>Resistance evidence:</strong> '+E(m["resistance_evidence_level"])
    if m["resistance_source_url"]:
        out+=' · <a href="'+E(m["resistance_source_url"])+'" target="_blank" rel="noopener noreferrer">Resistance study</a>'
    out+='</p><small>'+E(m["limitations"])+'</small></div>'
    return out


def milestone_history(name,molecule):
    records=milestones.get((name,molecule),[])
    if not records:
        return ""
    entries="".join(
        f'<li><strong>{E(row["year"])}</strong> · {E(row["evidence"])} '
        f'<small>({E(row["scope"])})</small> · '
        f'<a href="{E(row["source_url"])}">Source</a></li>'
        for row in sorted(records,key=lambda row: row["year"])
    )
    return '<div class="resistance-detail"><h4>Evidence history</h4><ul>'+entries+'</ul></div>'


def development(name):
    candidates = [(row, extra[(name, row["molecule"])]) for row in pipeline_by.get(name, [])]
    candidates.sort(key=lambda item: (plotted_stage(item[0]) is None,
                     pipeline_key(item[1]["stage_detail"], item[0]["molecule"])))
    if not candidates:
        content=(
            '<div class="clinical-empty">No pipeline molecules have been curated for this organism yet. '
            'This does not establish an absence of ongoing drug development.</div>'
        )
    else:
        content=''
        for index, (r, metadata) in enumerate(candidates, 1):
            latest = advancement(r) if plotted_stage(r) else None
            progress = (
                f'<p><strong>Latest documented progress · {E(latest["year"])}</strong> '
                f'({"report year" if latest["advancement_basis"] == "report" else "event year"}) · '
                f'<a href="{E(latest["source_url"])}">{E(latest["evidence"])}</a></p>'
                if latest else '<p>Advancement year unverified for this organism and therapy.</p>'
            )
            established=r["program_type"]=="Established treatment"
            status=metadata["program_status"]
            name_url = drug_audit.get(r["molecule"], {}).get("name_source")
            name_link = (f' · <a href="{E(name_url)}" target="_blank" rel="noopener noreferrer">Name source</a>'
                         if name_url else "")
            pill=("Established treatment" if established else
                  "Historical clinical trial" if r["program_type"]=="Historical trial" else
                  "Laboratory / research lead (not a clinical program)"
                  if r["program_type"]=="Research lead" else "Investigational program")
            content+=(
                f'<article class="pipeline-candidate" id="therapy-{index}" data-tone="{outcome_for(r)}">'
                f'<h3>{E(display_name(r))} '
                f'<span class="pipeline-status">{E(status)}</span></h3>'
                f'<span class="pipeline-pill{" established" if established else " research-lead" if r["program_type"]=="Research lead" else ""}">{pill}</span>'
                f'<p><strong>Indication/program:</strong> {E(r["indication"])}</p>'
                +progress+outcome_note(r)
                +(timeline(plotted_stage(r)) if plotted_stage(r) else
                  f'<div class="stage-note">Planned stage only: {E(metadata["stage_detail"])}</div>')
                +'<div class="molecule-detail"><div>'
                '<dl class="pipeline-meta">'
                f'<dt>Trial IDs</dt><dd>{clinical_trials(metadata)}</dd>'
                f'<dt>Target / MOA</dt><dd>{target_line(name,r,metadata)}</dd>'
                f'<dt>Program status</dt><dd class="program-status">{E(status)}</dd>'
                f'<dt>Reviewed</dt><dd>{E(metadata["checked_on"])}</dd>'
                '</dl>'
                +milestone_history(name,r["molecule"])
                +molecular_panel(name,r["molecule"])
                +f'<p class="pipeline-scope">{E(r["evidence_scope_notes"])}</p>'
                f'<p class="pipeline-scope">{E(metadata["curator_note"])}</p>'
                f'<p class="source"><a href="{E(metadata["evidence_source"])}" target="_blank" '
                'rel="noopener noreferrer">Program stage and trial source</a>'
                ' · <a href="'+E(r["source_url"])+'" target="_blank" rel="noopener noreferrer">'
                'Original program record</a>' + name_link + '</p>'
                '</div>'+chemical_card(metadata)+'</div>'
                '</article>'
            )
    review=coverage[name]
    return (
        '<section class="pipeline-panel" id="development-pipeline">'
        '<div class="pipeline-head"><div><span class="eyebrow">Research and development</span>'
        '<h2>Therapeutic development pipeline</h2>'
        '<p class="subtitle">Most advanced stage first, then alphabetical by agent. Unspecified Phase II follows the named Phase II subphases.</p>'
        f'<p class="subtitle"><strong>{E(review["evidence_status"])}</strong> · {E(review["remaining_work"])}</p>'
        '</div></div>'
        +stage_count_chart(candidates)+mechanism_summary(name,candidates)+unphased_html(name)+content+
        '<p class="pipeline-legend">The marker is the last documented milestone, not proof '
        'that every earlier milestone was completed. Research leads may be far from candidate nomination. Phase II without explicit IIa/IIb '
        'designation is shown across the IIa–IIb region as unspecified, not two completed '
        'trials. Status (active, terminated, approved, etc.) is tracked separately. '
        'Approval depends on jurisdiction and indication, and disease-wide programs do '
        'not imply species-specific clinical efficacy.</p></section>'
    )


# Main page: no internal scroll, entire tree visible at the fitted default zoom.
index=DOCS/"index.html"
site=index.read_text(encoding="utf-8")
if 'id="phylogeny"' not in site or 'id="capabilities"' not in site:
    raise RuntimeError("Tree-first homepage not found; run restructure_portal.py first")
site=site.replace("</style>",css+"</style>",1)
# Avoid old JS forcing width >100% by default; explicitly retain zoom-on-demand.
assert 'let current=' in site and "zoom=1" in site
index.write_text(site,encoding="utf-8")

# Shared by individual profiles and the genus pages assembled from their headers.
molecule_navigation = """<style>
#mol-nav[hidden],#mol-links[hidden]{display:none}
#mol-nav{display:block;position:fixed;z-index:15;left:10px;top:calc(var(--profile-height,115px) + 12px);width:198px;background:white;border:1px solid var(--edge);border-radius:10px;box-shadow:0 3px 14px #18253612;overflow:hidden;font-size:14px;line-height:1.35}
#mol-nav button{font:inherit;font-weight:700;text-align:left;display:flex;justify-content:space-between;width:100%;background:white;border:0;padding:11px;color:inherit;cursor:pointer}
#mol-nav button::after{content:'−'}
#mol-nav button[aria-expanded=false]::after{content:'+'}
#mol-links{overflow:auto;max-height:calc(100dvh - var(--profile-height,115px) - 91px);padding:0 5px 6px}
#mol-links a{font-weight:400;display:flex;align-items:baseline;gap:8px;padding:6px;border-radius:6px;color:#41474f;text-decoration:none;overflow-wrap:anywhere}
#mol-links a::before{content:'';flex:none;width:8px;height:8px;border-radius:50%;background:currentColor}
#mol-links a[data-kind=active]{color:#562681}
#mol-links a[data-kind=failure]{color:#994300}
#mol-links a:hover,#mol-links a[aria-current]{background:#f1f2f5}
#mol-links a[aria-current]{font-weight:800}
#mol-links a:focus-visible{outline:2px solid currentColor;outline-offset:-2px}
@media(min-width:1050px){#development-pipeline.with-index{margin-left:var(--mol-space)}}
@media(max-width:1049px){
 #mol-nav{top:auto;bottom:12px;width:min(280px,90vw)}
 #mol-nav:has(button[aria-expanded=false]){width:155px}
 #mol-links{max-height:min(52dvh,calc(100dvh - var(--profile-height,115px) - 90px))}
}
</style><script>
document.addEventListener('DOMContentLoaded',()=>{
 const panel=document.getElementById('development-pipeline');
 if(!panel)return;
 // The chart already resolves species filters and ties at the highest stage.
 const chart=new Map([...panel.querySelectorAll('.therapy-list a')].map(a=>[a.hash.slice(1),a]));
 const cards=[...panel.querySelectorAll('.agent:not([hidden]),:scope > .pipeline-candidate')];
 if(!cards.length)return;
 const nav=document.createElement('nav');
 nav.id='mol-nav';
 nav.hidden=true;
 nav.setAttribute('aria-label','Pipeline molecules');
 nav.innerHTML='<button type="button" aria-controls="mol-links">Molecules ('+cards.length+')</button><div id="mol-links"></div>';
 document.body.append(nav);
 const button=nav.firstElementChild,list=nav.lastElementChild;
 const wide=matchMedia('(min-width:1050px)');
 const labels={active:'Active, presumed active or established',failure:'Reported failure',other:'Other or unresolved'};
 const links=cards.map(card=>{
   const source=chart.get(card.id),a=document.createElement('a');
   const kind=source?.closest('[data-group]')?.dataset.group||card.dataset.tone||'other';
   a.dataset.kind=kind;
   a.textContent=source?.querySelector('span')?.textContent||card.querySelector('summary,h3').firstChild.textContent.trim();
   a.href='#'+card.id;
   a.title=labels[kind];
   a.setAttribute('aria-label',a.textContent+' · '+labels[kind]);
   a.addEventListener('click',event=>{
     if(event.ctrlKey||event.metaKey||event.shiftKey||event.altKey)return;
     event.preventDefault();
     if(card.tagName==='DETAILS')card.open=true;
     if(!wide.matches)expand(false);
     if(location.hash!==a.hash)history.pushState(null,'',a.hash);
     card.tabIndex=-1;
     card.focus({preventScroll:true});
     window.scrollBy(0,card.getBoundingClientRect().top-topEdge()-12);
     schedule();
   });
   list.append(a);
   return a;
 });
 const bar=document.querySelector('.profile-navigation');
 const topEdge=()=>bar?.getBoundingClientRect().bottom||0;
 let current=-1,queued=false;
 function expand(open){
   list.hidden=!open;
   button.setAttribute('aria-expanded',String(open));
   if(open){current=-1;schedule();}
 }
 function layout(){
   panel.classList.remove('with-index');
   panel.style.setProperty('--mol-space',Math.max(0,222-panel.getBoundingClientRect().left)+'px');
   panel.classList.add('with-index');
   schedule();
 }
 function update(){
   queued=false;
   const bounds=panel.getBoundingClientRect(),top=topEdge();
   nav.hidden=bounds.top>innerHeight*.65||bounds.bottom<=top+12;
   if(nav.hidden)return;
   const cursor=top+Math.max(30,(innerHeight-top)*.21);
   let i=cards.findIndex(card=>card.getBoundingClientRect().bottom>cursor);
   if(i>=0&&cards[i].getBoundingClientRect().top>cursor)i--;
   if(i<0&&cards.at(-1).getBoundingClientRect().bottom<=cursor)i=cards.length-1;
   if(i===current)return;
   current=i;
   links.forEach(a=>a.removeAttribute('aria-current'));
   if(i<0)return;
   const active=links[i];
   active.setAttribute('aria-current','location');
   const row=active.getBoundingClientRect(),box=list.getBoundingClientRect();
   if(row.top<box.top||row.bottom>box.bottom)list.scrollTop+=row.top-box.top-(box.height-row.height)/2;
 }
 function schedule(){if(!queued){queued=true;requestAnimationFrame(update);}}
 button.onclick=()=>expand(list.hidden);
 nav.addEventListener('keydown',e=>{if(e.key==='Escape'){expand(false);button.focus();}});
 wide.addEventListener('change',()=>expand(wide.matches));
 addEventListener('resize',layout);
 addEventListener('scroll',schedule,{passive:true});
 new ResizeObserver(schedule).observe(panel);
 expand(wide.matches);
 layout();
});
</script>"""

# Organism pages: add return link above the profile, preserve existing bottom return.
updated=0
for r in taxa:
    name=r["taxon"]
    path=PAGES/(slug(name)+".html")
    source=path.read_text(encoding="utf-8")
    if 'id="phylogeny-context"' not in source or 'id="selected-capabilities"' in source or "Experimental capabilities" not in source:
        raise RuntimeError(f"Expected highlighted tree and detailed experimental capabilities, without duplicate matrix, for {name}")
    opening='<div class="profile-header">'
    if opening not in source:
        raise RuntimeError(f"Missing top profile section: {name}")
    source=source.replace(
        opening,
        '<div style="padding-top:23px"><a class="return-to-tree" href="../index.html#phylogeny">'
        '← Return to organism tree</a></div>'+opening,1
    )
    anchor='<section class="card"><h2>Primary literature and experimental systems</h2>'
    if anchor not in source:
        raise RuntimeError(f"Missing reference section for {name}")
    # Append assay evidence within the existing Experimental capabilities card.
    exp=source.index('<h2>Experimental capabilities</h2>')
    exp_end=source.index('</section></div>',exp)
    source=source[:exp_end]+assay_panel(name)+source[exp_end:]
    source=source.replace(anchor,panels(name)+development(name)+anchor,1)
    if "← Return to organism tree" not in source:
        raise RuntimeError(f"Lost bottom return link for {name}")
    source=source.replace("</style>",css+"</style>",1)
    source=source.replace("</head>",molecule_navigation+"</head>",1)
    path.write_text(source,encoding="utf-8")
    updated+=1
print(f"Enhanced 1 homepage and {updated} organism profiles. Clinical summaries: {len(clinical)}; pipeline observations: {len(pipeline)}.")
