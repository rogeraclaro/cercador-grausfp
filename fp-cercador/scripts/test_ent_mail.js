// mailto: links to the SEPE entities (plan 119). Run: node --test scripts/test_ent_mail.js
const test = require('node:test');
const assert = require('node:assert');
const M = require('../frontend/ent-mail.js');

const many = n => Array.from({ length: n }, (_, i) => `info${i}@centre${i}.es`);
const params = href => new URLSearchParams(href.slice('mailto:?'.length).replace(/\+/g, '%2B'));

test('only single plain addresses, without repeats', () => {
  assert.deepStrictEqual(
    M.uniqueAddresses(['a@b.es', 'A@B.es', 'x@y.com, z@y.com', 'x@y.com?cc=w@y.com', 'a&b@c.es', 'a@b.es\r\nBcc: z@z.es', 'formació@b.es', '', null, 'no']),
    ['a@b.es']);
});

test('20 recipients per group at most', () => {
  assert.deepStrictEqual(M.buildGroups(many(20), 's', 'b').map(g => g.addresses.length), [20]);
  assert.deepStrictEqual(M.buildGroups(many(21), 's', 'b').map(g => g.addresses.length), [20, 1]);
  assert.deepStrictEqual(M.buildGroups([], 's', 'b'), []);
});

test('real drafts stay under the length limit and lose no address', () => {
  const list = Array.from({ length: 60 }, (_, i) => `departamento.formacion${i}@academia-de-formacion-larga${i}.com`);
  for (const lang of ['es', 'ca']) {
    const d = M.draft(lang, { code: 'SSCE22', title: 'Tutorización en teleformación', type: 'teleformacio' });
    const groups = M.buildGroups(list, d.subject, d.body);
    assert.ok(groups.every(g => g.href.length <= M.MAX_URL));
    assert.deepStrictEqual(groups.flatMap(g => g.addresses), list);
  }
});

test('a message too long for a link gives null', () => {
  assert.strictEqual(M.buildGroups(['a@b.es'], 's', 'x'.repeat(2000)), null);
});

test('recipients go in bcc only, and text survives the encoding', () => {
  const [g] = M.buildGroups(['a+b@c.es', 'd@e.es'], 'Curs & "preu"\r\nBcc: z@z.es', 'Línia 1\n¿50% & més?');
  assert.ok(g.href.startsWith('mailto:?bcc=a%2Bb@c.es,d@e.es&subject='));
  const p = params(g.href);
  assert.deepStrictEqual([...p.keys()], ['bcc', 'subject', 'body']);
  assert.strictEqual(p.get('subject'), 'Curs & "preu" Bcc: z@z.es');
  assert.strictEqual(p.get('body'), 'Línia 1\r\n¿50% & més?');
});

test('the draft names the course, and the mode only when filtered', () => {
  const c = { code: 'SSCE22', title: 'Tutorización', type: '' };
  assert.match(M.draft('es', c).body, /«Tutorización» \(SSCE22\)/);
  assert.match(M.draft('es', c).body, /Me interesa hacerla y querría/);
  assert.match(M.draft('ca', { ...c, type: 'teleformacio' }).body, /fer-la en teleformació \(en línia\) i/);
  assert.strictEqual(M.sign('Gràcies.', '  Pau '), 'Gràcies.\n\nPau');
  assert.strictEqual(M.sign('Gràcies.', ' '), 'Gràcies.');
});
