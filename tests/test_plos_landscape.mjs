import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {gunzipSync} from 'node:zlib';
import {createClassifier, rankAuthors} from '../docs/publications/landscape-model.mjs';

const read = path => JSON.parse(readFileSync(new URL('../' + path, import.meta.url), 'utf8'));
const {records, status} = read('docs/publications/corpus-index.json');
const taxa = read('docs/publications/landscape-taxa.json');
const classify = createClassifier(Object.keys(taxa));
assert.equal(records.length, status.article_count);
assert.equal(new Set(records.map(row => row.d)).size, records.length);
const classified = new Map(records.map(row => [row.d, classify(row)]));
const lookup = id => classified.get('10.1371/journal.pntd.' + id);

// Independently annotated focal labels from the cached titles and abstracts.
// This pilot scores focal-label recall only. It does not score incidental mentions.
const pilot = [
  ['0013695', 'organisms', 'Crimean-Congo hemorrhagic fever virus'],
  ['0013695', 'objectives', 'Mechanistic discovery'],
  ['0004740', 'methods', 'Evidence synthesis'],
  ['0008161', 'organisms', 'Mycobacterium ulcerans'],
  ['0008161', 'methods', 'Evidence synthesis'],
  ['0003244', 'organisms', 'Trypanosoma brucei'],
  ['0014761', 'organisms', 'Mycobacterium leprae'],
  ['0014761', 'methods', 'Observational study'],
  ['0014761', 'objectives', 'Descriptive epidemiology'],
  ['0011663', 'organisms', 'Fasciola hepatica'],
  ['0011663', 'methods', 'Sequencing or genotyping'],
  ['0012505', 'organisms', 'Schistosoma haematobium'],
  ['0012505', 'objectives', 'Descriptive epidemiology'],
  ['0008037', 'objectives', 'Implementation or control'],
  ['0005312', 'organisms', 'Rabies lyssavirus'],
  ['0005312', 'methods', 'Modeling'],
  ['0009324', 'organisms', 'Yersinia pestis'],
  ['0009324', 'objectives', 'Mechanistic discovery'],
];
const misses = pilot.filter(([doi, field, label]) => !lookup(doi)?.[field].includes(label));
assert.ok(misses.length <= 6, JSON.stringify(misses));

// Targeted checks protect distinctions the small random pilot may miss.
assert.ok(lookup('0010079').methods.includes('Clinical trial'));
assert.ok(lookup('0004566').organisms.includes('Soil-transmitted helminths (group)'));
assert.ok(!lookup('0014610').methods.includes('Experimental screening'));
assert.ok(classify({t: 'A high-throughput compound screen', x: '', k: 'Research Article'})
  .methods.includes('Experimental screening'));
assert.ok(!classify({t: 'Correction: High-throughput compound screen', k: 'Correction'}).methods.length);
assert.ok(classify({t: '', x: '', k: 'Research Article'}).review.includes('Abstract unavailable'));

const authors = rankAuthors([
  {a: ['J. Doe', 'J. Doe'], orcids: ['0000-0002-1825-0097', null], d: 'first', y: 2007},
  {a: ['Jane Doe', 'J. Doe'], orcids: ['0000-0002-1825-0097', '0000-0002-1825-0098'], d: 'second', y: 2008},
]);
assert.equal(authors.identified.length, 1);
assert.equal(authors.identified[0].dois.size, 2);
assert.equal(authors.byline[0].dois.size, 2);

const totals = Object.fromEntries(['organisms', 'methods', 'objectives', 'stages', 'review'].map(field =>
  [field, [...classified.values()].filter(result => result[field].length).length]));
console.log(JSON.stringify({records: records.length, totals, pilotHits: pilot.length - misses.length,
  pilotLabels: pilot.length, misses}, null, 2));

const enrichment = JSON.parse(gunzipSync(readFileSync(
  new URL('../docs/publications/landscape-openalex.json.gz', import.meta.url))));
assert.ok(enrichment.matched_dois / enrichment.publisher_dois >= 0.95);
assert.equal(Object.keys(enrichment.doi_institutions).length, enrichment.matched_with_institution);
assert.ok(enrichment.matched_with_institution <= enrichment.matched_dois);
assert.ok(enrichment.top.length >= 25);
const cutoff = enrichment.top[24].dois.length;
for (const [index, author] of enrichment.top.entries()) {
  assert.match(author.id, /^A[1-9]\d*$/);
  assert.equal(author.dois.length, new Set(author.dois).size);
  assert.ok(author.dois.length >= cutoff);
  if (index) assert.ok(author.dois.length <= enrichment.top[index - 1].dois.length);
}
for (const ids of Object.values(enrichment.doi_institutions)) {
  assert.ok(ids.every(id => Number.isInteger(id) && id >= 0 && id < enrichment.institutions.length));
}
