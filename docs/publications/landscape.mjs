import {createClassifier, rankAuthors, version} from './landscape-model.mjs';

const get = id => document.getElementById(id);
const format = number => number.toLocaleString();
const fields = {
  year: row => [row.y], type: row => [row.k], organism: row => row.organisms,
  method: row => row.methods, objective: row => row.objectives, stage: row => row.stages,
  institution: row => row.affiliations || [], review: row => row.review,
};
const breakdownFields = {
  method: 'Method', objective: 'Objective', stage: 'Stage',
};
const escape = value => String(value ?? '').replace(/[&<>"']/g, character => ({
  '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
})[character]);
const doiLink = (doi, title) => '<a href="https://doi.org/' + encodeURIComponent(doi) + '">' + escape(title) + '</a>';
const counts = (rows, labels) => {
  const result = new Map();
  for (const row of rows) {
    for (const label of new Set(labels(row))) result.set(label, (result.get(label) || 0) + 1);
  }
  return [...result].sort((a, b) => b[1] - a[1] || String(a[0]).localeCompare(String(b[0])));
};
const table = (headings, rows, style = '') =>
  '<table class="' + style + '"><thead><tr>' +
  headings.map(title => '<th scope="col">' + escape(title) + '</th>').join('') +
  '</tr></thead><tbody>' + rows.join('') + '</tbody></table>';
const cells = values => '<tr>' + values.map(value => '<td>' + value + '</td>').join('') + '</tr>';
const load = async filename => {
  const response = await fetch(filename);
  if (!response.ok) throw new Error('Could not load ' + filename);
  return response.json();
};
async function loadOpenAlex() {
  const response = await fetch('landscape-openalex.json.gz');
  if (response.status === 404) return null;
  if (!response.ok) throw new Error('Could not load OpenAlex snapshot');
  const bytes = await response.arrayBuffer();
  const signature = new Uint8Array(bytes, 0, 2);
  if (signature[0] !== 31 || signature[1] !== 139) {
    return JSON.parse(new TextDecoder().decode(bytes));
  }
  const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
  return new Response(stream).json();
}
const pageSize = 30;
let page = 0;
let matching = [];

function renderArticles() {
  const first = page * pageSize;
  const items = matching.slice(first, first + pageSize);
  get('article-page').textContent = items.length
    ? 'Showing ' + format(first + 1) + '–' + format(first + items.length) + ' of ' + format(matching.length)
    : 'No matching publications.';
  get('articles').innerHTML = table(['Year', 'Article', 'Organisms', 'Methods / objectives / stages', 'Review flags'],
    items.map(row => cells([
      escape(row.y), doiLink(row.d, row.t) + (row.x ? '<details><summary>Abstract excerpt</summary>' +
        escape(row.x) + '</details>' : ''), escape(row.organisms.join('; ')),
      escape([...row.methods, ...row.objectives, ...row.stages].join('; ')), escape(row.review.join('; ')),
    ])));
  get('prev').disabled = page === 0;
  get('next').disabled = first + pageSize >= matching.length;
  get('download').disabled = matching.length === 0;
}

function renderHeatmap(organismPages) {
  const years = [...new Set(matching.map(row => row.y).filter(Boolean))].sort((a, b) => a - b);
  const byYear = new Map(years.map(year => [year, new Map()]));
  for (const row of matching) {
    const bucket = byYear.get(row.y);
    if (!bucket) continue;
    for (const name of row.organisms) bucket.set(name, (bucket.get(name) || 0) + 1);
  }
  const peak = Math.max(1, ...[...byYear.values()].flatMap(bucket => [...bucket.values()]));
  const rows = counts(matching, fields.organism).map(([name]) => {
    const href = organismPages[name];
    const heading = href ? '<a href="' + escape(href) + '">' + escape(name) + '</a>' : escape(name);
    return '<tr' + (href ? ' data-href="' + escape(href) + '"' : '') + '><th scope="row">' + heading + '</th>' +
      years.map(year => {
        const count = byYear.get(year).get(name) || 0;
        const light = 100 - 25 * Math.sqrt(count / peak);
        return '<td style="background:hsl(153 38% ' + light + '%)">' + format(count) + '</td>';
      }).join('') + '</tr>';
  });
  get('heat').innerHTML = rows.length ? table(['Organism or group', ...years], rows, 'heat') : 'No organism labels in this selection.';
}

