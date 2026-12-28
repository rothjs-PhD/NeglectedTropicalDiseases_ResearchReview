"""Compose the genus view from the final source-linked organism profiles."""
from pathlib import Path
import re
from html import unescape
from atlas_pipeline_stages import STAGE_ORDER, pipeline_key

STYLE = """<style>
.joined summary{cursor:pointer;padding:12px 0;font-weight:600}
.joined>details{border-top:1px solid var(--edge)}
.joined .labels,.filters{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0}
.joined .labels{display:inline-flex;margin-left:10px}
.labels em,.filters a{padding:5px 9px;border-radius:6px;background:var(--soft);color:#363b41;font-size:14px}
.filters a[aria-current],.filters a:hover{background:#363b41;color:white}
.matrix{overflow:auto}.matrix table{width:100%;font-size:14px;border-collapse:collapse}
.matrix th,.matrix td{padding:9px;text-align:center;border-bottom:1px solid var(--edge)}
.matrix th:first-child{text-align:left;white-space:nowrap;position:sticky;left:0;background:white}
.matrix .positive{background:var(--soft);color:#363b41;font-weight:bold}
.joined [hidden]{display:none!important}
.joined article{margin-bottom:16px}
#clinical-literature,.agent[id],#development-pipeline{scroll-margin-top:155px}
</style>"""

SCRIPT = """<script>
const filterLinks=[...document.querySelectorAll('.filters a')];
const requested=new URLSearchParams(location.search).get('species');
const focusSpecies=filterLinks.some(a=>a.dataset.key===requested)?requested:'';
for(const a of filterLinks){
 if(a.dataset.key===focusSpecies)a.setAttribute('aria-current','page');
}
document.querySelector('#scope').textContent=focusSpecies?'Showing {initial}. '+focusSpecies:'Showing all species · Tree reference is {initial}. {reference}';
const tree=document.querySelector('#tree-'+(focusSpecies||'{reference}'));
tree.replaceWith(document.importNode(tree.content,true));
for(const el of document.querySelectorAll('[data-members]')){
 el.hidden=!!focusSpecies && !el.dataset.members.split(' ').includes(focusSpecies);
 if(el.tagName==='DETAILS'&&!el.hidden&&focusSpecies)el.open=true;
}
const chart=document.querySelector('.pipeline-count-chart');
const cols=[...chart.querySelectorAll('.pipeline-count-column')];
const stages=cols.map(c=>c.querySelector('.pipeline-stage').textContent);
const buckets=cols.map(()=>({active:[],failure:[],other:[]}));
const agents=Array.from(document.querySelectorAll('.agent:not([hidden])'),group=>{
 const visible=[...group.querySelectorAll('[data-stage]:not([hidden])')];
 const first=visible[0];
 const name=group.querySelector('summary').firstChild.textContent;
 const outcomes=new Set(visible.filter(x=>x.dataset.stage===first.dataset.stage)
   .map(x=>x.querySelector('[data-outcome]').dataset.outcome));
 const kind=outcomes.size===1?[...outcomes][0]:'other';
 const stage=first.dataset.stage;
 buckets[stages.indexOf(stage)][kind].push(name);
 const dates=visible.filter(x=>x.dataset.stage===stage).map(x=>
   x.textContent.match(/Latest documented progress · ([0-9]{4}) [(](report|event) year[)]/))
   .filter(Boolean).sort((a,b)=>Number(b[1])-Number(a[1])||a[2].localeCompare(b[2]));
 const year=dates.length?dates[0][1]+(dates[0][2]==='report'?'*':''):'—';
 return {group,rank:Number(first.dataset.rank),name,stage,kind,year};
});
const alpha=new Intl.Collator('en',{sensitivity:'base'});
agents.sort((a,b)=>a.rank-b.rank||alpha.compare(a.name,b.name));
for(const {group} of agents)group.parentElement.appendChild(group);
const scale=Math.max(1,...buckets.flatMap(b=>Object.values(b).map(items=>items.length)));
for(const section of chart.querySelectorAll('.therapy-group')){
 const kind=section.dataset.group;
 const label=section.querySelector('.therapy-heading').firstChild.textContent.slice(2).trim();
 section.querySelector('.therapy-list')?.remove();
 const list=document.createElement('ul');
 list.className='therapy-list';
 for(const agent of agents.filter(a=>a.kind===kind)){
  const li=document.createElement('li'),link=document.createElement('a');
  link.href='#'+agent.group.id;
  link.addEventListener('click',()=>{agent.group.open=true;});
  for(const [tag,value] of [['span',agent.name],['small',agent.stage],['strong',agent.year]]){
   const el=document.createElement(tag);
   el.textContent=value;
   if(tag==='strong')el.className='therapy-year';
   link.append(el);
  }
  li.append(link);
  list.append(li);
 }
 if(list.childElementCount)section.append(list);
 let total=0;
 cols.forEach((col,i)=>{
  const track=col.querySelector('.pipeline-count-track.'+kind);
  const names=buckets[i][kind];
  total+=names.length;
  track.querySelector('.pipeline-count-number').textContent=names.length||'';
  track.style.setProperty('--bar-height',100*names.length/scale+'%');
  track.title=stages[i]+' · '+label+' ('+names.length+') '+names.join(', ');
  track.setAttribute('aria-label',track.title);
  track.tabIndex=names.length?0:-1;
 });
 section.querySelector('b').textContent=total;
}
chart.querySelector('figcaption').textContent=agents.length+' distinct entries by highest documented stage';
if(!focusSpecies)chart.querySelector('.outcome-help').textContent='Each therapy shows the latest dated progress among species at its highest stage. * indicates a report year. A dash means the year is unverified. Select a species for its own dates and outcomes.';
chart.hidden=false;
function jump(){
 const hash=location.hash.slice(1);
 const target=document.getElementById(focusSpecies && hash.startsWith('therapy-')?focusSpecies+'-'+hash:hash);
 if(target){
  const agent=target.closest('.agent');
  if(agent)agent.open=true;
  target.scrollIntoView();
 }
}
window.addEventListener('hashchange',jump);
window.addEventListener('load',jump);
</script>"""


