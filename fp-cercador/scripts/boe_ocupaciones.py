#!/usr/bin/env python3
"""
boe_ocupaciones.py — Plan 109: the occupations of each Grado C of the new plan (LOMLOE), read
verbatim from the royal decree that establishes it ("Las ocupaciones y puestos de trabajo más
relevantes son los siguientes:" in its "Entorno profesional" section).

Where each certificate's decree is (plan 078/080, reused here):
  - family decrees (RD 207–213/2025, RD 86/2026): a block per certificate, "Código: FAM_C_…";
  - individual decrees and grade D title decrees: plans/outputs/boe_certificados_individuales.json
    (`audit_c_modulos_boe.py --discover`). A title decree has a list for the title and another one
    for each C: only the C's own list is used.
  - a C in none of them: the daily BOE summaries since DISCOVER_FROM (discover_decrees). Each
    decree found is logged so it can be added to the registry.

Each occupation is one paragraph of the list. Only the list marker, the final full stop or colon
and the HTML tags are removed; nothing else is rewritten. A certificate whose decree is not
located is reported apart and never inferred from anywhere else.

Used by generate_ocupaciones.py. Standalone: python3 scripts/boe_ocupaciones.py [CODE ...]
"""
import datetime
import html
import json
import logging
import os
import re
import sys
import time

import requests

_REPO_ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import audit_c_modulos_boe as audit  # noqa: E402

logger = logging.getLogger(__name__)

CACHE_DIR = os.path.join(_REPO_ROOT, 'backend', 'data', 'boe_xml')
# Day of the newest decree in the registry (RD 1012/2026): new ones are looked for from here on.
DISCOVER_FROM = datetime.date(2026, 11, 24)
INDIVIDUALS_PATH = audit.DISCOVER_PATH
LOMLOE_C_RE = re.compile(r'^[A-Z]{3}_C_\d{3}_\d[A-Z]$')

_P_RE = re.compile(r'<p class="([^"]*)"[^>]*>(.*?)</p>', re.S)
# "– Código: X.", "b) Código: X." (with <strong> already removed)
_CODE_RE = re.compile(r'Código:\s*([A-Z]{3}_C_\d{3}_\d[A-Z])\b')
# Plural and, in 7 certificates, singular: "La ocupación y puesto de trabajo más relevante es…"
_HEADER_RE = re.compile(r'ocupaci(?:ón|ones) y puestos? de trabajo', re.I)
# "– " (dash), "− " (minus sign U+2212, some decrees) or "a) ", "ñ) "…
_ITEM_RE = re.compile(r'^(?:[–—−-]\s*|[a-zñ]{1,2}\)\s*)(.+)$')
# MAP_C_008_4B: "●" sub-bullets list the fields of the previous occupation; they are not occupations.
_SUB_ITEM = '●'