function renderOverview() {
  const metrics = [
    ['Organism labeled', row => row.organisms.length],
    ['Descriptive research', row => row.objectives.some(label => label.startsWith('Descriptive '))],
    ['Mechanistic discovery', row => row.objectives.includes('Mechanistic discovery')],
    ['Experimental screening', row => row.methods.includes('Experimental screening')],
    ['Therapeutic development or evaluation', row => row.objectives.includes('Therapeutic development or evaluation')],
    ['Clinical trial signal', row => row.methods.includes('Clinical trial')],
  ];
  get('research-overview').innerHTML = metrics.map(([label, matches]) =>
    '<div><dt>' + escape(label) + '</dt><dd>' + format(matching.filter(matches).length) + '</dd></div>').join('');
}

function renderBreakdown() {
  const rows = Object.entries(breakdownFields).flatMap(([key, label]) =>
    counts(matching, fields[key]).map(([value, count]) => cells([
      label, '<button data-filter="' + key + '" value="' + escape(value) + '">' + escape(value) + '</button>', format(count),
    ])));
  get('breakdown').innerHTML = rows.length ? table(['Dimension', 'Label', 'DOIs'], rows) : 'No research labels in this selection.';
}

function renderAuthors(records) {
  const {byline, identified} = rankAuthors(records);
  const candidates = byline.slice(0, 25);
  const byDoi = new Map(records.map(row => [row.d, row]));
  const verifiedOccurrences = records.filter(row => row.orcids?.some(Boolean)).length;
  get('identity').textContent = identified.length
    ? format(identified.length) + ' distinct valid ORCIDs occur in ' + format(verifiedOccurrences) +
      ' articles. A corpus-wide researcher ranking remains pending identity review.'
    : 'The publisher export has zero usable ORCIDs. The OpenAlex ranking uses separately sourced identities when available.';
  get('authors').innerHTML = table(['Audit order', 'Byline', 'Distinct DOIs', 'Observed years'], candidates.map((person, index) => {
    const years = [...person.years].sort((a, b) => a - b);
    return cells([index + 1, '<button data-index="' + index + '">' + escape([...person.names].join(' / ')) + '</button>',
      format(person.dois.size), escape(years.length ? years[0] + '–' + years.at(-1) : 'Unknown')]);
  }));
  get('authors').addEventListener('click', event => {
    const button = event.target.closest('button[data-index]');
    if (!button) return;
    const person = candidates[Number(button.dataset.index)];
    get('author-detail').innerHTML = '<h3>' + escape([...person.names].join(' / ')) +
      ' · Journal bibliography for review</h3><ul>' + [...person.dois].map(doi => {
        const row = byDoi.get(doi);
        return '<li>' + escape(row.y) + ' · ' + doiLink(doi, row.t) + '</li>';
      }).join('') + '</ul>';
  });
}

const doiPrefix = '10.1371/journal.pntd.';

function renderResolvedAuthors(data, records) {
  if (!data?.top?.length) return;
  const byDoi = new Map(records.map(row => [row.d, row]));
  get('resolved').hidden = false;
  get('resolved-coverage').textContent = 'OpenAlex matched ' + format(data.matched_dois) + ' of ' +
    format(data.publisher_dois) + ' census DOIs in the ' + data.as_of.slice(0, 10) +
    ' snapshot. Counts include ties at rank 25 and use distinct journal DOIs per OpenAlex author ID. Identity assignments are provisional.';
  let previous = 0;
  let rank = 0;
  get('resolved-authors').innerHTML = table(['Rank', 'Researcher', 'Distinct DOIs', 'Identity links'],
    data.top.map((author, index) => {
      if (author.dois.length !== previous) rank = index + 1;
      previous = author.dois.length;
      const orcids = author.orcids.filter(value => /^\d{4}-\d{4}-\d{4}-\d{3}[\dX]$/.test(value));
      const profile = /^A[1-9]\d*$/.test(author.id)
        ? '<a href="../researchers/oa-' + author.id.toLowerCase() + '.html">' + escape(author.name) + '</a>'
        : escape(author.name);
      return cells([rank, profile + ' <button data-index="' + index + '" aria-label="Journal bibliography for ' +
        escape(author.name) + '">Bibliography</button>',
        format(author.dois.length), '<a href="https://openalex.org/' + encodeURIComponent(author.id) +
        '">OpenAlex</a>' + orcids.map(orcid => ' · <a href="https://orcid.org/' + orcid + '">ORCID</a>').join('')]);
    }));
  get('resolved-authors').addEventListener('click', event => {
    const button = event.target.closest('button[data-index]');
    if (!button) return;
    const author = data.top[Number(button.dataset.index)];
    const bibliography = author.dois.map(suffix => byDoi.get(doiPrefix + suffix)).filter(Boolean)
      .sort((first, second) => second.y - first.y);
    const timeline = counts(bibliography, fields.year).sort((a, b) => a[0] - b[0]);
    get('resolved-detail').innerHTML = '<h3>' + escape(author.name) + ' · Journal publication history</h3>' +
      '<p>' + timeline.map(([year, count]) => escape(year) + ' (' + format(count) + ')').join(' · ') + '</p>' +
      '<ul>' + bibliography.map(row => '<li>' + escape(row.y) + ' · ' + doiLink(row.d, row.t) + '</li>').join('') + '</ul>';
  });
}

