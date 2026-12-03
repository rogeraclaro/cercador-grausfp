"""
fundae_scraper.py — Open state-wide subsidised courses from Fundae's search engine (plan 110).

One GET returns the whole catalogue of the state call for employed people (SEPE/Fundae):

  GET https://agora.fundae.es/Buscador/BuscarRecursosFormativosFundaeSEB?idCatalogo=3   (~1.4 MB)

The website also sends POST /Buscador/AltaHistorialBusquedas on every search (a search log). This
reader never does: it only ever issues that one GET.

Fundae's legal notice forbids reproducing the site's contents, so only facts are kept for each course:
the SEPE specialty code, modality, hours, the provinces of the centres and the link to Fundae's own
page. No titles, objectives, centres, phones or e-mails (plan 110, owner's decision 2026-12-03).

Writes backend/data/fundae_cursos.json = {actualitzat, cursos: {codi: [{modalitat, hores, provincies,
url}]}}. Validation is fail-soft: a short or malformed answer raises FundaeDataError and the previous
file is kept (the pipeline treats it as non-fatal and e-mails the admin).
"""
import json
import logging
import os
import re
import tempfile
from datetime import datetime, timezone

import certifi
import requests

logger = logging.getLogger(__name__)

CATALOGO_URL = 'https://agora.fundae.es/Buscador/BuscarRecursosFormativosFundaeSEB?idCatalogo=3'
# Route of experienciafundae.es: ficha-curso/oferta/:idModalidad/:id (checked in its JS bundle, 2026-12-03).
FICHA_URL = 'https://experienciafundae.es/ficha-curso/oferta/{id_modalitat}/{codi}'
FUNDAE_FILE = 'fundae_cursos.json'
MIN_CURSOS = 300   # 998 courses on 2026-12-03, 1,089 on 2026-11-27
TIMEOUT = 60
CERT_PATH = os.path.join(os.path.dirname(__file__), 'certs', 'fnmt-ac-servidores-seguros-tipo2-g2r.pem')

# idModalidad of the catalogue -> our value. An unknown id is a format change: the whole read fails.
MODALITATS = {1: 'presencial', 2: 'teleformacio', 3: 'mixta'}
_ORDRE = {'teleformacio': 0, 'mixta': 1, 'presencial': 2}
# Same shapes as the SEPE specialty codes (ADGD0003, ADGD050PO, FCOI15, ITADG0006).
_RE_CODI = re.compile(r'^[A-Z]{4,5}\d{2,4}[A-Z]{0,3}$')

_UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
       '(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36')


class FundaeDataError(Exception):
    """Fundae's answer is not valid (format change, truncated, empty…)."""


# ---------------------------------------------------------------------------
# HTTP
# ---------------------------------------------------------------------------

def fetch_catalogo(session=None) -> dict:
    """The raw catalogue (one GET). Verification = certifi + the FNMT intermediates (never off)."""
    session = session or requests.Session()
    with open(certifi.where(), encoding='utf-8') as f:
        bundle = f.read()
    with open(CERT_PATH, encoding='utf-8') as f:
        bundle += '\n' + f.read()
    with tempfile.NamedTemporaryFile('w', suffix='.pem', delete=False) as tmp:
        tmp.write(bundle)
    try:
        resp = session.get(CATALOGO_URL, timeout=TIMEOUT, verify=tmp.name,
                           headers={'User-Agent': _UA, 'Accept': 'application/json'})
        resp.raise_for_status()
        try:
            return resp.json()
        except ValueError as exc:
            raise FundaeDataError(f'Fundae: la resposta no és JSON: {exc}') from exc
    finally:
        os.unlink(tmp.name)


# ---------------------------------------------------------------------------
# Parsing
# ---------------------------------------------------------------------------

def _hores(value):
    h = float(value)
    return int(h) if h.is_integer() else h


def parse_cursos(payload) -> list:
    """[{codi, modalitat, hores, provincies, url}] of the open courses, and nothing else."""
    items = payload.get('respuesta') if isinstance(payload, dict) else None
    if not isinstance(items, list):
        raise FundaeDataError('Fundae: falta la llista «respuesta»')
    cursos = []
    for item in items:
        if not isinstance(item, dict) or item.get('inscripcionAbierta') is not True:
            continue
        codi = str(item.get('codigoTitulacion') or '').strip()
        id_mod = item.get('idModalidad')
        if id_mod not in MODALITATS:
            raise FundaeDataError(f'Fundae: modalitat desconeguda {id_mod!r} ({codi})')
        try:
            hores = _hores(item.get('duracion'))
        except (TypeError, ValueError) as exc:
            raise FundaeDataError(f'Fundae: hores no vàlides ({codi}): {exc}') from exc
        provincies = [p['provincia'] for p in item.get('listaProvincias') or []
                      if isinstance(p, dict) and isinstance(p.get('provincia'), str) and p['provincia'].strip()]
        cursos.append({'codi': codi, 'modalitat': MODALITATS[id_mod], 'hores': hores,
                       'provincies': provincies,
                       'url': FICHA_URL.format(id_modalitat=id_mod, codi=codi)})
    return cursos


def validate_cursos(cursos: list) -> None:
    if len(cursos) < MIN_CURSOS:
        raise FundaeDataError(f'només {len(cursos)} cursos de Fundae (mínim {MIN_CURSOS})')
    for c in cursos:
        if not _RE_CODI.match(c['codi']):
            raise FundaeDataError(f'Fundae: codi d\'especialitat inesperat: {c["codi"]!r}')


def group_by_codi(cursos: list) -> dict:
    """{codi: [{modalitat, hores, provincies, url}]}, online courses first."""
    out: dict = {}
    for c in cursos:
        out.setdefault(c['codi'], []).append({k: c[k] for k in ('modalitat', 'hores', 'provincies', 'url')})
    for llista in out.values():
        llista.sort(key=lambda c: _ORDRE[c['modalitat']])
    return dict(sorted(out.items()))


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------

def build_fundae_data(session=None) -> dict:
    cursos = parse_cursos(fetch_catalogo(session))
    validate_cursos(cursos)
    return {'actualitzat': datetime.now(timezone.utc).isoformat(timespec='seconds'),
            'cursos': group_by_codi(cursos)}


def write_fundae_data(data: dict, data_dir: str) -> None:
    # Guard: a bad snapshot never replaces the previous one.
    flat = [{'codi': codi, **c} for codi, llista in (data.get('cursos') or {}).items() for c in llista]
    validate_cursos(flat)
    os.makedirs(data_dir, exist_ok=True)
    path = os.path.join(data_dir, FUNDAE_FILE)
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', suffix='.json',
                                     dir=data_dir, delete=False) as tmp:
        tmp_path = tmp.name
        try:
            json.dump(data, tmp, ensure_ascii=False, indent=1)
        except BaseException:
            tmp.close()
            os.unlink(tmp_path)
            raise
    os.replace(tmp_path, path)
