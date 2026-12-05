#!/usr/bin/env python3
"""
boe_equivalencies.py — Plan 113: official equivalences "repealed certificate → current one", read
verbatim from the royal decrees in the BOE, so a search for an old code (SSCE0110) or an old name finds
the grade that replaces it.

Only what a decree says is kept. Two wordings exist (plan 113 step 0 report,
plans/outputs/equivalencies-certificats-2026-12-05.md):
  - a paragraph: "El certificado … SSCE0110 … se considera equivalente a todos los efectos … al
    certificado profesional SSC_C_017_5B …" (the old code can be missing: a 1997 certificate has none);
  - a table: "Certificados de profesionalidad que se derogan | Certificados de profesionalidad
    equivalentes", one "Name (CODE)." per cell (RD 143/2024).
Other "equivalente" clauses (authorised centres, access, teaching) are not read.

The decrees come from the BOE XML cache that boe_ocupaciones.py fills (backend/data/boe_xml/), plus
the decrees listed in decrets_equivalencies.json (plan 115): decrees with equivalences that do not
establish a Grado C of the new plan, so the occupations reader never downloads them. find_decrees_for()
adds to that list the decree of a retired certificate, searched in the BOE summaries.

Everything here is pure except build() (reads the cache, may download the listed decrees),
find_decrees_for() (BOE summaries and XML, cached), load_decrees() and the writers.
Used by generate_ocupaciones.py. Standalone: python3 scripts/boe_equivalencies.py [--dry-run]
"""
import datetime
import glob
import html
import json
import logging
import os
import re
import sys

_REPO_ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(_REPO_ROOT, 'backend'))
import boe_ocupaciones as bo  # noqa: E402

logger = logging.getLogger(__name__)

OUT_PATH = os.path.join(_REPO_ROOT, 'backend', 'data', 'c_equivalencies.json')
DATA_PATH = os.path.join(_REPO_ROOT, 'backend', 'data', 'ofertes.json')
# Plan 115: {boe_id: {"codis": [...], "trobat": "AAAA-MM-DD"}}, not versioned (backend/data/).
DECREES_PATH = os.path.join(_REPO_ROOT, 'backend', 'data', 'decrets_equivalencies.json')
# First entry, migrated from the old EXTRA_DECREES constant: RD 143/2024 establishes a specialisation
# course (Grado E) and, in a final provision, adds the equivalence table of FMEC0110/FMEC0210 to
# RD 569/2023. Its title never passes the occupations reader's filter.
SEED_DECREES = {'BOE-A-2024-3537': {'codis': ['FMEC0110', 'FMEC0210'], 'trobat': '2026-12-05'}}
# Search cache (summaries with the broad filter + candidate decrees), apart from boe_xml/ so that
# build() reads only decrees that are known to carry equivalences.
SEARCH_CACHE_DIR = os.path.join(_REPO_ROOT, 'backend', 'data', 'boe_cerca')
# Royal decrees and orders on vocational training (plan 115 step 0 report: finds the 10 known
# decrees, RD 143/2024 included; ~120 titles a year). Anchored, so notices and extracts that merely
# cite an "Orden" stay out.
SEARCH_TITLE_RE = re.compile(r'^(Real Decreto|Orden)\b.*(certificado|profesionalidad|Formación Profesional|'
                             r'curso de especialización|título de Técnico)')
SEARCH_CACHE_PREFIX = 'sumario-fp'

_EQUIV_RE = re.compile(r'se considera equivalente', re.I)
_OLD_CODE_RE = re.compile(r'\b[A-Z]{4}\d{4}(?:_\d)?\b')
_REF_RE = re.compile(r'\b(?:[A-Z]{3}_C_\d{3}_\d[A-Z]|[A-Z]{4}\d{4}_\d)\b')
_RD_RE = re.compile(r'Real Decreto \d+/\d{4}')
_TITLE_RE = re.compile(r'<titulo>\s*(Real Decreto \d+/\d{4}, de \d+ de \w+)', re.S)
_ITEM_RE = re.compile(r'^([a-z])\)\s')
_NUM_RE = re.compile(r'^(\d+)\.\s')
_ORDINAL_RE = re.compile(r'^(Uno|Dos|Tres|Cuatro|Cinco)\.\s')
_HEADING_RE = re.compile(r'^«?(Disposición (?:adicional|final|transitoria) \w+)\.')
# After the old code: "SEAG0110, Servicios para el control de plagas, establecido …" or
# "SSCI0312 Atención al cliente …, de Nivel 2, establecido …"
_NAME_AFTER_CODE_RE = re.compile(r'^[,\s]+(.+?)(?:, de [Nn]ivel \d|, establecid|, regulad)')
_CELL_RE = re.compile(r'^(.+?)\s*\(([A-Z]{4}\d{4}(?:_\d)?)\)\.?»?$')
_TABLE_RE = re.compile(r'<table\b.*?</table>', re.S)
_TH_RE = re.compile(r'<th\b[^>]*>(.*?)</th>', re.S)
_TR_RE = re.compile(r'<tr\b[^>]*>(.*?)</tr>', re.S)
_TD_RE = re.compile(r'<td\b[^>]*>(.*?)</td>', re.S)


