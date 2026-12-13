"""
ccoo_scraper.py — Cursos de CCOO a través de la Fundació Paco Puerto (Pla 066).

WordPress + WooCommerce. Des del 2026-12-13 l'API REST demana autenticació (401) i el sitemap de productes
és incomplet, així que la llista surt de la botiga (`/shop/page/N/`). La categoria arrel i la fulla surten de
la ruta de la fitxa; dates, hores, modalitat, horari i localitat, de l'HTML de cada fitxa; els noms de
categoria i localitat, del títol de les seves pàgines d'arxiu. S'exclouen oposicions i formació sindical.
"""
import logging
import re
import time
from urllib.parse import unquote, urlsplit

import requests
from bs4 import BeautifulSoup

from scrapers.own_url import get_own, own_url

logger = logging.getLogger(__name__)

SHOP_URL = 'https://fundaciopacopuerto.cat/shop/'
HOST = 'fundaciopacopuerto.cat'   # Pla 117: product pages are fetched only from here
PAUSA_S = 0.2
_UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
       '(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36')

EXCLOSES = {'funcio-publica-oposicions', 'formacio-sindical'}
ROOT_FAMILIA = {
    'administracio-i-gestio': 'ADG', 'comerc-i-marqueting': 'COM', 'electricitat-i-electronica': 'ELE',
    'energia-i-aigua': 'ENA', 'ensenyament-i-formacio': 'SSC', 'formacio-transversal': 'FCO',
    'hostaleria-i-turisme': 'HOT', 'idiomes': 'CTR', 'industria-alimentaria': 'INA',
    'informatica-i-comunicacions': 'IFC', 'sanitat': 'SAN', 'seguretat-i-medi-ambient': 'SEA',
    'serveis-socioculturals-i-a-la-comunitat': 'SSC', 'transport-i-manteniment-de-vehicles': 'TMV',
}
_MODALITATS = {'presencial': 'PRESENCIAL', 'teleformacio': 'TELEFORMACIÓ', 'teleformació': 'TELEFORMACIÓ',
               'aula virtual': 'VIDEOCONFERÈNCIA'}


def _iso(s):
    m = re.search(r'(\d{2})/(\d{2})/(\d{4})', s or '')
    return f'{m[3]}-{m[2]}-{m[1]}' if m else None


def from_link(link: str) -> tuple:
    """(codi del curs, slug de la categoria arrel, slug de la fulla) a partir de la ruta de la fitxa.

    /cursos-formacio/<arrel>[/<fulla>]/<slug>-<codi>/. El codi final és el de la Fundació: es va
    mantenir quan la web va renumerar els id de WordPress (2026-12-13).
    """
    path = unquote(urlsplit(link or '').path).strip('/').split('/')
    segs = path[1:] if path and path[0] == 'cursos-formacio' else []
    m = re.search(r'-(\d+)$', segs[-1]) if segs else None
    cats = segs[:-1]
    return (m.group(1) if m else '', cats[0] if cats else '', cats[1] if len(cats) > 1 else '')


def page_url(link: str) -> str:
    """On es baixa la fitxa: `/?product=<slug>`. La ruta canònica amb `%c2%b7` (·) entra en un bucle de
    redireccions perquè requests/urllib3 la reescriuen en majúscules (`%C2%B7`) i el servidor la torna en
    minúscules; la consulta per slug respon directament."""
    slug = urlsplit(link or '').path.rstrip('/').rsplit('/', 1)[-1]
    return f'https://{HOST}/?product={slug}'


def es_fpo(link: str) -> bool:
    return from_link(link)[1] not in EXCLOSES


def list_products(html: str) -> list[str]:
    """Enllaços de les fitxes d'una pàgina de la botiga, en ordre i sense repetits."""
    soup = BeautifulSoup(html or '', 'html.parser')
    out = []
    for li in soup.select('li.product'):
        a = li.find('a', href=re.compile(r'/cursos-formacio/'))
        if a:
            out.append(a['href'])
    return list(dict.fromkeys(out))


