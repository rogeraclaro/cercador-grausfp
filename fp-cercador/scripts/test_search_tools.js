// Eines del cercador per nom (Pla 087). Executar: node --test scripts/test_search_tools.js
const test = require('node:test');
const assert = require('node:assert');
const { stateFromParams, paramsFromState, buildVocabulary, boundedDistance, suggest, normalize, csvText } =
  require('../frontend/search-tools.js');

const FAMILIES = ['Sanidad', 'Administración y Gestión', 'Fabricación Mecánica'];
const DEFAULTS = { search: '', filterGrado: '', filterFamilia: '', filterNivel: '', filterOld: 'all',
                   filterFavs: false, sortCol: '', sortDir: 0, currentPage: 1 };
const query = pairs => new URLSearchParams(pairs).toString();
const parse = text => stateFromParams(new URLSearchParams(text), FAMILIES);

test('els valors per defecte no s\'escriuen: una cerca buida deixa l\'adreça neta', () => {
  assert.deepStrictEqual(paramsFromState(DEFAULTS), []);
  assert.deepStrictEqual(paramsFromState({ ...DEFAULTS, search: '   ', sortCol: 'grado', sortDir: 0 }), []);
  assert.deepStrictEqual(parse(''), {});
});

test('anada i tornada de tots els camps', () => {
  const state = { search: 'gestión administrativa', filterGrado: 'D', filterFamilia: 'Administración y Gestión',
                  filterNivel: '2', filterOld: 'hide', filterFavs: true, sortCol: 'familia', sortDir: -1, currentPage: 3 };
  const text = query(paramsFromState(state));
  assert.strictEqual(text, 'q=gesti%C3%B3n+administrativa&grado=D&familia=Administraci%C3%B3n+y+Gesti%C3%B3n' +
    '&nivel=2&pla=hide&favs=1&ordre=familia&dir=desc&p=3');
  assert.deepStrictEqual(parse(text), state);
});

test('ordre ascendent no escriu dir, i es llegeix com a ascendent', () => {
  const pairs = paramsFromState({ ...DEFAULTS, sortCol: 'codigo', sortDir: 1 });
  assert.deepStrictEqual(pairs, [['ordre', 'codigo']]);
  assert.deepStrictEqual(parse(query(pairs)), { sortCol: 'codigo', sortDir: 1 });
});

test('els valors invàlids s\'ignoren en silenci', () => {
  assert.deepStrictEqual(parse('grado=F&nivel=4&familia=Inventada&pla=tot&favs=si&ordre=id&dir=desc&p=0'), {});
  assert.deepStrictEqual(parse('grado=d&nivel=2a&p=-3&p=1'), {});
  assert.deepStrictEqual(parse('grado=B&p=abc&q=%20%20'), { filterGrado: 'B' });
  assert.deepStrictEqual(parse('grado=SEPE'), { filterGrado: 'SEPE' });   // Pla 082
  assert.deepStrictEqual(parse('grado=sepe'), {});
  assert.deepStrictEqual(parse('p=1'), {});
  assert.deepStrictEqual(parse('p=7'), { currentPage: 7 });
});

test('pla 097: nivells 4, 5 i «none», modalitat i durada només a la pestanya SEPE', () => {
  const state = { ...DEFAULTS, filterGrado: 'SEPE', filterNivel: 'none', filterSepeMod: 'tele', filterSepeHores: 'h100' };
  const text = query(paramsFromState(state));
  assert.strictEqual(text, 'grado=SEPE&nivel=none&mod=tele&hores=h100');
  assert.deepStrictEqual(parse(text),
    { filterGrado: 'SEPE', filterNivel: 'none', filterSepeMod: 'tele', filterSepeHores: 'h100' });
  assert.deepStrictEqual(parse('grado=SEPE&nivel=5'), { filterGrado: 'SEPE', filterNivel: '5' });
  // Fora de la pestanya SEPE no valen
  assert.deepStrictEqual(parse('grado=D&nivel=4&mod=dist&hores=h30'), { filterGrado: 'D' });
  assert.deepStrictEqual(parse('nivel=none&mod=part'), {});
  assert.deepStrictEqual(paramsFromState({ ...DEFAULTS, filterGrado: 'D', filterSepeMod: 'dist' }), [['grado', 'D']]);
  // Valors inventats
  assert.deepStrictEqual(parse('grado=SEPE&nivel=6&mod=online&hores=h50'), { filterGrado: 'SEPE' });
});

