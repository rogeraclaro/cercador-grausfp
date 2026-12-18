"""Pla 101: pàgina pública per especialitat SEPE (/especialitat/<codi>), redirecció del codi antic,
especialitats retirades i sitemap."""
import json
import re
import xml.etree.ElementTree as ET
from datetime import date

import pytest

import app as app_module
import especialitat_page as ep
import sepe_retirades
from tests.test_grau_page import SITE, _setup

ESP = {'c': 'SSCE22', 't': 'TUTORIZACION EN TELEFORMACIÓN', 'tca': 'Tutorització en teleformació',
       'tm': 'Tutorización en teleformación', 'ca': None, 'sx': None, 'f': 'SSC', 'a': 'SSCE', 'n': 2,
       'm': 'Presencial y teleformación', 'h': 50.0, 'ct': None, 'vi': '2025-04-25', 'vf': '2030-04-25',
       'nc': 2, 'av': True}
PROGRAMA = {'objectiu': 'Adquirir los conocimientos para tutorizar.', 'moduls': [
    {'nom': 'Aprendizaje mediante teleformación', 'hores': 10}, {'nom': 'Herramientas', 'hores': 40}],
    'requisits_acces': [{'tipus': 'titulacio', 'text': 'Título de Graduado en ESO.'}],
    'tutories_presencials_h': 0, 'vinculacions': 'Orden TMS/369/2019.',
    'hores_presencial': None, 'hores_teleformacio': None}
CTX = {'familia': {'es': 'Servicios Socioculturales y a la Comunidad'}, 'area': {'es': 'Formación y educación'},
       'programa': PROGRAMA, 'ocupacions': [{'codi': '23291029', 'nom': 'Formadores de formación para el empleo'}],
       'baixat': '2026-11-20T10:00:00', 'id_sepe': True,
       'graus_familia': 'Servicios Socioculturales y a la Comunidad', 'retirada': None, 'indexable': True}


def _render(esp=None, today=date(2026, 12, 1), **ctx):
    return ep.render_especialitat(dict(ESP, **(esp or {})), dict(CTX, **ctx), SITE, today=today)


def test_amb_programa_es_indexable_i_ho_mostra_tot():
    body = _render()
    assert 'noindex' not in body
    assert f'<link rel="canonical" href="{SITE}/especialitat/SSCE22">' in body
    assert '<h1>Tutorización en teleformación</h1>' in body
    assert 'En catalán: <span lang="ca">Tutorització en teleformació</span>' in body
    assert 'No es un grado de FP ni da ningún título' in body
    for text in ('Adquirir los conocimientos para tutorizar.', 'Aprendizaje mediante teleformación',
                 '10 h', 'Título de Graduado en ESO.', 'Formadores de formación para el empleo',
                 'consultado el 20/11/2026', '/api/sepe/programa/SSCE22', 'Admite aula virtual'):
        assert text in body, text
    # Cap Course de schema.org: no dona cap títol oficial.
    assert 'application/ld+json' not in body
    assert 'data-report-espec="SSCE22"' in body


def test_share_image_is_the_spanish_one():
    body = _render()
    assert f'<meta property="og:image" content="{SITE}/og-image-es-v2.png">' in body
    assert '<meta property="og:image:height" content="330">' in body


def test_sense_programa_noindex():
    body = _render(programa=None, ocupacions=[], indexable=False)
    assert '<meta name="robots" content="noindex">' in body
    assert 'Todavía no hemos leído el programa' in body
    assert '/api/sepe/programa/SSCE22' in body       # el PDF del SEPE sí que hi és


def test_cursos_a_catalunya_nomes_si_n_hi_ha():
    assert 'index.html?mode=fpo&amp;esp=SSCE22' in _render()
    assert '2 cursos en Cataluña' in _render()
    assert 'mode=fpo' not in _render({'nc': 0})


def test_entitats_es_carreguen_amb_js_i_nomes_amb_id_del_sepe():
    body = _render()
    assert 'id="ent-btn" data-codi="SSCE22"' in body and '/api/sepe/entitats/' in body
    assert 'ent-btn' not in _render(id_sepe=False)