def fetch_xml(boe_id: str, cache_dir: str = CACHE_DIR) -> str:
    """XML of a BOE disposition, cached on disk (one request per second when it is downloaded)."""
    path = os.path.join(cache_dir, f'{boe_id}.xml')
    if os.path.exists(path):
        with open(path, encoding='utf-8') as f:
            return f.read()
    resp = requests.get(f'https://www.boe.es/diario_boe/xml.php?id={boe_id}', timeout=120)
    resp.raise_for_status()
    resp.encoding = 'utf-8'
    os.makedirs(cache_dir, exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(resp.text)
    time.sleep(1)
    return resp.text


def paragraphs(xml: str) -> list[tuple[str, str]]:
    """[(class, text)] of every <p> in document order, tags removed and whitespace collapsed."""
    out = []
    for m in _P_RE.finditer(xml):
        text = html.unescape(re.sub(r'<[^>]+>', '', m.group(2)))
        out.append((m.group(1), ' '.join(text.split())))
    return out


def clean_item(text: str) -> str:
    """Paragraph of the list → occupation: without marker and final '.' or ':'."""
    m = _ITEM_RE.match(text)
    body = m.group(1) if m else text
    return body.strip().rstrip('.:').strip()


def occupations_in(paras: list[tuple[str, str]], start: int = 0, end: int | None = None) -> list[str] | None:
    """Occupations of the first list in paras[start:end]; None if there is no list header."""
    end = len(paras) if end is None else end
    for i in range(start, end):
        if _HEADER_RE.search(paras[i][1]):
            out = []
            for _, text in paras[i + 1:end]:
                if text.startswith(_SUB_ITEM):
                    continue
                if not _ITEM_RE.match(text):
                    break
                occ = clean_item(text)
                if occ:
                    out.append(occ)
            return list(dict.fromkeys(out))
    return None


def certificate_blocks(paras: list[tuple[str, str]]) -> dict[str, tuple[int, int]]:
    """{code: (start, end)}: from its "Código:" paragraph to the next certificate or annex."""
    starts = []
    for i, (_, text) in enumerate(paras):
        m = _CODE_RE.search(text)
        if m and m.group(1) not in {c for c, _ in starts}:
            starts.append((m.group(1), i))
    blocks = {}
    for code, i in starts:
        end = len(paras)
        for k in range(i + 1, len(paras)):
            m = _CODE_RE.search(paras[k][1])
            if paras[k][0] == 'anexo_num' or (m and m.group(1) != code):
                end = k
                break
        blocks[code] = (i, end)
    return blocks


def occupations_for(xml: str, code: str) -> list[str] | None:
    """Occupations of one certificate in a decree. Its own block when the decree has one; an
    individual decree (one certificate, sometimes without a parseable "Código:") only when the
    whole text has a single occupations list. None if they cannot be tied to the certificate."""
    paras = paragraphs(xml)
    blocks = certificate_blocks(paras)
    if code in blocks:
        found = occupations_in(paras, *blocks[code])
        if found is not None:
            return found
    headers = [i for i, (_, t) in enumerate(paras) if _HEADER_RE.search(t)]
    if len(headers) == 1 and not (set(blocks) - {code}):
        return occupations_in(paras, headers[0])
    return None


def _codes_in(xml: str) -> set[str]:
    return set(_CODE_RE.findall(re.sub(r'<[^>]+>', '', xml)))


def discover_decrees(codes: list[str], denoms: dict, cache_dir: str = CACHE_DIR,
                     until: datetime.date | None = None) -> dict[str, str]:
    """{code: BOE id} for certificates missing from the registry, from the daily BOE summaries
    since DISCOVER_FROM. A decree is taken only when its text has "Código: <code>" or, for a
    decree establishing one certificate, its title names exactly the catalogue denomination.
    Summaries and decrees are cached on disk: each BOE day is downloaded once (today's is never
    cached, the BOE may not be out yet)."""
    until = until or datetime.date.today()
    pending = set(codes)
    found: dict[str, str] = {}
    day = DISCOVER_FROM
    while day <= until and pending:
        for item in audit.fetch_sumario(day, cache_dir if day < until else None):
            if not item['id'].startswith('BOE-A-') or item['titulo'].startswith('Corrección de errores'):
                continue
            in_text = _codes_in(fetch_xml(item['id'], cache_dir)) & pending
            titol = audit.parse_titol(item['titulo']) or {}
            if titol.get('tipus') == 'establece' and titol.get('denominacion'):
                in_text |= {c for c in pending
                            if audit.norm(denoms.get(c) or '') == audit.norm(titol['denominacion'])}
            for code in in_text:
                found[code] = item['id']
            pending -= in_text
        day += datetime.timedelta(days=1)
    return found


def decree_map(codes: list[str], cache_dir: str = CACHE_DIR, denoms: dict | None = None) -> dict[str, str]:
    """{code: BOE id} of the certificates whose decree is located: family decrees, the registry
    of individual decrees and, for the rest, the BOE summaries (discover_decrees)."""
    with open(INDIVIDUALS_PATH, encoding='utf-8') as f:
        individuals = {c: v['boe_id'] for c, v in json.load(f)['aparellats'].items()}
    out = {}
    group = {boe_id: _codes_in(fetch_xml(boe_id, cache_dir)) for boe_id in audit.DECRETS.values()}
    for code in codes:
        boe_id = individuals.get(code) or next((b for b, cs in group.items() if code in cs), None)
        if boe_id:
            out[code] = boe_id
    missing = [c for c in codes if c not in out]
    if missing:
        discovered = discover_decrees(missing, denoms or {}, cache_dir)
        for code, boe_id in sorted(discovered.items()):
            logger.info('Decree found in the BOE summaries: %s → %s (add it to %s)',
                        code, boe_id, os.path.basename(INDIVIDUALS_PATH))
        out.update(discovered)
    return out


def read_all(codes: list[str], cache_dir: str = CACHE_DIR,
             denoms: dict | None = None) -> tuple[dict, list[str], list[str]]:
    """({code: (boe_id, [occupations])}, [codes without located decree], [codes whose decree has
    no occupations for them]). denoms: {code: catalogue denomination}, to find new decrees."""
    decrees = decree_map(codes, cache_dir, denoms)
    found, without_occ = {}, []
    for code in codes:
        boe_id = decrees.get(code)
        if not boe_id:
            continue
        occs = occupations_for(fetch_xml(boe_id, cache_dir), code)
        if occs:
            found[code] = (boe_id, occs)
        else:
            without_occ.append(code)
    without_decree = [c for c in codes if c not in decrees]
    return found, without_decree, without_occ


def main() -> int:
    logging.basicConfig(level=logging.INFO, format='%(levelname)s %(message)s')
    codes = sys.argv[1:]
    if not codes:
        with open(os.path.join(_REPO_ROOT, 'backend', 'data', 'ofertes.json'), encoding='utf-8') as f:
            codes = sorted({r['codigo'] for r in json.load(f)
                            if r.get('grado') == 'C' and LOMLOE_C_RE.match(r.get('codigo') or '')})
    with open(os.path.join(_REPO_ROOT, 'backend', 'data', 'ofertes.json'), encoding='utf-8') as f:
        denoms = {r['codigo']: r['denominacion'] for r in json.load(f) if r.get('grado') == 'C'}
    found, without_decree, without_occ = read_all(codes, denoms=denoms)
    for code, (boe_id, occs) in found.items():
        print(f'{code} {boe_id} {len(occs)}: ' + ' | '.join(occs))
    print(f'{len(found)}/{len(codes)} with occupations; without decree: {without_decree}; '
          f'decree without occupations: {without_occ}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