test('pla 105: quatre opcions de modalitat i els valors antics es tradueixen', () => {
  for (const mod of ['tele', 'av', 'part', 'pres']) {
    const text = query(paramsFromState({ ...DEFAULTS, filterGrado: 'SEPE', filterSepeMod: mod }));
    assert.strictEqual(text, 'grado=SEPE&mod=' + mod);
    assert.deepStrictEqual(parse(text), { filterGrado: 'SEPE', filterSepeMod: mod });
  }
  // Enllaços d'abans del pla 105: «dist» (es pot fer a distància) = teleformació
  assert.deepStrictEqual(parse('grado=SEPE&mod=dist'), { filterGrado: 'SEPE', filterSepeMod: 'tele' });
  assert.deepStrictEqual(parse('grado=SEPE&mod=part'), { filterGrado: 'SEPE', filterSepeMod: 'part' });
  assert.deepStrictEqual(parse('grado=D&mod=av'), { filterGrado: 'D' });
  assert.deepStrictEqual(parse('grado=SEPE&mod=toString'), { filterGrado: 'SEPE' });
  assert.deepStrictEqual(parse('grado=SEPE&mod=AV'), { filterGrado: 'SEPE' });
});

test('pla 110: filtre de curs subvencionat obert (Fundae), només a la pestanya SEPE', () => {
  for (const fu of ['obert', 'linia']) {
    const text = query(paramsFromState({ ...DEFAULTS, filterGrado: 'SEPE', filterSepeFu: fu }));
    assert.strictEqual(text, 'grado=SEPE&fu=' + fu);
    assert.deepStrictEqual(parse(text), { filterGrado: 'SEPE', filterSepeFu: fu });
  }
  assert.deepStrictEqual(paramsFromState({ ...DEFAULTS, filterGrado: 'D', filterSepeFu: 'obert' }), [['grado', 'D']]);
  assert.deepStrictEqual(parse('grado=D&fu=obert'), { filterGrado: 'D' });
  assert.deepStrictEqual(parse('grado=SEPE&fu=toString'), { filterGrado: 'SEPE' });
});

test('q es retalla a 200 caràcters, també en escriure', () => {
  assert.strictEqual(parse('q=' + 'x'.repeat(500)).search.length, 200);
  assert.strictEqual(paramsFromState({ ...DEFAULTS, search: 'y'.repeat(500) })[0][1].length, 200);
});

test('paràmetres d\'altres funcions no molesten', () => {
  assert.deepStrictEqual(parse('mode=fpo&esp=ADGG0408&ref=UF0350&compara=a,b&q=soldadura'), { search: 'soldadura' });
});

// --- «Volies dir…» ---------------------------------------------------------

const NAMES = ['Soldadura con electrodo revestido', 'Soldadura oxigás', 'Técnico en Soldadura y Calderería',
  'Cuidados auxiliares de enfermería', 'Enfermería veterinaria', 'Gestión administrativa', 'Gestión de residuos',
  'Solador alicatador', 'Peluquería', 'Operaciones de fontanería'].map(normalize);
const VOCAB = buildVocabulary(NAMES);
const has = q => NAMES.some(n => n.includes(q));

test('vocabulari: paraules de 4 lletres o més amb el nombre de registres', () => {
  assert.strictEqual(VOCAB.get('soldadura'), 3);
  assert.strictEqual(VOCAB.get('gestion'), 2);
  assert.strictEqual(VOCAB.get('enfermeria'), 2);
  assert.ok(!VOCAB.has('con') && !VOCAB.has('de'));
  assert.strictEqual(buildVocabulary(['soldadura soldadura']).get('soldadura'), 1);   // un registre, un cop
});

