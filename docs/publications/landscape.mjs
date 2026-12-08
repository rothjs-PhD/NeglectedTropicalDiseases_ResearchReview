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
    : 'The current export has zero usable ORCIDs. A disambiguated researcher ranking is pending identity evidence.';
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

function download() {
  const quote = value => {
    let text = String(value ?? '');
    if (/^[\s]*[=+@-]|^[\t\r\n]/.test(text)) text = "'" + text;
    return '"' + text.replaceAll('"', '""') + '"';
  };
  const header = ['doi', 'title', 'year', 'publisher_type', 'organisms', 'methods', 'objectives', 'stages', 'review_flags', 'rule_version'];
  const lines = [header, ...matching.map(row => [
    row.d, row.t, row.y, row.k, ...[row.organisms, row.methods, row.objectives, row.stages, row.review]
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
  const [data, organismPages] = await Promise.all([load('corpus-index.json'), load('landscape-taxa.json')]);
  const classify = createClassifier(Object.keys(organismPages));
  const records = data.records.map(row => ({...row, ...classify(row)}));
  const affiliationCount = records.filter(row => fields.institution(row).length).length;
  get('load').textContent = format(records.length) + ' journal records · classification rules v' + version;
  get('coverage').textContent = format(affiliationCount) + ' records carry publisher affiliation text.' +
    (affiliationCount ? ' Institutional filtering uses source affiliation strings, which can contain name variants.' :
      ' The metadata snapshot contains no affiliation data to filter.');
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
    renderHeatmap(organismPages);
    renderBreakdown();
    renderArticles();
  }
  renderAuthors(records);
  render();
  get('dashboard').hidden = false;
}
main().catch(error => { get('load').textContent = 'Research landscape unavailable. ' + error.message; });