def test_enllac_als_graus_de_la_familia():
    assert '/index.html?familia=Servicios%20Socioculturales%20y%20a%20la%20Comunidad' in _render()
    assert 'Ver los grados de la familia' not in _render(graus_familia=None)


def test_avis_de_vigencia_quan_falten_menys_de_6_mesos():
    assert 'la vigencia acaba el 25/04/2030' not in _render()
    assert 'la vigencia acaba el 25/04/2030' in _render(today=date(2030, 1, 1))


def test_text_del_programa_escapat():
    body = _render(programa=dict(PROGRAMA, objectiu='<script>alert(1)</script>',
                                 moduls=[{'nom': '<img src=x onerror=1>', 'hores': 1}]),
                   ocupacions=[{'codi': '1', 'nom': '"><b>x</b>'}])
    assert '<script>alert(1)</script>' not in body and '&lt;script&gt;alert(1)&lt;/script&gt;' in body
    assert '<img src=x' not in body and '<b>x</b>' not in body


def test_sufix_i_competencia_transversal():
    body = _render({'sx': 'PO', 'ct': 'Competencias digitales', 'ca': 'FCOV0001'})
    assert 'Para personas ocupadas' in body and 'Competencia transversal: Competencias digitales' in body
    assert 'Código anterior' in body and 'FCOV0001' in body


def test_retirada_noindex_sense_canonical_ni_entitats():
    body = _render(retirada={'vist_per_ultim_cop': '2026-11-01', 'absent_des_de': '2026-11-08'}, indexable=False)
    assert '<meta name="robots" content="noindex">' in body and 'rel="canonical"' not in body
    assert 'Ya no está en el catálogo vigente' in body
    assert 'por última vez el 01/11/2026 y ya no estaba el 08/11/2026' in body
    assert 'ent-btn' not in body and 'data-report-espec' not in body


# ── registre de retirades ─────────────────────────────────────────────────────

def test_registre_de_retirades():
    old = [{'codi': 'A1'}, {'codi': 'B2', 'codiAntic': 'OLD2'}]
    reg = sepe_retirades.update({}, old, [{'codi': 'A1'}], '2026-11-01', date(2026, 11, 8))
    assert reg == {'B2': {'fila': {'codi': 'B2', 'codiAntic': 'OLD2'}, 'vist_per_ultim_cop': '2026-11-01',
                          'absent_des_de': '2026-11-08'}}
    assert sepe_retirades.find(reg, 'OLD2') is reg['B2']
    # Torna al catàleg → fora; passat un any → fora.
    assert sepe_retirades.update(reg, [{'codi': 'A1'}], [{'codi': 'A1'}, {'codi': 'B2'}], 'x', date(2026, 11, 15)) == {}
    assert sepe_retirades.update(reg, [], [], 'x', date(2027, 11, 9)) == {}
    assert sepe_retirades.update(reg, [], [], 'x', date(2027, 11, 8)) == reg


# ── rutes i sitemap ───────────────────────────────────────────────────────────

SEPE_ROWS = [
    {'codi': 'SSCE22', 'codiAntic': None, 'idSepe': 1, 'titol_es': 'TUTORIZACION EN TELEFORMACIÓN',
     'titol_mostra': 'Tutorización en teleformación', 'versio': 2, 'familia_es': 'SERVICIOS SOCIOCULTURALES',
     'area_es': 'FORMACIÓN', 'familia_codi': 'SSC', 'area_codi': 'SSCE', 'nivell': 2, 'modalitat': 'Teleformación',
     'hores': 50.0, 'vigenciaInici': '2025-04-25', 'vigenciaFi': '2030-04-25'},
    {'codi': 'CTRC0001', 'codiAntic': 'FCOV0001', 'idSepe': 2, 'titol_es': 'COMPETENCIA DIGITAL',
     'titol_mostra': 'Competencia digital', 'versio': 1, 'familia_es': None, 'area_es': None,
     'competenciaTransversal': 'Competencias digitales', 'nivell': 1, 'hores': 30.0},
]
PROGRAMES = {'SSCE22': {'versio': 2, 'baixat': '2026-11-20T10:00:00', 'programa': PROGRAMA, 'ocupacions': []},
             'CTRC0001': {'versio': 0, 'baixat': '2026-11-20', 'programa': PROGRAMA, 'ocupacions': []}}  # versió vella