def labels(keys, initial):
    return '<span class="labels">' + ''.join(f'<em>{initial}. {k}</em>' for k in keys) + '</span>'


def group(items):
    result = {}
    for key, html in items:
        result.setdefault(html, []).append(key)
    return result.items()


def candidates(section):
    cards = re.findall(r'<article\b[^>]*class="pipeline-candidate"[^>]*>.*?</article>', section, re.S)
    expected = re.search(r'([0-9]+) distinct entries', section)
    if expected and len(cards) != int(expected[1]):
        raise ValueError("Genus pipeline card count differs from the species summary")
    return cards


def pipeline(pages, reference, initial):
    agents = {}
    for key, sections in pages.items():
        for article in candidates(sections[7]):
            name = re.search(r'<h3>(.*?) <span', article)[1]
            agents.setdefault(name, []).append((key, article))
    original = pages[reference][7]
    chart = re.search(r'<figure class="pipeline-count-chart">.*?</figure>', original, re.S)[0]
    yield chart.replace('<figure ', '<figure hidden ')
    yield ('<p>Each agent counts once at its furthest displayed milestone. Conflicting outcomes at that stage appear under Other. Select a species to separate them. Agents appear by descending stage, then alphabetically. Unspecified Phase II follows the named subphases. '
           'Expand an agent to compare indications, species evidence and individual stages. '
           'A program listing alone does not establish efficacy in each species.</p>')
    # Keep clinical reports without verified phases visible under species filters.
    for key, sections in pages.items():
        overview = re.search(r'<div class="moa-overview">.*?</div></div>',sections[7],re.S)
        if overview:
            yield f'<div data-members="{key}">{overview[0]}</div>'
        report = re.search(r'<h3>Additional human studies</h3>.*?</ul>', sections[7], re.S)
        if report:
            yield f'<div data-members="{key}">{labels([key], initial)}{report[0]}</div>'

    def stage_of(article):
        stage = re.search(r'Reported milestone: <strong>(.*?)</strong>', article)[1]
        return 'Phase II' if stage.startswith('Phase II (') else stage

    def agent_key(entry):
        name, items = entry
        return min(pipeline_key(stage_of(article), unescape(name)) for _, article in items)

    for number, (name, items) in enumerate(sorted(agents.items(), key=agent_key), 1):
        items.sort(key=lambda item: STAGE_ORDER[stage_of(item[1])])
        keys = [k for k, _ in items]
        yield f'<details class="agent" id="agent-{number}" data-members="{" ".join(keys)}"><summary>{name}{labels(keys, initial)}</summary>'
        for article, members in group(items):
            article = re.sub(r' id="therapy-([0-9]+)"', rf' id="{members[0]}-therapy-\1"', article)
            stage = stage_of(article)
            rank = STAGE_ORDER[stage]
            if stage == 'Phase II':
                stage = 'Phase II (unspecified)'
            if f'>{stage}</div>' not in chart:
                raise ValueError(stage)
            yield f'<div data-members="{" ".join(members)}" data-stage="{stage}" data-rank="{rank}">{labels(members, initial)}{article}</div>'
        yield '</details>'


def matrix(pages, reference, initial):
    yield '<div class="matrix"><table><thead><tr><th>Species</th>'
    pattern = r'<div class="cap( yes)?"><strong>(.*?)</strong><small>(.*?)</small>'
    columns = [x[1] for x in re.findall(pattern, pages[reference][2])]
    for name in columns:
        yield f'<th>{name}</th>'
    yield '<th>Agents</th></tr></thead><tbody>'
    for key, sections in pages.items():
        caps = re.findall(pattern, sections[2])
        if len(columns) != 6 or columns != [x[1] for x in caps]:
            raise ValueError(key)
        yield f'<tr><th><a href="?species={key}#experimental-capabilities"><em>{initial}. {key}</em></a></th>'
        for yes, _, status in caps:
            yield '<td class="positive">Yes</td>' if yes else f'<td>{status}</td>'
        count = len(candidates(sections[7]))
        yield f'<td><a href="?species={key}#development-pipeline">{count}</a></td></tr>'
    yield '</tbody></table></div>'


