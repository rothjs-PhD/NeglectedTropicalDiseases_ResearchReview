"""Compose the genus view from the final source-linked organism profiles."""
from pathlib import Path
import re

STYLE = """<style>
.joined summary{cursor:pointer;padding:12px 0;font-weight:600}
.joined>details{border-top:1px solid var(--edge)}
.joined .labels,.filters{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0}
.joined .labels{display:inline-flex;margin-left:10px}
.labels em,.filters a{padding:5px 9px;border-radius:6px;background:var(--soft);color:#15534d;font-size:14px}
.filters a[aria-current],.filters a:hover{background:#15534d;color:white}
.matrix{overflow:auto}.matrix table{width:100%;font-size:14px;border-collapse:collapse}
.matrix th,.matrix td{padding:9px;text-align:center;border-bottom:1px solid var(--edge)}
.matrix th:first-child{text-align:left;white-space:nowrap;position:sticky;left:0;background:white}
.matrix .positive{background:var(--soft);color:#15534d;font-weight:bold}
.joined [hidden]{display:none!important}
.joined article{margin-bottom:16px}
#clinical-literature{scroll-margin-top:155px}
</style>"""

SCRIPT = """<script>
const filterLinks=[...document.querySelectorAll('.filters a')];
const requested=new URLSearchParams(location.search).get('species');
const focusSpecies=filterLinks.some(a=>a.dataset.key===requested)?requested:'';
for(const a of filterLinks){
 if(a.dataset.key===focusSpecies)a.setAttribute('aria-current','page');
}
document.querySelector('#scope').textContent=focusSpecies?'Showing L. '+focusSpecies:'Showing all species · Tree reference is L. donovani';
const tree=document.querySelector('#tree-'+(focusSpecies||'donovani'));
tree.replaceWith(document.importNode(tree.content,true));
for(const el of document.querySelectorAll('[data-members]')){
 el.hidden=!!focusSpecies && !el.dataset.members.split(' ').includes(focusSpecies);
 if(el.tagName==='DETAILS'&&!el.hidden&&focusSpecies)el.open=true;
}
const chart=document.querySelector('.pipeline-count-chart');
const cols=[...chart.querySelectorAll('.pipeline-count-column')];
const stages=cols.map(c=>c.querySelector('.pipeline-stage').textContent);
const totals=cols.map(()=>0);
for(const group of document.querySelectorAll('.agent:not([hidden])')){
 const indices=[...group.querySelectorAll('[data-stage]:not([hidden])')].map(el=>stages.indexOf(el.dataset.stage));
 totals[Math.max(...indices)]++;
}
cols.forEach((col,i)=>{
 col.querySelector('.pipeline-count-number').textContent='n='+totals[i];
 col.querySelector('.pipeline-count-track').style.setProperty('--bar-height',100*totals[i]/Math.max(1,...totals)+'%');
});
chart.querySelector('figcaption').textContent=totals.reduce((a,b)=>a+b,0)+' distinct agents by reported stage';
chart.hidden=false;
function jump(){
 const target=document.getElementById(location.hash.slice(1));
 if(target)target.scrollIntoView();
}
window.addEventListener('load',jump);
</script>"""


def labels(keys):
    return '<span class="labels">' + ''.join(f'<em>L. {k}</em>' for k in keys) + '</span>'


def group(items):
    result = {}
    for key, html in items:
        result.setdefault(html, []).append(key)
    return result.items()


def pipeline(pages):
    agents = {}
    for key, sections in pages.items():
        for article in re.findall(r'<article class="pipeline-candidate">.*?</article>', sections[7], re.S):
            name = re.search(r'<h3>(.*?) <span', article)[1]
            agents.setdefault(name, []).append((key, article))
    original = pages['donovani'][7]
    chart = re.search(r'<figure class="pipeline-count-chart">.*?</figure>', original, re.S)[0]
    yield chart.replace('<figure ', '<figure hidden ')
    yield ('<p>Each agent counts once at its furthest displayed milestone in this view. '
           'Expand an agent to compare indications, species evidence and individual stages. '
           'A program listing alone does not establish efficacy in each species.</p>')
    for name, items in agents.items():
        keys = [k for k, _ in items]
        yield f'<details class="agent" data-members="{" ".join(keys)}"><summary>{name}{labels(keys)}</summary>'
        for article, members in group(items):
            stage = re.search(r'Reported milestone: <strong>(.*?)</strong>', article)[1]
            if stage.startswith('Phase II ('):
                stage = 'Phase II (unspecified)'
            if f'>{stage}</div>' not in chart:
                raise ValueError(stage)
            yield f'<div data-members="{" ".join(members)}" data-stage="{stage}">{labels(members)}{article}</div>'
        yield '</details>'