test('distància d\'edició amb tall', () => {
  assert.strictEqual(boundedDistance('soldadra', 'soldadura', 2), 1);
  assert.strictEqual(boundedDistance('soldadura', 'soldadura', 2), 0);
  assert.strictEqual(boundedDistance('gestio', 'gestion', 1), 1);
  assert.strictEqual(boundedDistance('abcd', 'wxyz', 2), 3);            // passa del llindar: max + 1
  assert.strictEqual(boundedDistance('curt', 'moltmesllarg', 2), 3);
});

test('soldadra → soldadura', () => {
  assert.deepStrictEqual(suggest('soldadra', VOCAB), ['soldadura']);
  assert.deepStrictEqual(suggest('Soldadrá', VOCAB, { test: has }), ['soldadura']);
});

test('ordenats per distància i després per freqüència; màxim tres', () => {
  // «gestiox»: gestion a 1; gestiona, gestor i cestion a 2 (per freqüència); bastion queda fora (3)
  const vocab = new Map([['gestiona', 99], ['gestion', 1], ['cestion', 4], ['gestor', 9], ['bastion', 70]]);
  assert.deepStrictEqual(suggest('gestiox', vocab), ['gestion', 'gestiona', 'gestor']);
  assert.deepStrictEqual(suggest('gestiox', vocab, { limit: 1 }), ['gestion']);
});

test('paraules de 4 o 5 lletres només admeten una errada', () => {
  const vocab = new Map([['solar', 5], ['soldar', 3]]);
  assert.deepStrictEqual(suggest('zolar', vocab), ['solar']);
  assert.deepStrictEqual(suggest('zxlar', vocab), []);
});

test('una paraula que ja surt (sencera o com a tros) no es corregeix', () => {
  assert.deepStrictEqual(suggest('soldadura', VOCAB), []);
  assert.deepStrictEqual(suggest('solda', VOCAB), []);
});

test('consulta de diverses paraules: es corregeix només la que no surt enlloc', () => {
  assert.deepStrictEqual(suggest('gestion administrtiva', VOCAB, { test: has }), ['gestion administrativa']);
  // el suggeriment ha de donar resultats: «gestion veterinaria» no és cap denominació
  assert.deepStrictEqual(suggest('gestion veterinria', VOCAB, { test: has }), []);
  // dues paraules mal escrites: no s'endevina
  assert.deepStrictEqual(suggest('gestoin administrtiva', VOCAB), []);
});

test('un terme en català que ja es tradueix no rep suggeriments', () => {
  const translate = token => ({ infermeria: 'enfermeria' }[token] || null);
  assert.deepStrictEqual(suggest('infermeria', VOCAB, { translate }), []);
  assert.deepStrictEqual(suggest('infermeria', VOCAB), ['enfermeria']);      // sense traducció, sí
});

test('res de semblant, paraules curtes i consulta buida: cap suggeriment', () => {
  assert.deepStrictEqual(suggest('xyzwvq', VOCAB), []);
  assert.deepStrictEqual(suggest('sol', VOCAB), []);
  assert.deepStrictEqual(suggest('', VOCAB), []);
});

// Pla 102: CSV de les exportacions (mateix format que exportCSV(): ';', BOM, CRLF)
test('csvText: BOM, separador ; i salt de línia CRLF', () => {
  assert.strictEqual(csvText([['a', 'b;c'], ['x"y', null, 3]]), '\uFEFFa;"b;c"\r\n"x""y";;3');
});

test('csvText: cometes quan el valor porta ; , " o salts de línia, i null/undefined buits', () => {
  assert.strictEqual(csvText([['a,b', 'c\nd', 'e\rf', undefined, 0, false]]), '\uFEFF"a,b";"c\nd";"e\rf";;0;false');
  assert.strictEqual(csvText([['sense especials', 'Sí']]), '\uFEFFsense especials;Sí');
});

test('csvText: sense files només queda el BOM', () => {
  assert.strictEqual(csvText([]), '\uFEFF');
});

// Pla 106: cerca per codi d'unitat / estàndard de competència
const { ucQuery, ucMatches } = require('../frontend/search-tools.js');