def relocate(match, slug):
    attr, url = match.groups()
    if url.startswith('../'):
        url = url[3:]
    elif url.startswith(slug + '-') and url.endswith('.html'):
        url = '?species=' + url[len(slug)+1:-5]
    elif not url.startswith(('#', '/', '?')) and ':' not in url:
        url = 'organisms/' + url
    return f'{attr}="{url}"'


def build(root):
    for genus, reference, heading in (
        ("Leishmania", "donovani", "Leishmaniasis · WHO NTD"),
        ("Cryptosporidium", "parvum", "Cryptosporidiosis · Candidate / context"),
        ("Schistosoma", "mansoni", "Schistosomiasis · WHO NTD"),
    ):
        build_genus(root, genus, reference, heading)


def build_genus(root, genus, reference, heading):
    slug, initial = genus.lower(), genus[0]
    script = SCRIPT.replace("{reference}", reference).replace("{initial}", initial)
    docs = root / 'docs'
    pages = {}
    originals = {}
    for path in sorted((docs / 'organisms').glob(f'{slug}-*.html')):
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
    source = originals[reference][1]
    header = source.split('<div class="profile-header">')[0].replace(f'{genus} {reference} |', f'{genus} |')
    out = [header.replace('</head>', STYLE + '</head>'),
           f'<div class="profile-header"><span class="eyebrow">{heading}</span>'
           f'<h1><em>{genus}</em></h1><strong id="scope">All species</strong>'
           '<div class="filters"><a data-key="" href="?all">All species</a>']
    for key in pages:
        out.append(f'<a data-key="{key}" href="?species={key}"><em>{initial}. {key}</em></a>')
    out.append('</div><p>Species labels show where the Atlas records evidence. A single label does not imply biological exclusivity.</p></div>'
               '<section class="card"><h2>Species comparison</h2><p>Yes indicates a catalogued demonstration. '
               'Select a species for supporting studies or an agent count for its pipeline.</p>')
    out.extend(matrix(pages, reference, initial))
    out.append('</section>')
    for key, sections in pages.items():
        out.append(f'<template id="tree-{key}">{sections[0]}</template>')
    out.append('<noscript>Use the individual organism pages for interactive trees.</noscript>')
    for i in (1, 2, 10, 3, 4, 5, 6, 7, 8, 9):
        example = pages[reference][i]
        ident = 'organism-assays' if i == 10 else re.search(r'id="([^"]+)"', example)[1]
        title = re.search(r'<h[23][^>]*>(.*?)</h[23]>', example)[1]
        css = re.search(r'class="([^"]*)"', example.split('>')[0])
        classes = css[1] if css else 'card experimental-assays'
        out.append(f'<section class="{classes} joined" id="{ident}"><h2>{title}</h2>')
        if i == 7:
            out.extend(pipeline(pages, reference, initial))
        else:
            if i == 6:
                out.append('<span id="clinical-literature"></span>')
            for block, keys in group((k, v[i]) for k, v in pages.items()):
                body = re.sub(r'^.*?</h[23]>', '', block, count=1, flags=re.S).removesuffix('</section>')
                body = body.replace(' id="clinical-literature"', '')
                out.append(f'<details data-members="{" ".join(keys)}"><summary>{labels(keys, initial)}</summary>{body}</details>')
        out.append('</section>')
    out.extend(['</main>', script, source[source.rindex('<script>'):]])
    result = re.sub(r'(href|src)="([^"]+)"', lambda m: relocate(m, slug), ''.join(out))
    (docs / f'{slug}.html').write_text(result)
    for key, (path, html) in originals.items():
        # Heatmap links must work without a redirect or client-side chart reconstruction.
        anchor = '<div class="profile-header">'
        links = [f'<a href="../{slug}.html?all">All species</a>']
        version = '?view=static-v2' if slug == 'cryptosporidium' else ''
        for species in pages:
            current = ' aria-current="page"' if key == species else ''
            links.append(f'<a href="{slug}-{species}.html{version}"{current}><em>{initial}. {species}</em></a>')
        count = html.count('class="pipeline-candidate"')
        links.append(f'<a href="#development-pipeline">Drug pipeline ({count}) ↓</a>')
        nav = (f'<!-- genus --><nav class="filters" aria-label="{genus} species">'
               + ''.join(links) + '</nav><!-- /genus -->')
        style = ('<!-- genus --><style>.filters{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0}'
                 '.filters a{padding:5px 9px;border-radius:6px;background:var(--soft);font-size:14px}'
                 '.filters a[aria-current],.filters a:hover{background:#363b41;color:white}'
                 '</style><!-- /genus -->')
        if anchor not in html or '<figure class="pipeline-count-chart">' not in html:
            raise ValueError(f'Missing static species pipeline in {path}')
        html = html.replace('</head>', style + '</head>', 1)
        html = html.replace(anchor, anchor + nav, 1)
        path.write_text(html)


if __name__ == '__main__':
    build(Path(__file__).resolve().parents[1])