@pytest.fixture
def client(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    (tmp_path / 'sepe_especs.json').write_text(json.dumps(SEPE_ROWS), encoding='utf-8')
    (tmp_path / 'sepe_programes.json').write_text(json.dumps(PROGRAMES), encoding='utf-8')
    (tmp_path / 'sepe_retirades.json').write_text(json.dumps({'IFCT0099': {
        'fila': {'codi': 'IFCT0099', 'codiAntic': 'IFCT99', 'titol_es': 'RETIRADA', 'hores': 10},
        'vist_per_ultim_cop': '2026-11-01', 'absent_des_de': '2026-11-08'}}), encoding='utf-8')
    monkeypatch.setattr(app_module, '_title_overrides', lambda: {})
    app_module.app.config['TESTING'] = True
    with app_module.app.test_client() as c:
        yield c


def test_ruta_especialitat_vigent(client):
    resp = client.get('/api/especialitat/SSCE22')
    assert resp.status_code == 200 and resp.mimetype == 'text/html'
    body = resp.get_data(as_text=True)
    assert 'Adquirir los conocimientos para tutorizar.' in body and 'noindex' not in body


def test_programa_d_una_versio_antiga_no_es_mostra(client):
    body = client.get('/api/especialitat/CTRC0001').get_data(as_text=True)
    assert 'Todavía no hemos leído el programa' in body and 'noindex' in body


def test_codi_antic_redirigeix_301(client):
    resp = client.get('/api/especialitat/FCOV0001')
    assert resp.status_code == 301 and resp.headers['Location'].endswith('/especialitat/CTRC0001')
    resp = client.get('/api/especialitat/IFCT99')       # codi antic d'una retirada
    assert resp.status_code == 301 and resp.headers['Location'].endswith('/especialitat/IFCT0099')


def test_retirada_410_i_desconeguda_404(client):
    resp = client.get('/api/especialitat/IFCT0099')
    assert resp.status_code == 410 and 'Ya no está en el catálogo vigente' in resp.get_data(as_text=True)
    assert client.get('/api/especialitat/XXXX9999').status_code == 404


def test_sitemap_nomes_les_que_tenen_programa_vigent(client):
    root = ET.fromstring(client.get('/api/sitemap.xml').data)
    ns = {'s': 'http://www.sitemaps.org/schemas/sitemap/0.9'}
    esp = {u.find('s:loc', ns).text: u.find('s:lastmod', ns).text for u in root.findall('s:url', ns)
           if '/especialitat/' in u.find('s:loc', ns).text}
    assert esp == {f'{SITE}/especialitat/SSCE22': '2026-11-20'}
    assert all(re.fullmatch(r'\d{4}-\d{2}-\d{2}', d) for d in esp.values())


def test_el_refresc_registra_les_retirades(tmp_path):
    from scrapers import pipeline
    pipeline._record_sepe_retirades(str(tmp_path), [{'codi': 'A1'}, {'codi': 'B2'}], [{'codi': 'A1'}],
                                    1793577600.0)
    reg = sepe_retirades.load(str(tmp_path / sepe_retirades.REGISTRY_FILE))
    assert list(reg) == ['B2'] and reg['B2']['absent_des_de'] == date.today().isoformat()
    assert reg['B2']['vist_per_ultim_cop'] == date.fromtimestamp(1793577600.0).isoformat()


def test_boto_compartir_nomes_si_hi_ha_url_canonica():
    # Pla 118: a live speciality can be shared; a retired one (no canonical URL) cannot.
    assert f'data-share-url="{SITE}/especialitat/SSCE22"' in _render()
    retirada = _render(retirada={'vist_per_ultim_cop': '2026-11-01', 'absent_des_de': '2026-11-08'}, indexable=False)
    assert 'data-share-url' not in retirada and 'share.js' not in retirada
