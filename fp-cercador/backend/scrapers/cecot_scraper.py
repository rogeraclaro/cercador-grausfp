"""
cecot_scraper.py — Cursos de Cecot, ara publicats per IFEP (Pla 066).

El 2026-12-13 formacio.cecot.org va passar a redirigir a ifep.cat. La web nova pinta el cercador
de cursos amb GET https://ifep.cat/wp-json/ew-ifep/v1/crm/courses: una llista JSON amb tots els
cursos (74 el 2026-12-13, sense paginació) i ja hi porta dates, hores, població i sessions, de manera
que no cal baixar cap fitxa. Els codis són els mateixos del CRM de Cecot: els idCurs no canvien.
"""
import re
from urllib.parse import quote

import requests

from scrapers.own_url import clean_url

LIST_URL = 'https://ifep.cat/wp-json/ew-ifep/v1/crm/courses'
DETAIL_URL = 'https://ifep.cat/curs/?codi={codi}'
_UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
       '(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36')
_MODALITATS = {'presencial': 'PRESENCIAL', 'online': 'TELEFORMACIÓ', 'virtual': 'VIDEOCONFERÈNCIA'}
_DIES = ('dl', 'dm', 'dc', 'dj', 'dv', 'ds', 'dg')
_SENSE_MUNICIPI = {'online', 'virtual'}


def _iso(s):
    m = re.match(r'^(\d{2})/(\d{2})/(\d{4})$', (s or '').strip())
    return f'{m[3]}-{m[2]}-{m[1]}' if m else None


def _hores(v) -> float:
    m = re.search(r'[\d.,]+', str(v or ''))
    try:
        return float(m.group().replace(',', '.')) if m else 0.0
    except ValueError:
        return 0.0


def _horari(item: dict) -> str:
    """'DL DM · De 09:30 a 13:30': els dies marcats i, si totes les sessions tenen la mateixa hora, l'hora."""
    marcats = item.get('dies_setmana') or {}
    dies = ' '.join(d.upper() for d in _DIES if str(marcats.get(d)) == '1')
    hores = {(s.get('hora_in'), s.get('hora_fi')) for s in item.get('sessions') or []}
    franja = ''
    if len(hores) == 1:
        ini, fi = next(iter(hores))
        if ini and fi:
            franja = f'De {ini} a {fi}'
    return ' · '.join(v for v in (dies, franja) if v)


def normalize(item: dict) -> dict:
    poblacio = (item.get('poblacio') or '').strip()
    municipi = '' if poblacio.lower() in _SENSE_MUNICIPI else poblacio
    titol = (item.get('nom') or '').strip()
    codi = item.get('codi', '')
    return {
        'idCurs': f'CECOT:{codi}',
        'font': 'cecot',
        'tipus': 'Subvencionat' if item.get('es_de_pagament') == 'N' else 'Altres',
        'titol': {'ca': titol, 'es': titol},
        'area': '',
        'certCodi': '',
        'familiaCodi': '',
        'hores': _hores(item.get('durada')),
        'modalitat': _MODALITATS.get((item.get('modalitat') or '').strip().lower(), ''),
        'estat': '',
        'dataInici': _iso(item.get('data_inici')),
        'dataFi': _iso(item.get('data_fi')),
        'comarca': '', 'municipi': municipi, 'provincia': '',
        'centre': {
            'nom': 'Cecot', 'carrer': '', 'cp': '', 'municipi': municipi,
            'comarca': '', 'telefon': '', 'email': '', 'web': '', 'idCentre': '',
            'horari': {}, 'lat': None, 'lon': None,
        },
        'horariText': _horari(item),
        'fitxaUrl': clean_url(DETAIL_URL.format(codi=quote(codi, safe=''))),   # Pla 117
    }


def build_cecot_cursos(session=None) -> list[dict]:
    session = session or requests.Session()
    resp = session.get(LIST_URL, headers={'User-Agent': _UA}, timeout=45)
    resp.raise_for_status()
    items = resp.json()
    if not isinstance(items, list):
        raise ValueError('cecot: resposta inesperada de ew-ifep/v1/crm/courses')
    return [normalize(item) for item in items if isinstance(item, dict) and item.get('codi')]