def parse_page(html: str) -> dict:
    soup = BeautifulSoup(html or '', 'html.parser')

    def meta(cls):
        el = soup.select_one(f'.cursos-meta.{cls}')
        return el.get_text(' ', strip=True) if el else ''

    dates = meta('dates')
    ini = fi = None
    m = re.search(r'Inici:\s*(\S+).*?Fi:\s*(\S+)', dates)
    if m:
        ini, fi = _iso(m[1]), _iso(m[2])
    hm = re.search(r'\d+(?:[.,]\d+)?', meta('duration'))
    h1 = soup.select_one('h1')
    desc = soup.select_one('.fpp-single-product-tab-information-wrapper')
    art = soup.select_one('article.product')
    loc = next((c[len('localitat-'):] for c in (art.get('class') if art else []) if c.startswith('localitat-')), '')
    return {
        'localitat': loc,
        'titol': h1.get_text(' ', strip=True) if h1 else '',
        'dataInici': ini,
        'dataFi': fi,
        'hores': float(hm.group().replace(',', '.')) if hm else 0.0,
        'modalitat': _MODALITATS.get(meta('modality').strip().lower(), ''),
        'horariText': meta('timetable'),
        'subvencionat': bool(desc and re.search(r'subvencionat', desc.get_text(' '), re.I)),
    }


def normalize(link: str, page: dict, area: str, municipi: str) -> dict:
    codi, root, _ = from_link(link)
    return {
        'idCurs': f"CCOO:{codi}",
        'font': 'ccoo',
        'tipus': 'Subvencionat' if page['subvencionat'] else 'Altres',
        'titol': {'ca': page['titol'], 'es': page['titol']},
        'area': area,
        'certCodi': '',
        'familiaCodi': ROOT_FAMILIA.get(root, 'FCO'),
        'hores': page['hores'],
        'modalitat': page['modalitat'],
        'estat': '',
        'dataInici': page['dataInici'],
        'dataFi': page['dataFi'],
        'comarca': '', 'municipi': municipi, 'provincia': '',
        'centre': {
            'nom': 'Fundació Paco Puerto (CCOO)', 'carrer': '', 'cp': '', 'municipi': municipi,
            'comarca': '', 'telefon': '', 'email': '', 'web': '', 'idCentre': '',
            'horari': {}, 'lat': None, 'lon': None,
        },
        'horariText': page['horariText'],
        'fitxaUrl': link,
    }


def _get(session, url):
    return get_own(session, url, HOST, headers={'User-Agent': _UA}, timeout=30)


def _archive_title(session, url, cache: dict) -> str:
    """Títol (h1) d'una pàgina d'arxiu de la botiga: el nom d'una categoria o d'una localitat."""
    if url not in cache:
        cache[url] = ''
        try:
            r = _get(session, url)
            r.raise_for_status()
            h1 = BeautifulSoup(r.text, 'html.parser').select_one('h1.page-title')
            cache[url] = h1.get_text(' ', strip=True) if h1 else ''
        except requests.RequestException as exc:
            logger.warning('ccoo: arxiu %s no disponible: %s', url, exc)
    return cache[url]


def _all_links(session) -> list[str]:
    """Fitxes de totes les pàgines de la botiga. La primera ha de respondre; la que no existeix acaba."""
    out = []
    for n in range(1, 50):
        r = _get(session, SHOP_URL if n == 1 else f'{SHOP_URL}page/{n}/')
        if n > 1 and r.status_code == 404:
            break
        r.raise_for_status()
        links = list_products(r.text)
        if not links:
            break
        out.extend(links)
    return list(dict.fromkeys(out))


def build_ccoo_cursos(session=None) -> list[dict]:
    session = session or requests.Session()
    cache, out = {}, []
    for link in _all_links(session):
        if not own_url(link, HOST) or not es_fpo(link) or not from_link(link)[0]:
            continue
        try:
            r = _get(session, page_url(link))
            r.raise_for_status()
            page = parse_page(r.text)
        except requests.RequestException as exc:
            logger.warning('ccoo: fitxa %s no disponible: %s', link, exc)
            continue
        _, root, leaf = from_link(link)
        area = _archive_title(session, f'https://{HOST}/cursos/{root}/{leaf}/', cache) if leaf else ''
        loc = page['localitat']
        municipi = '' if not loc or loc == 'a-determinar' else _archive_title(
            session, f'https://{HOST}/localitat/{loc}/', cache)
        if page['titol']:
            out.append(normalize(link, page, area, municipi))
        time.sleep(PAUSA_S)
    return out