test('ucQuery: reconeix els dos prefixos, amb i sense nivell, minúscules i espai', () => {
  assert.deepStrictEqual(ucQuery('UC0493_3'), { prefix: 'UC', num: '0493', level: '3' });
  assert.deepStrictEqual(ucQuery('ecp0493_3'), { prefix: 'ECP', num: '0493', level: '3' });
  assert.deepStrictEqual(ucQuery('uc0493'), { prefix: 'UC', num: '0493', level: null });
  assert.deepStrictEqual(ucQuery('  uc 0493 '), { prefix: 'UC', num: '0493', level: null });
  assert.deepStrictEqual(ucQuery('ECP 2596_2'), { prefix: 'ECP', num: '2596', level: '2' });
});

test('ucQuery: no reconeix codis de certificat, de mòdul ni paraules', () => {
  for (const q of ['IFCD0210', 'MF0493_3', 'UF0884', 'uc', 'ucs', 'educació', 'uc049', 'uc04933', 'uc0493_33',
                   'uc0493 3', 'xuc0493_3', '', null]) {
    assert.strictEqual(ucQuery(q), null, String(q));
  }
});

const INDEX = {
  UC0493_3: { refs: ['IFCD0210', 'ref-d'], derogats: [] },
  ECP0493_3: { refs: ['MF0493_3', 'IFC_B_0376'], derogats: [] },
  UC0493_2: { refs: ['ref-d2'], derogats: ['ref-d2'] },
  ECP2596_2: { refs: ['AGA_B_1793'], derogats: [] },
  UC0736_2: { refs: ['ref-mar'], derogats: [], font: { 'ref-mar': 'UC736_2' } },
};
const refsOf = m => [...m.keys()].sort();

test('ucMatches: amb totes dues formes a l\'índex, qualsevol de les dues cerques torna la unió', () => {
  const union = ['IFCD0210', 'IFC_B_0376', 'MF0493_3', 'ref-d'];
  assert.deepStrictEqual(refsOf(ucMatches(ucQuery('UC0493_3'), INDEX)), union);
  assert.deepStrictEqual(refsOf(ucMatches(ucQuery('ecp0493_3'), INDEX)), union);
});

test('ucMatches: cada ref porta el codi tal com l\'escriu la seva font', () => {
  const m = ucMatches(ucQuery('UC0493_3'), INDEX);
  assert.deepStrictEqual(m.get('MF0493_3'), { code: 'ECP0493_3', derogat: false, font: null });
  assert.deepStrictEqual(m.get('IFCD0210'), { code: 'UC0493_3', derogat: false, font: null });
});

test('ucMatches: una forma no vista mai no torna res', () => {
  assert.strictEqual(ucMatches(ucQuery('UC2596_2'), INDEX).size, 0);
  assert.deepStrictEqual(refsOf(ucMatches(ucQuery('ECP2596_2'), INDEX)), ['AGA_B_1793']);
});

test('ucMatches: sense nivell casa qualsevol nivell d\'aquell prefix, amb la mateixa regla', () => {
  assert.deepStrictEqual(refsOf(ucMatches(ucQuery('uc0493'), INDEX)),
    ['IFCD0210', 'IFC_B_0376', 'MF0493_3', 'ref-d', 'ref-d2']);
  // ECP0493_2 no existeix: UC0493_2 no s'hi afegeix en cercar ecp0493
  assert.deepStrictEqual(refsOf(ucMatches(ucQuery('ecp0493'), INDEX)),
    ['IFCD0210', 'IFC_B_0376', 'MF0493_3', 'ref-d']);
});

test('ucMatches: marca derogats i errades corregides', () => {
  assert.deepStrictEqual(ucMatches(ucQuery('uc0493_2'), INDEX).get('ref-d2'),
    { code: 'UC0493_2', derogat: true, font: null });
  assert.deepStrictEqual(ucMatches(ucQuery('UC0736_2'), INDEX).get('ref-mar'),
    { code: 'UC0736_2', derogat: false, font: 'UC736_2' });
});

test('ucMatches: sense consulta o sense índex, cap resultat', () => {
  assert.strictEqual(ucMatches(null, INDEX).size, 0);
  assert.strictEqual(ucMatches(ucQuery('UC0493_3'), null).size, 0);
});