function download() {
  const quote = value => {
    let text = String(value ?? '');
    if (/^[\s]*[=+@-]|^[\t\r\n]/.test(text)) text = "'" + text;
    return '"' + text.replaceAll('"', '""') + '"';
  };
  const header = ['doi', 'title', 'year', 'publisher_type', 'organisms', 'methods', 'objectives', 'stages', 'review_flags', 'affiliations', 'rule_version'];
  const lines = [header, ...matching.map(row => [
    row.d, row.t, row.y, row.k, ...[row.organisms, row.methods, row.objectives, row.stages, row.review, fields.institution(row)]
      .map(labels => labels.join('; ')), version,
  ])];
  const url = URL.createObjectURL(new Blob([lines.map(line => line.map(quote).join(',')).join('\r\n')], {type: 'text/csv;charset=utf-8'}));
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = 'plos-ntd-landscape.csv';
  anchor.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

async function main() {
  const [data, organismPages, openAlex] = await Promise.all([
    load('corpus-index.json'), load('landscape-taxa.json'), loadOpenAlex().catch(error => {
      get('enrichment-error').textContent = error.message + '. Publisher metadata remains available.';
      return null;
    }),
  ]);
  const classify = createClassifier(Object.keys(organismPages));
  const records = data.records.map(row => {
    const indices = openAlex?.doi_institutions[row.d.slice(doiPrefix.length)] || [];
    const institutions = indices.map(index => {
      const [id, name] = openAlex.institutions[index];
      return name + ' (' + id + ')';
    });
    return {...row, ...classify(row), affiliations: institutions.length ? institutions : row.affiliations};
  });
  const affiliationCount = records.filter(row => fields.institution(row).length).length;
  get('load').textContent = format(records.length) + ' journal records · classification rules v' + version;
  get('coverage').textContent = format(affiliationCount) + ' records have institution or affiliation data.' +
    (openAlex ? ' OpenAlex institution IDs are supplemented by available publisher affiliation text.' :
      affiliationCount ? ' The filter uses publisher affiliation strings.' :
        ' The metadata snapshot contains no affiliations.');
  for (const [id, labels] of Object.entries(fields)) {
    const menu = get(id);
    menu.add(new Option('All', ''));
    const values = counts(records, labels).map(([label]) => label).filter(Boolean);
    values.sort((a, b) => id === 'year' ? b - a : String(a).localeCompare(String(b)));
    for (const value of values) menu.add(new Option(value, value));
    menu.disabled = values.length === 0;
    menu.addEventListener('change', render);
  }
  get('heat').addEventListener('click', event => {
    const row = event.target.closest('tr[data-href]');
    if (row && !event.target.closest('a') && !window.getSelection()?.toString()) window.location.href = row.dataset.href;
  });
  get('breakdown').addEventListener('click', event => {
    const button = event.target.closest('button[data-filter]');
    if (button) {
      get(button.dataset.filter).value = button.value;
      render();
    }
  });
  get('prev').onclick = () => { page--; renderArticles(); };
  get('next').onclick = () => { page++; renderArticles(); };
  get('download').onclick = download;
  function render() {
    const active = Object.entries(fields).filter(([id]) => get(id).value);
    matching = records.filter(row => active.every(([id, labels]) =>
      labels(row).some(label => String(label) === get(id).value)));
    page = 0;
    get('summary').textContent = format(matching.length) + ' matching DOIs · ' +
      format(matching.filter(row => row.review.length).length) + ' flagged for review';
    renderOverview();
    renderHeatmap(organismPages);
    renderBreakdown();
    renderArticles();
  }
  renderAuthors(records);
  renderResolvedAuthors(openAlex, records);
  render();
  get('dashboard').hidden = false;
}
main().catch(error => { get('load').textContent = 'Research landscape unavailable. ' + error.message; });