def matrix(pages):
    yield '<div class="matrix"><table><thead><tr><th>Species</th>'
    pattern = r'<div class="cap( yes)?"><strong>(.*?)</strong><small>(.*?)</small>'
    columns = [x[1] for x in re.findall(pattern, pages['donovani'][2])]
    for name in columns:
        yield f'<th>{name}</th>'
    yield '<th>Agents</th></tr></thead><tbody>'
    for key, sections in pages.items():
        caps = re.findall(pattern, sections[2])
        if len(columns) != 6 or columns != [x[1] for x in caps]:
            raise ValueError(key)
        yield f'<tr><th><a href="?species={key}#experimental-capabilities"><em>L. {key}</em></a></th>'
        for yes, _, status in caps:
            yield '<td class="positive">Yes</td>' if yes else f'<td>{status}</td>'
        count = sections[7].count('<article class="pipeline-candidate">')
        yield f'<td><a href="?species={key}#development-pipeline">{count}</a></td></tr>'
    yield '</tbody></table></div>'


def relocate(match):
    attr, url = match.groups()
    if url.startswith('../'):
        url = url[3:]
    elif url.startswith('leishmania-') and url.endswith('.html'):
        url = '?species=' + url[11:-5]
    elif not url.startswith(('#', '/', '?')) and ':' not in url:
        url = 'organisms/' + url
    return f'{attr}="{url}"'


def build(root):
    docs = root / 'docs'
    pages = {}
    originals = {}
    for path in sorted((docs / 'organisms').glob('leishmania-*.html')):
        key = path.stem.split('-', 1)[1]
        html = re.sub(r'<!-- genus -->.*?<!-- /genus -->', '', path.read_text(), flags=re.S)
        originals[key] = path, html
        sections = re.findall(r'<section\b.*?</section>', html, re.S)
        if len(sections) != 10:
            raise ValueError(path)
        caps, assays = sections[2].split('<div class="experimental-assays" id="organism-assays">')
        sections[2] = caps + '</section>'
        sections.append('<section>' + assays.removesuffix('</section>').removesuffix('</div>') + '</section>')
        pages[key] = sections
    source = originals['donovani'][1]
    header = source.split('<div class="profile-header">')[0].replace('Leishmania donovani |', 'Leishmania |')
    out = [header.replace('</head>', STYLE + '</head>'),
           '<div class="profile-header"><span class="eyebrow">Leishmaniasis · WHO NTD</span>'
           '<h1><em>Leishmania</em></h1><strong id="scope">All species</strong>'
           '<div class="filters"><a data-key="" href="?all">All species</a>']
    for key in pages:
        out.append(f'<a data-key="{key}" href="?species={key}"><em>L. {key}</em></a>')
    out.append('</div><p>Species labels show where the Atlas records evidence. A single label does not imply biological exclusivity.</p></div>'
               '<section class="card"><h2>Species comparison</h2><p>Yes indicates a catalogued demonstration. '
               'Select a species for supporting studies or an agent count for its pipeline.</p>')
    out.extend(matrix(pages))
    out.append('</section>')
    for key, sections in pages.items():
        out.append(f'<template id="tree-{key}">{sections[0]}</template>')
    out.append('<noscript>Use the individual organism pages for interactive trees.</noscript>')
    for i in (1, 2, 10, 3, 4, 5, 6, 7, 8, 9):
        example = pages['donovani'][i]
        ident = 'organism-assays' if i == 10 else re.search(r'id="([^"]+)"', example)[1]
        title = re.search(r'<h[23][^>]*>(.*?)</h[23]>', example)[1]
        css = re.search(r'class="([^"]*)"', example.split('>')[0])
        classes = css[1] if css else 'card experimental-assays'
        out.append(f'<section class="{classes} joined" id="{ident}"><h2>{title}</h2>')
        if i == 7:
            out.extend(pipeline(pages))
        else:
            if i == 6:
                out.append('<span id="clinical-literature"></span>')
            for block, keys in group((k, v[i]) for k, v in pages.items()):
                body = re.sub(r'^.*?</h[23]>', '', block, count=1, flags=re.S).removesuffix('</section>')
                body = body.replace(' id="clinical-literature"', '')
                out.append(f'<details data-members="{" ".join(keys)}"><summary>{labels(keys)}</summary>{body}</details>')
        out.append('</section>')
    out.extend(['</main>', SCRIPT, source[source.rindex('<script>'):]])
    result = re.sub(r'(href|src)="([^"]+)"', relocate, ''.join(out))
    (docs / 'leishmania.html').write_text(result)
    for key, (path, html) in originals.items():
        redirect = (f'<!-- genus --><script>location.replace("../leishmania.html?species={key}"+location.hash)</script><!-- /genus -->')
        path.write_text(html.replace('</head>', redirect + '</head>'))


if __name__ == '__main__':
    build(Path(__file__).resolve().parents[1])
