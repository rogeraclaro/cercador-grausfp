"""test_ccoo_scraper.py — Cursos de CCOO / Fundació Paco Puerto (Pla 066; sense API REST des del 2026-12-13). Sense xarxa."""
from scrapers import ccoo_scraper as cc

BASE = 'https://fundaciopacopuerto.cat'
L_OK = f'{BASE}/cursos-formacio/informatica-i-comunicacions/ofimatica-i-internet/excel-91531/'
L_OPO = f'{BASE}/cursos-formacio/funcio-publica-oposicions/educacio/preparacio-92111/'
L_SENSE = f'{BASE}/cursos-formacio/sense%20categoria/angles-b-2-a-90038/'

SHOP = f'''<ul class="products">
<li class="item curs product type-product post-281031 status-publish product_cat-ofimatica-i-internet">
  <a href="{L_OK}"><h2>Excel</h2></a></li>
<li class="item curs product type-product post-281200 status-publish product_cat-educacio">
  <a href="{L_OPO}">Oposició</a></li>
<li class="item curs product type-product post-281300 status-publish">
  <a href="http://127.0.0.1:8080/cursos-formacio/x/y-1/">fora</a></li>
</ul>'''

PAGE = '''<html><body><article class="post-281031 product type-product product_cat-ofimatica-i-internet localitat-barcelona">
<h1>Excel &amp; Word avançat</h1>
<div class="cursos-meta alone dates"><div class="content">
  <p class="uppercase"><strong>Inici:</strong> 21/10/2026</p><p class="uppercase"><strong>Fi:</strong> 11/11/2026</p></div></div>
<div class="cursos-meta alone duration"><div class="content">30h</div></div>
<div class="cursos-meta alone modality"><div class="content">Teleformacio</div></div>
<div class="cursos-meta alone timetable"><div class="content">dimarts i dijous de 18:00 a 21:00 hores</div></div>
<div class="fpp-single-product-tab-information-wrapper">Aquest curs subvencionat proporcionarà...</div>
</article></body></html>'''

PAGE_SENSE = '''<html><body><article class="post-1 product localitat-a-determinar"><h1>Curs obert</h1>
<div class="cursos-meta alone duration"><div class="content">12h</div></div>
<div class="cursos-meta alone modality"><div class="content">Aula Virtual</div></div>
<div class="fpp-single-product-tab-information-wrapper">Curs per a persones interessades.</div></article></body></html>'''

ARXIU = '<h1 class="woocommerce-products-header__title page-title">{}</h1>'


def test_list_products():
    assert cc.list_products(SHOP) == [L_OK, L_OPO, 'http://127.0.0.1:8080/cursos-formacio/x/y-1/']


def test_from_link():
    assert cc.from_link(L_OK) == ('91531', 'informatica-i-comunicacions', 'ofimatica-i-internet')
    assert cc.from_link(L_SENSE) == ('90038', 'sense categoria', '')


def test_parse_page():
    d = cc.parse_page(PAGE)
    assert d['titol'] == 'Excel & Word avançat' and d['localitat'] == 'barcelona'
    assert (d['dataInici'], d['dataFi'], d['hores']) == ('2026-10-21', '2026-11-11', 30.0)
    assert d['modalitat'] == 'TELEFORMACIÓ' and d['horariText'].startswith('dimarts i dijous')
    assert d['subvencionat'] is True


def test_parse_page_sense_dates():
    d = cc.parse_page(PAGE_SENSE)
    assert (d['dataInici'], d['dataFi'], d['hores']) == (None, None, 12.0)
    assert d['modalitat'] == 'VIDEOCONFERÈNCIA' and d['subvencionat'] is False and d['horariText'] == ''
    assert d['localitat'] == 'a-determinar'


def test_normalize():
    c = cc.normalize(L_OK, cc.parse_page(PAGE), area='Ofimàtica i internet', municipi='Barcelona')
    assert c['idCurs'] == 'CCOO:91531' and c['font'] == 'ccoo' and c['tipus'] == 'Subvencionat'
    assert c['familiaCodi'] == 'IFC' and c['area'] == 'Ofimàtica i internet'
    assert c['municipi'] == 'Barcelona' and c['centre']['nom'] == 'Fundació Paco Puerto (CCOO)'
    assert c['fitxaUrl'] == L_OK and c['estat'] == ''


def test_normalize_sense_categoria():
    c = cc.normalize(L_SENSE, cc.parse_page(PAGE_SENSE), area='', municipi='')
    assert c['idCurs'] == 'CCOO:90038' and c['familiaCodi'] == 'FCO' and c['tipus'] == 'Altres'


def test_page_url_per_slug_conserva_la_codificacio():
    link = f'{BASE}/cursos-formacio/informatica-i-comunicacions/ofimatica-i-internet/actic-n1-%c2%b7-basic-92269/'
    assert cc.page_url(link) == f'{BASE}/?product=actic-n1-%c2%b7-basic-92269'


def test_es_fpo_exclou_oposicions_i_sindical():
    assert cc.es_fpo(L_OK) is True
    assert cc.es_fpo(L_OPO) is False
    assert cc.es_fpo(f'{BASE}/cursos-formacio/formacio-sindical/salut-laboral/x-1/') is False


class _Resp:
    is_redirect = False

    def __init__(self, text='', status=200):
        self.text, self.status_code = text, status

    def raise_for_status(self):
        if self.status_code >= 400:
            import requests
            raise requests.HTTPError(str(self.status_code))


class _Sess:
    def __init__(self):
        self.calls = []

    def get(self, url, headers=None, timeout=None, **kw):
        self.calls.append(url)
        pages = {
            cc.SHOP_URL: SHOP,
            f'{BASE}/?product=excel-91531': PAGE,
            f'{BASE}/localitat/barcelona/': ARXIU.format('Barcelona'),
            f'{BASE}/cursos/informatica-i-comunicacions/ofimatica-i-internet/': ARXIU.format('Ofimàtica i internet'),
        }
        return _Resp(pages[url]) if url in pages else _Resp(status=404)


def test_build_filtra_i_no_baixa_les_fitxes_excloses(monkeypatch):
    monkeypatch.setattr(cc, 'PAUSA_S', 0)
    sess = _Sess()
    out = cc.build_ccoo_cursos(session=sess)
    assert [c['idCurs'] for c in out] == ['CCOO:91531']
    assert (out[0]['municipi'], out[0]['area']) == ('Barcelona', 'Ofimàtica i internet')
    assert not any('preparacio-92111' in u for u in sess.calls)
    assert not any('127.0.0.1' in u for u in sess.calls)     # Pla 117: only the source's own host
    assert f'{cc.SHOP_URL}page/2/' in sess.calls               # pagination stops at the 404
