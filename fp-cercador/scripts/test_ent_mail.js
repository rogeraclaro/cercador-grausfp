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
    for (const app of Object.keys(M.APPS)) {
      const groups = M.buildGroups(list, d.subject, d.body, app);
      assert.ok(groups.every(g => g.href.length <= M.APPS[app].max && g.addresses.length <= 20));
      assert.deepStrictEqual(groups.flatMap(g => g.addresses), list);
    }
  }
});

test('a message too long for a link keeps the groups, to copy, without links', () => {
  assert.deepStrictEqual(M.buildGroups(many(21), 's', 'x'.repeat(2000), 'program').map(g => [g.addresses.length, g.href]), [[20, null], [1, null]]);
  assert.ok(M.buildGroups(many(21), 's', 'x'.repeat(2000), 'gmail').every(g => g.href));
});

test('Gmail gets the recipients in bcc, never in to', () => {
  const [g] = M.buildGroups(['a+b@c.es', 'd@e.es'], 'Curs & preu', 'Línia 1\nLínia 2', 'gmail');
  const u = new URL(g.href);
  assert.strictEqual(u.origin, 'https://mail.google.com');
  assert.strictEqual(u.searchParams.get('bcc'), 'a+b@c.es,d@e.es');
  assert.strictEqual(u.searchParams.get('su'), 'Curs & preu');
  assert.strictEqual(u.searchParams.get('body'), 'Línia 1\r\nLínia 2');
  assert.ok(!u.searchParams.has('to'));
});

test('Outlook on the web: no address in the link', () => {
  for (const app of ['outlook', 'office']) {
    const [g] = M.buildGroups(['a@c.es'], 's', 'b', app);
    assert.ok(!/a(@|%40)c\.es/.test(g.href) && M.APPS[app].bcc === false);
  }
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