def _plain(fragment: str) -> str:
    return ' '.join(html.unescape(re.sub(r'<[^>]+>', '', fragment)).split())


def _lower_first(text: str) -> str:
    return text[:1].lower() + text[1:]


def norma_of(xml: str) -> str | None:
    """'Real Decreto 86/2026, de 11 de febrero' from the decree title."""
    m = _TITLE_RE.search(xml)
    return m.group(1) if m else None


def _where(paras: list[tuple[str, str]], i: int) -> str:
    """'disposición adicional cuarta, 1.b)': heading above paragraph i, its number and its letter."""
    heading, num = None, None
    for cls, text in reversed(paras[:i]):
        if num is None and _NUM_RE.match(text):
            num = _NUM_RE.match(text).group(1)
        m = _HEADING_RE.match(text)
        if cls == 'articulo' and m:
            heading = _lower_first(m.group(1))
            break
    letter = _ITEM_RE.match(paras[i][1])
    part = (num or '') + ('.' if num and letter else '') + (letter.group(1) + ')' if letter else '')
    return ', '.join(x for x in (heading, part) if x)


def _from_paragraph(text: str) -> dict | None:
    m = _EQUIV_RE.search(text)
    if not m:
        return None
    before, after = text[:m.start()], text[m.end():]
    ref = _REF_RE.search(after)
    if not ref:
        return None
    code = _OLD_CODE_RE.search(before)
    quoted = re.search(r'«([^»]+)»', before)
    if quoted:
        name = quoted.group(1)
    elif code:
        tail = _NAME_AFTER_CODE_RE.match(before[code.end():])
        name = tail.group(1).strip() if tail else None
    else:
        name = None
    old_rd = _RD_RE.search(before)
    return {'old_code': code.group(0) if code else None, 'old_name': name, 'ref': ref.group(0),
            'old_norma': old_rd.group(0) if old_rd else None}


def _from_tables(xml: str) -> list[dict]:
    out = []
    for table in _TABLE_RE.findall(xml):
        heads = [_plain(h) for h in _TH_RE.findall(table)]
        if len(heads) != 2 or 'que se derogan' not in heads[0] or 'equivalentes' not in heads[1]:
            continue
        start = xml.index(table)
        before = bo.paragraphs(xml[:start])
        outer = next((_lower_first(m.group(1)) for c, t in reversed(before)
                      if c == 'articulo' and (m := _HEADING_RE.match(t)) and not t.startswith('«')), None)
        inner = next((_lower_first(m.group(1)) for c, t in reversed(before)
                      if c == 'articulo' and (m := _HEADING_RE.match(t)) and t.startswith('«')), None)
        ordinal = next((_lower_first(m.group(1)) for c, t in reversed(before) if (m := _ORDINAL_RE.match(t))),
                       None)
        target = next((m.group(0) for c, t in reversed(before)
                       if c == 'articulo' and t.startswith('Disposición final') and (m := _RD_RE.search(t))), None)
        # "disposición adicional única del Real Decreto 569/2023, añadida por la disposición final segunda,
        # apartado uno": no nested brackets, since the search note already puts `on` in brackets.
        added_by = ', '.join(x for x in (outer, f'apartado {ordinal}' if ordinal else None) if x)
        on = (f'{inner} del {target}, añadida por la {added_by}' if inner and target else added_by)
        for row in _TR_RE.findall(table):
            cells = [_plain(c) for c in _TD_RE.findall(row)]
            if len(cells) != 2:
                continue
            old, new = _CELL_RE.match(cells[0]), _CELL_RE.match(cells[1])
            if not old or not new:
                continue
            out.append({'old_code': old.group(2), 'old_name': old.group(1), 'ref': new.group(2),
                        'old_norma': None, 'on': on,
                        'cita': f'{heads[0]}: {cells[0]} {heads[1]}: {cells[1].rstrip("»")}'})
    return out


def equivalences_in(xml: str, boe_id: str) -> list[dict]:
    """Every "repealed → current" equivalence of one decree, in document order."""
    norma = norma_of(xml)
    paras = bo.paragraphs(xml)
    out = []
    for i, (_cls, text) in enumerate(paras):
        found = _from_paragraph(text)
        if found:
            out.append({**found, 'norma': norma, 'boe_id': boe_id, 'on': _where(paras, i), 'cita': text})
    for found in _from_tables(xml):
        out.append({**found, 'norma': norma, 'boe_id': boe_id})
    return out


