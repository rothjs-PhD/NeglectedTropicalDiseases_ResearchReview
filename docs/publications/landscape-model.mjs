// Rules label explicit signals in the title and abstract. Labels may overlap.
export const version = '1.0';
const abbreviations = new Map([
  ['S. mansoni', 'Schistosoma mansoni'], ['S. haematobium', 'Schistosoma haematobium'],
  ['T. cruzi', 'Trypanosoma cruzi'], ['O. volvulus', 'Onchocerca volvulus'],
  ['M. ulcerans', 'Mycobacterium ulcerans'], ['L. donovani', 'Leishmania donovani'],
]);
const extraTaxa = [
  'Aedes aegypti', 'Aedes albopictus', 'Bartonella bacilliformis', 'Calodium hepaticum',
  'Leishmania braziliensis', 'Leishmania mexicana', 'Leishmania tropica',
  'Schistosoma japonicum', 'Schistosoma mekongi', 'Fasciola gigantica', 'Shigella',
];
const organismRules = {
  'Leishmania (species unspecified)': /leishmani(?:a\b|asis\b)/i,
  'Schistosoma (species unspecified)': /schistosom(?:a\b|iasis\b)/i,
  'Leptospira (species unspecified)': /leptospir(?:a\b|osis\b)/i,
  'Filarial parasites (species unspecified)': /lymphatic filariasis/i,
  'Soil-transmitted helminths (group)': /soil[- ]transmitted helminths?/i,
  'Trypanosoma cruzi': /chagas(?:['’]s?)? disease|american trypanosomiasis/i,
  'Onchocerca volvulus': /onchocerciasis|river blindness/i,
  'Mycobacterium ulcerans': /buruli ulcer/i,
  'Mycobacterium leprae': /\bleprosy\b|hansen['’]s disease/i,
  'Dengue virus': /\bdengue\b/i,
  'Chikungunya virus': /\bchikungunya\b/i,
  'Rabies lyssavirus': /\brabies\b/i,
};
const methods = {
  'Experimental screening': /\b(?:high[- ]throughput|phenotypic|compound|drug repurposing|chemical library|genome[- ]wide|genetic|CRISPR|RNAi) screen(?:s|ed|ing)?\b|screened (?:a|the|\d[\d,]*) (?:[^.]{0,40} )?(?:compounds|chemical library)/i,
  'Diagnostic or population screening': /\b(?:serologic(?:al)?|mass|population|newborn|blood donor|diagnostic) screening\b|screening for (?:infection|disease)/i,
  'Clinical trial': /\b(?:randomi[sz]ed (?:controlled |clinical )?trial|(?:randomi[sz]ed, )?double[- ]blind[^.]{0,50}trial|phase (?:[1234]|i{1,3}|iv)[ab]? clinical trial)\b/i,
  'Observational study': /\b(?:cross[- ]sectional|case[- ]control|cohort study|longitudinal study|case series|case report)\b/i,
  'Sequencing or genotyping': /\b(?:sequenc(?:ing|ed)|genotyping|whole[- ]genome comparison|multi[- ]locus sequence|transcriptomics|RNA[- ]seq)\b/i,
  'Modeling': /\b(?:mathematical model|spatiotemporal model|predictive model|transmission model|bayesian model)\w*/i,
  'Laboratory assay': /\b(?:ELISA|PCR|lateral flow assay|neutralization assay|in vitro|cell[- ]based assay)\b/i,
  'Evidence synthesis': /\b(?:systematic review|meta[- ]analysis|scoping review)\b/i,
};
const objectives = {
  'Descriptive epidemiology': /\b(?:prevalence|incidence|disease burden|seroprevalence|risk factors?|household clustering)\b/i,
  'Descriptive molecular research': /\b(?:genetic diversity|genotype distribution|phylogenet\w+|genome update|whole[- ]genome comparisons?|diverse lineages)\b/i,
  'Mechanistic discovery': /\b(?:mechanism(?:s)? of|genetic determinants?|essential genes?|host[- ]pathogen interactions?|virulence factors?|pathogenesis)\b/i,
  'Diagnostics': /\b(?:diagnostic|diagnos(?:is|tic) and surveillance|test sensitivity|lateral flow assay)\w*/i,
  'Transmission or surveillance': /\b(?:transmission|surveillance|vector competence|host competence)\b/i,
  'Therapeutic development or evaluation': /\b(?:drug discovery|drug development|new treatment|antiparasitic activity|drug repurposing|therapeutic target|treatment efficacy|drug efficacy|efficacy of (?:treatment|moxidectin|ivermectin|albendazole)|assessment of efficacy and quality)\b/i,
  'Vaccine development or evaluation': /\b(?:vaccine candidate|vaccine development|vaccine efficacy|vaccine approval|vaccine trial|vaccine protection)\b/i,
  'Implementation or control': /\b(?:mass drug administration|vector control|elimination program|implementation research|health policy|peer support)\b/i,
};
const stages = {
  'Target identification or validation': /\b(?:target validation|validated drug target|therapeutic target|drug target identification)\b/i,
  'Hit discovery': /\b(?:hit discovery|compound screen|chemical library screen|screen(?:ed|ing) (?:a |the )?(?:library of |\d[\d,]* )?compounds)\b/i,
  'Lead optimization': /\b(?:lead optimi[sz]ation|hit[- ]to[- ]lead|structure[- ]activity relationship)\b/i,
  'Preclinical evaluation': /\b(?:preclinical (?:development|evaluation|efficacy|testing)|(?:efficacy|activity) in (?:a |an )?(?:mouse|murine|hamster|animal) model)\b/i,
  'Phase I': /\bphase[ -](?:i|1)[ab]?\b/i,
  'Phase II': /\bphase[ -](?:ii|2)[ab]?\b/i,
  'Phase III': /\bphase[ -](?:iii|3)[ab]?\b/i,
  'Phase IV': /\bphase[ -](?:iv|4)[ab]?\b/i,
};
const excluded = new Set(['Correction', 'Retraction', 'Expression of Concern', 'Editorial Note']);
const escapePattern = value => value.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
const hits = (rules, text) => Object.entries(rules).filter(([, rule]) => rule.test(text)).map(([label]) => label);

export function createClassifier(atlasTaxa) {
  const names = [...new Set([...atlasTaxa.filter(name => name !== 'Homo sapiens'), ...extraTaxa])];
  const taxonPatterns = names.map(name => {
    const synonyms = [...abbreviations].filter(([, taxon]) => taxon === name).map(([alias]) => alias);
    return [name, new RegExp('\\b(?:' + [name, ...synonyms].map(escapePattern).join('|') + ')\\b', 'i')];
  });
  return article => {
    const text = [article.t, article.x].join('\n');
    const notice = excluded.has(article.k);
    const named = notice ? [] : taxonPatterns.filter(([, pattern]) => pattern.test(text)).map(([name]) => name);
    const genera = new Set(named.map(name => name.split(' ')[0]));
    const organisms = notice ? [] : [...new Set([
      ...named, ...hits(organismRules, text).filter(name =>
        !name.endsWith(' (species unspecified)') || !genera.has(name.split(' ')[0])),
    ])];
    const method = notice ? [] : hits(methods, text);
    const objective = notice ? [] : hits(objectives, text);
    const stage = notice ? [] : hits(stages, text).filter(label =>
      !label.startsWith('Phase') || method.includes('Clinical trial') ||
        /clinical trial|treatment|vaccine|patients/i.test(text));
    if (stage.some(label => label.startsWith('Phase')) && !method.includes('Clinical trial') &&
        /\btrial\b/i.test(text)) method.push('Clinical trial');
    const review = [];
    if (!notice && !article.x) review.push('Abstract unavailable');
    if (!notice && article.x?.length === 1200 && !article.abstractComplete) review.push('Abstract may be truncated');
    if (!notice && !organisms.length) review.push('Organism unresolved');
    if (!notice && !method.length && !objective.length) review.push('Research classification unresolved');
    if (!notice && (stage.length || method.includes('Experimental screening'))) review.push('Confirm study role or development stage');
    return {organisms, methods: method, objectives: objective, stages: stage, review};
  };
}

export function rankAuthors(records) {
  const byline = new Map();
  const identified = new Map();
  const add = (index, key, name, article) => {
    if (!index.has(key)) index.set(key, {key, names: new Set(), dois: new Set(), years: new Set()});
    const person = index.get(key);
    person.names.add(name);
    person.dois.add(article.d);
    if (article.y) person.years.add(article.y);
  };
  for (const article of records) {
    article.a.forEach((name, position) => {
      const key = name.normalize('NFC').trim().replace(/\s+/g, ' ').toLowerCase();
      if (!key) return;
      add(byline, key, name, article);
      const orcid = article.orcids?.[position];
      if (orcid && validOrcid(orcid)) add(identified, orcid, name, article);
    });
  }
  function sorted(index) {
    return [...index.values()].sort((a, b) => b.dois.size - a.dois.size || a.key.localeCompare(b.key));
  }
  return {byline: sorted(byline), identified: sorted(identified)};
}

function validOrcid(orcid) {
  if (!/^\d{4}-\d{4}-\d{4}-\d{3}[\dX]$/.test(orcid)) return false;
  const digits = orcid.replaceAll('-', '');
  let total = 0;
  for (const digit of digits.slice(0, 15)) total = (total + Number(digit)) * 2;
  const check = (12 - total % 11) % 11;
  return digits.at(-1) === (check === 10 ? 'X' : String(check));
}