def _write_json_atomic(data, path: str) -> None:
    tmp_path = path + '.tmp'
    with open(tmp_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(tmp_path, path)


def load_decrees(path: str = DECREES_PATH) -> dict:
    """The listed decrees. A missing file is created with SEED_DECREES (migration of EXTRA_DECREES)."""
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        _write_json_atomic(SEED_DECREES, path)
        return dict(SEED_DECREES)
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def add_decrees(found: dict[str, str], today: str, path: str = DECREES_PATH) -> int:
    """Adds {old_code: boe_id} to the list; returns the number of decrees that were not there."""
    decrees = load_decrees(path)
    n_new = 0
    for code, boe_id in sorted(found.items()):
        entry = decrees.get(boe_id)
        if entry is None:
            entry = decrees[boe_id] = {'codis': [], 'trobat': today}
            n_new += 1
        if code not in entry['codis']:
            entry['codis'].append(code)
    _write_json_atomic(decrees, path)
    return n_new


def find_decrees_for(codes, since: datetime.date, until: datetime.date,
                     cache_dir: str = SEARCH_CACHE_DIR) -> dict[str, str]:
    """{old_code: boe_id} of the decrees that declare an equivalence for one of `codes`, walking the
    BOE summaries day by day from `since` to `until` (stops once all are found). Only the titles that
    pass SEARCH_TITLE_RE are read, with equivalences_in. Summaries and decrees are cached in
    `cache_dir`; the summary of `until` is not (the BOE of the day may not be out yet).
    Network errors propagate: the caller decides whether they are fatal."""
    pending, found = set(codes), {}
    day = since
    while day <= until and pending:
        items = bo.audit.fetch_sumario(day, cache_dir if day < until else None,
                                       title_re=SEARCH_TITLE_RE, cache_prefix=SEARCH_CACHE_PREFIX)
        for item in items:
            if not (item.get('id') or '').startswith('BOE-A-'):
                continue
            for e in equivalences_in(bo.fetch_xml(item['id'], cache_dir), item['id']):
                if e['old_code'] in pending:
                    found[e['old_code']] = item['id']
            pending -= found.keys()
        day += datetime.timedelta(days=1)
    return found


def build(cache_dir: str = bo.CACHE_DIR, catalog_refs: set | None = None,
          decrees_path: str | None = DECREES_PATH) -> tuple[list[dict], list[dict]]:
    """(entries, unresolved) for every decree in the cache plus the listed ones (decrees_path; None:
    only the cache). An entry needs an old code or an old name and a `ref` that is in the current
    catalogue; anything else goes to `unresolved`, never to the file."""
    for boe_id in (load_decrees(decrees_path) if decrees_path else {}):
        bo.fetch_xml(boe_id, cache_dir)
    entries, unresolved, seen = [], [], set()
    for path in sorted(glob.glob(os.path.join(cache_dir, '*.xml'))):
        boe_id = os.path.basename(path)[:-4]
        with open(path, encoding='utf-8') as f:
            xml = f.read()
        for e in equivalences_in(xml, boe_id):
            key = (e['old_code'], e['old_name'], e['ref'])
            if key in seen:
                continue
            seen.add(key)
            ok = (e['old_code'] or e['old_name']) and (catalog_refs is None or e['ref'] in catalog_refs)
            (entries if ok else unresolved).append(e)
    return entries, unresolved


def write(entries: list[dict], out_path: str = OUT_PATH) -> None:
    """Replace the file only if plausible (plan 111 guard), atomically: the app reads it meanwhile."""
    from scrapers.plausibility import require_plausible
    require_plausible(out_path, len(entries), 'c_equivalencies.json')
    _write_json_atomic(entries, out_path)


def build_and_write(records: list[dict], cache_dir: str = bo.CACHE_DIR, out_path: str = OUT_PATH,
                    decrees_path: str | None = DECREES_PATH) -> int:
    """Used by generate_ocupaciones.py and the weekly refresh (plan 115): returns the number of
    entries written."""
    refs = {r['ref'] for r in records if r.get('ref')} | {r['codigo'] for r in records if r.get('codigo')}
    entries, unresolved = build(cache_dir, refs, decrees_path)
    for e in unresolved:
        logger.warning("Equivalència no resolta (%s %s): %s → %s", e['boe_id'], e['on'],
                       e['old_code'] or e['old_name'], e['ref'])
    write(entries, out_path)
    return len(entries)


def main() -> int:
    logging.basicConfig(level=logging.INFO, format='%(message)s')
    with open(DATA_PATH, encoding='utf-8') as f:
        records = json.load(f)
    refs = {r['ref'] for r in records if r.get('ref')} | {r['codigo'] for r in records if r.get('codigo')}
    entries, unresolved = build(catalog_refs=refs)
    for e in entries:
        print(f"{e['old_code'] or '—':10} {e['ref']:13} {e['norma']} · {e['on']} · {e['old_name']}")
    for e in unresolved:
        print(f"NO RESOLTA {e['old_code'] or e['old_name']} → {e['ref']} ({e['boe_id']}, {e['on']})")
    print(f"{len(entries)} equivalències, {len(unresolved)} no resoltes")
    if '--dry-run' not in sys.argv:
        write(entries)
        print(f"Escrit {OUT_PATH}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
