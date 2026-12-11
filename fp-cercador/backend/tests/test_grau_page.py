"""
test_grau_page.py — Pàgines públiques per grau, famílies, sitemap i robots (Pla 077).

/api/grau/<ref>, /api/familia/<prefix>, /api/families, /api/sitemap.xml i
/api/robots.txt (nginx hi reescriu /grau/…, /familia/…, /families, /sitemap.xml
i /robots.txt). Fitxers aïllats a tmp_path.
"""
import json
import re
import xml.etree.ElementTree as ET

import pytest

import app as app_module
import grau_page

SITE = 'https://example.test'
FAM = 'Administración y Gestión'
IMA = 'Instalación y Mantenimiento'
IEX = 'Industrias Extractivas'

URL_D = 'https://www.todofp.es/que-estudiar/familias-profesionales/administracion-gestion/servicios-administrativos.html'
URL_E = 'https://www.todofp.es/que-estudiar/familias-profesionales/administracion-gestion/ce-gestion-digital.html'


def _rec(id_, codigo, grado, denominacion, familia=FAM, nivel=1, plan_antiguo=False,
         ficha_url=None, observaciones=''):
    r = {'id': id_, 'codigo': codigo, 'grado': grado, 'denominacion': denominacion,
         'familia': familia, 'nivel': nivel, 'plan_antiguo': plan_antiguo,
         'observaciones': observaciones}
    if ficha_url:
        r['ficha_url'] = ficha_url
    return r


OFERTES = [
    # LOMLOE: A → B → C → D
    _rec(1, 'ADG_A_3001_01', 'A', 'Preparación de los equipos'),
    _rec(2, 'ADG_B_3001', 'B', 'Tratamiento informático de datos'),
    _rec(3, 'ADG_C_001_3B', 'C', 'Actividades de grabación de datos',
         observaciones='Requiere <b>ESO</b>'),
    _rec(4, None, 'D', 'Título Profesional Básico en Servicios Administrativos', ficha_url=URL_D),
    _rec(5, None, 'E', 'Curso de especialización en Gestión digital (Acceso GM)', nivel=None,
         ficha_url=URL_E),
    # LOE (pla antic): A → B → C
    _rec(10, 'UF0510', 'A', 'Procesadores de textos', plan_antiguo=True),
    _rec(11, 'MF0973_1', 'B', 'Grabación de datos', plan_antiguo=True),
    _rec(12, 'ADGG0408', 'C', 'Operaciones auxiliares de servicios administrativos',
         plan_antiguo=True),
    # Codi repetit a dues famílies → ref amb ~
    _rec(20, 'UF0620', 'A', 'Replanteo de redes', familia=IMA, plan_antiguo=True),
    _rec(21, 'UF0620', 'A', 'Replanteo de redes', familia=IEX, plan_antiguo=True),
    # Dades hostils
    _rec(30, 'ADG_B_3999', 'B', '<script>alert(1)</script> & "cometes"'),
]
A_LOE_PARES = {'UF0510': ['MF0973_1']}
BC_LOE = {'ADGG0408': ['UC0973_1', 'UC9999_1']}
# Pla 107: MF0973_1 amb UC llegida, MF0974_1 amb una errada corregida i MF0971_1 sense UC llegida.
C_LOE_ESTRUCTURA = {'ADGG0408': {'total_h': 430, 'mp': None, 'mf': [
    {'codigo': 'MF0973_1', 'h': 90, 'ufs': [], 'uc': 'UC0973_1'},
    {'codigo': 'MF0974_1', 'h': 90, 'ufs': [], 'uc': 'UC0974_1', 'uc_font': 'UC974_1'},
    {'codigo': 'MF0971_1', 'h': 90, 'ufs': []}]}}
C_LOE_UCS = {'ADGG0408': {'ucs': ['UC0973_1', 'UC0974_1', 'UC0971_1'], 'font': {}}}
BC_LOMLOE = {'ADG_C_001_3B': ['ADG_B_3001']}
B_CONTINGUT = {
    'ADG_B_3001': {
        'ecp': [{'codigo': 'ECP0973_1', 'text': 'Introducir datos y textos en terminales'}],
        'ra': [{'codigo': 'ADG_RA_3001_01', 'text': 'Prepara los equipos y materiales'}],
    },
}
D_MODULOS = {'4': {'modulos': [{'num': None, 'name': 'Técnicas administrativas básicas'},
                               {'num': None, 'name': 'Archivo y comunicación'}]}}
CE_ACCES = {'5': {'d_ids': [4], 'unmatched': ['Título de Técnico en Gestión (LOGSE)']}}
OCUPACIONES = [
    {'ocupacio': 'Grabadores de datos', 'norm': 'grabadores de datos', 'grado': 'C',
     'codigo': 'ADG_C_001_3B', 'id': 3, 'denominacion': 'x', 'ficha_url': None, 'familia': FAM},
    {'ocupacio': 'Auxiliar administrativo', 'norm': 'auxiliar administrativo', 'grado': 'D',
     'codigo': None, 'id': 999, 'denominacion': 'x', 'ficha_url': URL_D, 'familia': FAM},
]
CENTRES = [
    {'id': 'C1', 'nombre': 'INSTITUTO SECRETO UNO', 'ccaa': 'CATALUÑA'},
    {'id': 'C2', 'nombre': 'INSTITUTO SECRETO DOS', 'ccaa': 'CATALUÑA'},
    {'id': 'C3', 'nombre': 'INSTITUTO SECRETO TRES', 'ccaa': 'PAÍS VASCO'},
]
OFERTA_CENTRES = {'ADG_C_001_3B': ['C1', 'C2', 'C3'], 'ADGG0408': ['C1']}

FILES = {
    'DATA_PATH': ('ofertes.json', OFERTES),
    'A_LOE_PARES_PATH': ('a_loe_pares.json', A_LOE_PARES),
    'BC_LOE_PATH': ('bc_loe.json', BC_LOE),
    'C_LOE_ESTRUCTURA_PATH': ('c_loe_estructura.json', C_LOE_ESTRUCTURA),
    'C_LOE_UCS_PATH': ('c_loe_ucs.json', C_LOE_UCS),
    'BC_LOMLOE_PATH': ('bc_lomloe.json', BC_LOMLOE),
    'B_CONTINGUT_PATH': ('b_contingut.json', B_CONTINGUT),
    'D_MODULOS_PATH': ('d_modulos.json', D_MODULOS),
    'CE_ACCES_PATH': ('ce_acces.json', CE_ACCES),
    'OCUPACIONES_PATH': ('ocupaciones.json', OCUPACIONES),
    '_CENTRES_PATH': ('centres.json', CENTRES),
    '_OFERTA_CENTRES_PATH': ('oferta_centres.json', OFERTA_CENTRES),
}
OPTIONAL = ['B_CONTINGUT_PATH', 'D_MODULOS_PATH', 'CE_ACCES_PATH', 'OCUPACIONES_PATH',
            'BC_LOE_PATH', 'BC_LOMLOE_PATH', 'A_LOE_PARES_PATH', '_CENTRES_PATH',
            'C_LOE_ESTRUCTURA_PATH', 'C_LOE_UCS_PATH',
            '_OFERTA_CENTRES_PATH']


def _reset_caches(monkeypatch):
    for name in ('_itinerary_index_cache', '_a_loe_pares_cache', '_bc_lomloe_cache',
                 '_d_modulos_cache', '_b_contingut_cache', '_bc_loe_inverse_cache'):
        monkeypatch.setattr(app_module, name, {'mtime': None, 'index': None})
    monkeypatch.setattr(app_module, '_ocupaciones_cache', {'mtime': None, 'entries': None})
    monkeypatch.setattr(app_module, '_json_dict_cache', {})
    for name in ('_cd_lomloe_cache', '_itinerary_graph_cache', '_catalog_cache',
                 '_effective_oc_cache', '_seo_cache'):
        monkeypatch.setattr(app_module, name, {'key': None, 'data': None})
    monkeypatch.setattr(app_module, '_centres_index', None)
    monkeypatch.setattr(app_module, '_oferta_centres', None)


def _setup(tmp_path, monkeypatch, skip=()):
    for attr, (name, content) in FILES.items():
        p = tmp_path / name
        if attr not in skip:
            p.write_text(json.dumps(content), encoding='utf-8')
        monkeypatch.setattr(app_module, attr, str(p))
    monkeypatch.setattr(app_module, 'CICLOS_PATH', str(tmp_path / 'ciclos_fp.json'))
    # Pla 088: les pàgines de família llegeixen l'historial i els cursos FPO
    monkeypatch.setattr(app_module.history, 'HISTORY_PATH', str(tmp_path / 'refresh_history.json'))
    for attr, name in (('SOC_CURSOS_PATH', 'soc_cursos.json'), ('SOC_ESPECS_PATH', 'soc_especs.json'),
                       ('EXT_CURSOS_PATH', 'ext_cursos.json')):
        monkeypatch.setattr(app_module, attr, str(tmp_path / name))
    for cache in ('_soc_cursos_cache', '_soc_especs_cache', '_ext_cursos_cache'):
        monkeypatch.setattr(app_module, cache, {'mtime': None, 'index': None})
    # Pla 101: el sitemap hi suma les especialitats SEPE; mai les de backend/data.
    for attr, name in (('SEPE_ESPECS_PATH', 'sepe_especs.json'), ('SEPE_PROGRAMES_PATH', 'sepe_programes.json'),
                       ('SEPE_RETIRADES_PATH', 'sepe_retirades.json')):
        monkeypatch.setattr(app_module, attr, str(tmp_path / name))
    monkeypatch.setattr(app_module, '_sepe_especs_cache', {'mtime': None, 'index': None})
    monkeypatch.setattr(app_module, '_sepe_programes_cache', {'mtime': None, 'data': None})
    # Pla 113: equivalències dels certificats derogats; sense fitxer, cap (mai les de backend/data).
    monkeypatch.setattr(app_module, 'C_EQUIVALENCIES_PATH', str(tmp_path / 'c_equivalencies.json'))
    monkeypatch.setattr(app_module, '_equivalencies_cache', {'mtime': None, 'data': []})
    monkeypatch.setattr(app_module, 'FUNDAE_CURSOS_PATH', str(tmp_path / 'fundae_cursos.json'))  # Pla 110
    monkeypatch.setattr(app_module, '_fundae_cache', {'mtime': None, 'data': None})
    for cache in ('_sepe_index_cache', '_sepe_llista_cache', '_soc_espec_index_cache'):
        monkeypatch.setattr(app_module, cache, {'key': None, 'data': None})
    monkeypatch.setattr(app_module, '_fpo_agenda_cache', {})
    monkeypatch.setattr(app_module, '_fpo_today', lambda: '2026-11-15')
    monkeypatch.setattr(app_module, 'SITE_URL', SITE)
    _reset_caches(monkeypatch)


@pytest.fixture
def client(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    app_module.app.config['TESTING'] = True
    with app_module.app.test_client() as c:
        yield c


def _page(client, ref):
    resp = client.get(f'/api/grau/{ref}')
    assert resp.status_code == 200, resp.get_data(as_text=True)[:300]
    assert resp.mimetype == 'text/html'
    return resp.get_data(as_text=True)


def _json_ld(body):
    m = re.search(r'<script type="application/ld\+json">(.*?)</script>', body, re.S)
    assert m, 'sense JSON-LD'
    return json.loads(m.group(1))


# ---------------------------------------------------------------------------
# Pàgina de grau: 404, escapament, metadades
# ---------------------------------------------------------------------------

@pytest.mark.parametrize('ref', ['NO_EXISTEIX', '..%2Fapp', 'a%3Cb', 'x' * 200])
def test_ref_desconegut_dona_404_html(client, ref):
    resp = client.get(f'/api/grau/{ref}')
    assert resp.status_code == 404
    assert resp.mimetype == 'text/html'
    body = resp.get_data(as_text=True)
    assert '<html lang="es">' in body
    assert 'noindex' in body
    assert '<script>alert' not in body


def test_denominacio_hostil_s_escapa(client):
    body = _page(client, 'ADG_B_3999')
    assert '<script>alert(1)</script>' not in body
    assert '&lt;script&gt;alert(1)&lt;/script&gt; &amp; &quot;cometes&quot;' in body
    # El JSON-LD no pot tancar el <script> i ha de seguir sent JSON vàlid.
    ld = _json_ld(body)
    assert ld['name'] == '<script>alert(1)</script> & "cometes"'


def test_observacions_s_escapen(client):
    body = _page(client, 'ADG_C_001_3B')
    assert 'Requiere &lt;b&gt;ESO&lt;/b&gt;' in body
    assert '<b>ESO</b>' not in body


def test_metadades_canonical_og_i_titol(client):
    body = _page(client, 'UF0620~IMA')
    url = f'{SITE}/grau/UF0620~IMA'
    assert f'<link rel="canonical" href="{url}">' in body
    assert f'<meta property="og:url" content="{url}">' in body
    assert '<title>Replanteo de redes — Grado A de FP | GrausFP</title>' in body
    assert re.search(r'<meta name="description" content="[^"]{40,}">', body)
    assert '<html lang="es">' in body


def test_json_ld_course(client):
    ld = _json_ld(_page(client, 'ADG_C_001_3B'))
    assert ld['@context'] == 'https://schema.org'
    assert ld['@type'] == 'Course'
    assert ld['name'] == 'Actividades de grabación de datos'
    assert ld['courseCode'] == 'ADG_C_001_3B'
    assert ld['url'] == f'{SITE}/grau/ADG_C_001_3B'
    assert ld['provider']['name']


def test_etiquetes_grau_nivell_familia_codi_i_pla_antic(client):
    body = _page(client, 'ADGG0408')
    assert 'Grado C' in body
    assert 'Nivel 1' in body
    assert FAM in body
    assert 'ADGG0408' in body
    assert 'Plan antiguo' in body
    assert 'Plan antiguo' not in _page(client, 'ADG_C_001_3B')


def test_paragraf_explicatiu_per_grau(client):
    assert 'acreditación parcial de competencia' in _page(client, 'ADG_A_3001_01')
    assert 'certificado de competencia' in _page(client, 'ADG_B_3001')
    assert 'certificado profesional' in _page(client, 'ADG_C_001_3B')
    assert 'ciclo formativo' in _page(client, 'administracion-gestion~servicios-administrativos')
    assert 'curso de especialización' in _page(client, 'administracion-gestion~ce-gestion-digital')


# ---------------------------------------------------------------------------
# Contingut específic de cada grau
# ---------------------------------------------------------------------------

def test_b_mostra_competencies_i_resultats(client):
    body = _page(client, 'ADG_B_3001')
    assert 'Introducir datos y textos en terminales' in body
    assert 'ECP0973_1' in body
    assert 'Prepara los equipos y materiales' in body


def test_a_mostra_el_seu_resultat_d_aprenentatge(client):
    body = _page(client, 'ADG_A_3001_01')
    assert 'Prepara los equipos y materiales' in body


def test_c_pla_antic_mostra_els_moduls_amb_la_uc_llegida(client):
    body = _page(client, 'ADGG0408')
    assert '<h2>Módulos formativos y unidades de competencia</h2>' in body
    assert ('<li><span class="code">MF0973_1</span>Grabación de datos · <span class="code">UC0973_1</span></li>'
            in body)
    assert '<span class="code">UC0974_1</span> (en el anexo: UC974_1)' in body
    assert '<li><span class="code">MF0971_1</span></li>' in body   # sense UC llegida: sense UC
    assert 'UC0971_1' not in body and 'UC9999_1' not in body     # cap codi de bc_loe.json (deduït)


def test_c_pla_antic_sense_estructura_mostra_els_moduls_b_sense_uc(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch, skip=['C_LOE_ESTRUCTURA_PATH'])
    with app_module.app.test_client() as c:
        body = c.get('/api/grau/ADGG0408').get_data(as_text=True)
    assert '<li><span class="code">MF0973_1</span>Grabación de datos</li>' in body
    assert 'UC0973_1' not in body and 'UC9999_1' not in body


def test_d_mostra_moduls(client):
    body = _page(client, 'administracion-gestion~servicios-administrativos')
    assert 'Técnicas administrativas básicas' in body
    assert 'Archivo y comunicación' in body
    assert 'Grado básico' in body


def test_e_mostra_els_d_que_hi_donen_acces(client):
    body = _page(client, 'administracion-gestion~ce-gestion-digital')
    assert 'href="/grau/administracion-gestion~servicios-administrativos"' in body
    assert 'Título de Técnico en Gestión (LOGSE)' in body


def test_ocupacions_relacionades(client):
    assert 'Grabadores de datos' in _page(client, 'ADG_C_001_3B')
    assert 'Auxiliar administrativo' in _page(
        client, 'administracion-gestion~servicios-administrativos')


# ---------------------------------------------------------------------------
# Centres (agregats, sense noms) i itinerari
# ---------------------------------------------------------------------------

def test_centres_agregats_per_comunitat_sense_noms(client):
    body = _page(client, 'ADG_C_001_3B')
    assert 'data-centres-total="3"' in body
    assert 'Cataluña' in body and 'País Vasco' in body
    assert 'SECRETO' not in body
    assert 'href="/index.html?ref=ADG_C_001_3B"' in body


def test_centres_sense_compte(client):
    body = _page(client, 'ADG_C_001_3B')
    m = re.search(r'<section data-centres-total="\d+">.*?</section>', body, re.DOTALL)
    assert m
    assert 'está en el buscador' in m.group(0)
    assert 'cuenta' not in m.group(0)


def test_centres_d_a_i_b_coincideixen_amb_el_cercador(client):
    counts = client.get('/api/centres/count').get_json()
    assert counts['ADG_A_3001_01'] == 3  # heretats del C via el B
    assert f'data-centres-total="{counts["ADG_A_3001_01"]}"' in _page(client, 'ADG_A_3001_01')
    assert f'data-centres-total="{counts["ADG_B_3001"]}"' in _page(client, 'ADG_B_3001')


def test_grau_sense_centres(client):
    body = _page(client, 'administracion-gestion~ce-gestion-digital')
    assert 'data-centres-total="0"' in body


def test_enllac_per_comparar_amb_un_altre_grau(client):
    assert 'href="/index.html?compara=ADG_C_001_3B">Comparar con otro grado</a>' in _page(client, 'ADG_C_001_3B')
    assert 'href="/index.html?compara=UF0620~IEX"' in _page(client, 'UF0620~IEX')


def test_veins_de_l_itinerari_enllacen_a_les_seves_pagines(client):
    body = _page(client, 'ADG_C_001_3B')
    assert 'href="/grau/ADG_B_3001"' in body
    assert 'href="/itinerari.html?grado=C&amp;ref=ADG_C_001_3B"' in body
    body_a = _page(client, 'ADG_A_3001_01')
    assert 'href="/grau/ADG_B_3001"' in body_a


def test_fitxa_oficial_sense_enllac_directe(client):
    body = _page(client, 'ADG_C_001_3B')
    assert 'Ficha oficial disponible con una cuenta gratuita' in body
    assert 'ficha-redirect' not in body
    assert 'todofp.es/buscador' not in body
    body_d = _page(client, 'administracion-gestion~servicios-administrativos')
    assert URL_D not in body_d


def test_ref_amb_titlla_i_enllacos_absoluts(client):
    body = _page(client, 'UF0620~IEX')
    assert 'href="/site.css' in body
    assert 'src="/i18n.js?v=' in body
    assert f'<link rel="canonical" href="{SITE}/grau/UF0620~IEX">' in body
    assert 'href="/familia/IEX"' in body
    assert '<base href="/">' in body  # footer.js i auth.js fan servir enllaços relatius


def test_topbar_es_la_compartida(client):
    body = _page(client, 'UF0620~IEX')
    # topbar.js draws the links (Centres included) and the language menu into these placeholders
    assert '<nav class="topbar-nav" id="topbar-nav"' in body
    assert '<div class="lang-menu" id="lang-menu"></div>' in body
    assert '<script src="/topbar.js?v=1"></script>' in body
    assert 'lang-selector' not in body
    assert '/site.css?v=7"' in body
    assert '/i18n.js?v=20261225"' in body


CENTRES_SEARCH = 'centres.grausfp.es/es/search'


def test_grau_c_enllaca_als_centres_acreditats(client):
    body = _page(client, 'ADG_C_001_3B')
    anchor = ('<a class="btn" href="https://centres.grausfp.es/es/search?cert=ADG_C_001_3B" '
              'data-lang-href="https://centres.grausfp.es/" '
              'data-lang-suffix="/search?cert=ADG_C_001_3B" target="_blank" rel="noopener">'
              'Centros acreditados</a>')
    assert body.count(anchor) == 1
    assert body.count(CENTRES_SEARCH) == 1
    assert 'href="/index.html?ref=ADG_C_001_3B">Ver los centros</a>' in body


def test_altres_graus_no_enllacen_als_centres_acreditats(client):
    for ref in ('ADG_A_3001_01', 'ADG_B_3001',
                'administracion-gestion~servicios-administrativos'):
        assert CENTRES_SEARCH not in _page(client, ref), ref
    assert CENTRES_SEARCH not in grau_page._centres_html({'ref': 'X_C_1', 'grado': 'C'},
                                                         {'total': 0})


def test_enllac_centres_acreditats_escapa_la_ref():
    h = grau_page._centres_html({'ref': 'X C&1', 'grado': 'C'}, {'total': 1})
    assert 'href="https://centres.grausfp.es/es/search?cert=X%20C%261"' in h
    assert 'data-lang-suffix="/search?cert=X%20C%261"' in h
    attrs = re.findall(r'(?:href|data-lang-href|data-lang-suffix)="([^"]*)"', h)
    assert attrs and all(' ' not in v and '&' not in v for v in attrs)


def test_falten_indexs_opcionals_i_la_pagina_surt_igual(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch, skip=OPTIONAL)
    with app_module.app.test_client() as c:
        for ref in ('ADG_A_3001_01', 'ADG_B_3001', 'ADGG0408',
                    'administracion-gestion~servicios-administrativos',
                    'administracion-gestion~ce-gestion-digital'):
            resp = c.get(f'/api/grau/{ref}')
            assert resp.status_code == 200, ref
            assert 'data-centres-total="0"' in resp.get_data(as_text=True)


def test_sense_ofertes_dona_503(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch, skip=['DATA_PATH'])
    with app_module.app.test_client() as c:
        resp = c.get('/api/grau/ADG_B_3001')
        assert resp.status_code == 503
        assert resp.mimetype == 'text/html'


# ---------------------------------------------------------------------------
# Famílies, sitemap, robots, capçaleres
# ---------------------------------------------------------------------------

def test_pagina_de_familia_agrupa_per_grau(client):
    resp = client.get('/api/familia/ADG')
    assert resp.status_code == 200 and resp.mimetype == 'text/html'
    body = resp.get_data(as_text=True)
    assert FAM in body
    for ref in ('ADG_A_3001_01', 'ADG_B_3001', 'ADGG0408',
                'administracion-gestion~servicios-administrativos'):
        assert f'href="/grau/{ref}"' in body
    assert 'href="/grau/UF0620~IMA"' not in body
    assert body.index('Grado A') < body.index('Grado B') < body.index('Grado C')
    assert f'<link rel="canonical" href="{SITE}/familia/ADG">' in body
    assert '&lt;script&gt;' in body and '<script>alert' not in body


@pytest.mark.parametrize('prefix', ['ZZZ', 'MF', 'adg', '%3Cx%3E'])
def test_familia_desconeguda_dona_404(client, prefix):
    resp = client.get(f'/api/familia/{prefix}')
    assert resp.status_code == 404
    assert resp.mimetype == 'text/html'


def test_llista_de_families(client):
    resp = client.get('/api/families')
    assert resp.status_code == 200
    body = resp.get_data(as_text=True)
    for prefix in ('ADG', 'IMA', 'IEX'):
        assert f'href="/familia/{prefix}"' in body
    assert f'<link rel="canonical" href="{SITE}/families">' in body


# ---------------------------------------------------------------------------
# Pla 088: pàgines de família enriquides
# ---------------------------------------------------------------------------

def _familia(client, prefix='ADG'):
    resp = client.get(f'/api/familia/{prefix}')
    assert resp.status_code == 200
    return resp.get_data(as_text=True)


def _fresh(monkeypatch):
    """Les dades derivades es refan: s'han escrit fitxers nous després del _setup."""
    for name in ('_seo_cache',):
        monkeypatch.setattr(app_module, name, {'key': None, 'data': None})
    monkeypatch.setattr(app_module, '_fpo_agenda_cache', {})
    for cache in ('_soc_cursos_cache', '_soc_especs_cache', '_ext_cursos_cache'):
        monkeypatch.setattr(app_module, cache, {'mtime': None, 'index': None})


def test_familia_resum_en_xifres_i_boto_de_cerca(client):
    body = _familia(client)
    for g, n in (('A', 2), ('B', 3), ('C', 2), ('D', 1), ('E', 1)):
        assert f'<a href="#grado-{g}"><span class="num">{n}</span>' in body
        assert f'<section id="grado-{g}">' in body
    # C1 imparteix dos graus de la família: compta un cop
    assert '<strong>3</strong> centros la imparten en <strong>2</strong> comunidades autónomas.' in body
    assert 'Catálogo actualizado el ' in body
    assert 'href="/index.html?familia=Administraci%C3%B3n%20y%20Gesti%C3%B3n">Buscar en esta familia</a>' in body
    assert body.index('fam-stats') < body.index('id="grado-A"')


def test_familia_centres_per_comunitat(client):
    body = _familia(client)
    assert '<h2>Centros por comunidad autónoma</h2>' in body
    assert body.index('<td>Cataluña</td><td class="n">2</td>') < body.index('<td>País Vasco</td><td class="n">1</td>')
    assert 'INSTITUTO SECRETO' not in body


def test_familia_sortides_professionals_amb_enllac_al_mode_ocupacio(client):
    body = _familia(client)
    assert '<h2>Salidas profesionales</h2>' in body      # totes surten un sol cop: no són «las más frecuentes»
    assert 'href="/index.html?mode=ocupacio&amp;q=Grabadores%20de%20datos">Grabadores de datos</a>' in body
    assert 'href="/index.html?mode=ocupacio&amp;q=Auxiliar%20administrativo">Auxiliar administrativo</a>' in body


def test_familia_sortides_mes_frequents_quan_alguna_es_repeteix():
    recs = [dict(r, ref=f'r{i}') for i, r in enumerate(OFERTES) if r['familia'] == FAM]
    stats = {'per_grado': {}, 'ocupacions': [('Recepcionista', 3), ('Telefonista', 1)]}
    body = grau_page.render_familia(FAM, 'ADG', recs, SITE, stats=stats)
    assert '<h2>Salidas profesionales más frecuentes</h2>' in body
    assert body.index('Recepcionista</a>') < body.index('Telefonista</a>')


def test_familia_novetats_de_l_historial(client, tmp_path, monkeypatch):
    assert '<h2>Novedades</h2>' not in _familia(client)       # sense historial, el bloc no surt
    history = [{'ts': '2026-11-08T09:00:00+00:00', 'changes': {
        'new_by_grado': {'B': ['Tratamiento informático de datos'], 'D': ['Técnico <b>nuevo</b>']},
        'new_by_grado_meta': {'B': [{'denominacio': 'Tratamiento informático de datos', 'familia': FAM, 'nivel': 1}],
                              'D': [{'denominacio': 'Técnico <b>nuevo</b>', 'familia': FAM, 'nivel': 2},
                                    {'denominacio': 'De otra familia', 'familia': IMA, 'nivel': 2}]},
        'removed_by_grado': {'A': ['UC retirada']},
        'removed_by_grado_meta': {'A': [{'denominacio': 'UC retirada', 'familia': FAM, 'nivel': 1}]}}}]
    (tmp_path / 'refresh_history.json').write_text(json.dumps(history), encoding='utf-8')
    _fresh(monkeypatch)
    body = _familia(client)
    assert '<h2>Novedades</h2>' in body
    assert '<time datetime="2026-11-08">08/11/2026</time>' in body
    # una alta que encara és al catàleg enllaça a la seva pàgina; la resta, només text escapat
    assert '<span class="kind">Alta</span><span class="g">Grado B</span> <a href="/grau/ADG_B_3001">' in body
    assert 'Técnico &lt;b&gt;nuevo&lt;/b&gt;' in body and '<b>nuevo</b>' not in body
    assert '<span class="kind out">Baja</span><span class="g">Grado A</span> UC retirada' in body
    assert 'De otra familia' not in body
    assert '<h2>Novedades</h2>' not in _familia(client, 'IEX')


def test_familia_cursos_fpo_que_comencen_aviat(client, tmp_path, monkeypatch):
    assert 'Cursos FPO que empiezan pronto' not in _familia(client)   # sense cursos, el bloc no surt

    def _curs(id_, inici, fam='ADG', titol='Ofimática <i>avanzada</i>'):
        return {'idCurs': id_, 'titol': {'ca': titol, 'es': titol}, 'familia': {'codi': fam, 'desc': {}},
                'especialitat': {'codi': 'ADGG0408'}, 'modalitat': 'PRESENCIAL', 'dataInici': inici,
                'municipi': 'SANT FELIU DE LLOBREGAT', 'centre': {'nom': 'Centre U'}}

    cursos = [_curs(f'26/{i}', f'2026-12-{i + 1:02d}') for i in range(8)]
    cursos += [_curs('fora', '2027-02-01'), _curs('altra', '2026-11-20', fam='SAN', titol='Curs de sanitat')]
    (tmp_path / 'soc_cursos.json').write_text(json.dumps(cursos), encoding='utf-8')
    _fresh(monkeypatch)
    body = _familia(client)
    assert '<h2>Cursos FPO que empiezan pronto (Cataluña)</h2>' in body
    assert body.count('fitxa-curs.html?codi_curso_seleccionado=26/') == 6
    assert 'Se muestran 6 de 8 cursos.' in body
    assert 'Ofimática &lt;i&gt;avanzada&lt;/i&gt;' in body and '<i>avanzada</i>' not in body
    assert '<time datetime="2026-12-01">01/12/2026</time>' in body
    assert '<span class="g">Sant Feliu de Llobregat</span>' in body
    assert 'Curs de sanitat' not in body and 'codi_curso_seleccionado=fora' not in body
    assert 'href="/index.html?mode=fpo&amp;vista=agenda">Ver todos los cursos</a>' in body


def test_familia_petita_queda_amb_els_blocs_que_te(client):
    """IEX té un sol grau, sense centres, ocupacions, novetats ni cursos."""
    body = _familia(client, 'IEX')
    assert '<a href="#grado-A"><span class="num">1</span>' in body
    assert 'Buscar en esta familia' in body
    for absent in ('centros la imparten', 'centro la imparte', 'Salidas profesionales', 'Centros por comunidad',
                   'Cursos FPO', 'Novedades'):
        assert absent not in body
    assert 'href="/grau/UF0620~IEX"' in body


def test_render_familia_sense_stats_pinta_com_abans():
    recs = [r for r in OFERTES if r['familia'] == IEX]
    for r in recs:
        r.setdefault('ref', 'UF0620~IEX')
    body = grau_page.render_familia(IEX, 'IEX', recs, SITE)
    assert 'fam-stats"' not in body and 'Buscar en esta familia' not in body
    assert '<section id="grado-A">' in body


def test_llista_de_families_amb_el_desglossament_per_lletra(client):
    body = client.get('/api/families').get_data(as_text=True)
    assert '<span class="n">9</span><span class="gr">A 2 · B 3 · C 2 · D 1 · E 1</span>' in body
    assert '<span class="n">1</span><span class="gr">A 1</span>' in body


def test_sitemap_valid_i_complet(client):
    resp = client.get('/api/sitemap.xml')
    assert resp.status_code == 200
    assert resp.mimetype == 'application/xml'
    root = ET.fromstring(resp.data)
    ns = {'s': 'http://www.sitemaps.org/schemas/sitemap/0.9'}
    locs = [u.find('s:loc', ns).text for u in root.findall('s:url', ns)]
    n_families = 3  # ADG, IMA, IEX
    assert len(locs) == len(OFERTES) + n_families + len(grau_page.STATIC_PAGES)
    assert len(set(locs)) == len(locs)
    assert f'{SITE}/grau/UF0620~IMA' in locs
    assert f'{SITE}/familia/ADG' in locs
    assert f'{SITE}/families' in locs
    assert f'{SITE}/com-funciona.html' in locs
    assert all(loc.startswith(SITE + '/') for loc in locs)
    lastmods = {u.find('s:lastmod', ns).text for u in root.findall('s:url', ns)}
    assert all(re.fullmatch(r'\d{4}-\d{2}-\d{2}', d) for d in lastmods)


def test_robots(client):
    resp = client.get('/api/robots.txt')
    assert resp.status_code == 200
    assert resp.mimetype == 'text/plain'
    body = resp.get_data(as_text=True)
    lines = body.splitlines()
    assert 'User-agent: *' in lines
    for path in ('/api/', '/admin.html', '/perfil.html'):
        assert f'Disallow: {path}' in lines
    assert f'Sitemap: {SITE}/sitemap.xml' in lines


@pytest.mark.parametrize('path', ['/api/grau/ADG_B_3001', '/api/familia/ADG', '/api/families',
                                  '/api/sitemap.xml', '/api/robots.txt'])
def test_cache_control(client, path):
    assert client.get(path).headers['Cache-Control'] == 'public, max-age=3600'


def test_render_pur_escapa_tot():
    """grau_page.render_grau rep dades ja carregades; cap camp surt sense escapar."""
    evil = '<img src=x onerror=alert(1)>'
    rec = {'ref': 'X_B_1', 'grado': 'B', 'codigo': evil, 'denominacion': evil, 'familia': evil,
           'nivel': 2, 'plan_antiguo': False, 'observaciones': evil}
    ctx = {'contingut': {'ecp': [{'codigo': evil, 'text': evil}], 'ra': [{'codigo': evil, 'text': evil}]},
           'ocupaciones': [evil], 'centres': {'total': 1, 'per_ccaa': [(evil, 1)]},
           'previs': [{'ref': 'Y', 'grado': 'A', 'denominacion': evil, 'plan_antiguo': False}],
           'seguents': [], 'familia_prefix': None, 'lastmod': '2026-10-26'}
    body = grau_page.render_grau(rec, ctx, SITE)
    assert '<img' not in body
    assert body.count('&lt;img src=x onerror=alert(1)&gt;') >= 8


def test_la_pagina_del_grau_porta_el_ref_per_reportar_un_error(client):
    """Pla 089: feedback.js hi afegeix l'enllaç; a l'HTML estàtic només hi ha el ref i el nom, escapats."""
    body = _page(client, 'ADG_B_3999')
    assert 'data-report-ref="ADG_B_3999"' in body
    assert 'data-report-label="&lt;script&gt;alert(1)&lt;/script&gt; &amp; &quot;cometes&quot;"' in body
    assert '/feedback.js?v=8"' in body
    assert 'error en esta ficha' not in body       # sense JavaScript, l'enllaç no surt
    assert 'data-report-ref' not in client.get('/api/familia/ADG').get_data(as_text=True)


def test_correspondencia_del_cicle_amb_enllac_al_boe_i_als_certificats():
    """Pla 092: taula UC → mòduls a la pàgina del cicle, tot escapat."""
    html = grau_page._correspondencia_html({'vigent': 'BOE-A-2007-20203', 'files': [
        {'moduls': [{'num': '0001', 'name': 'Procesos <b>de</b> mecanizado'}], 'uc': ['UC0089_2', 'UC0092_2'],
         'certs': [{'ref': 'FMEH0109', 'codigo': 'FMEH0109', 'denominacion': 'Mecanizado & viruta'}]},
        {'moduls': [{'num': '0002', 'name': 'Control numérico'}], 'uc': ['UC0090_2'], 'certs': []}]})
    assert 'https://www.boe.es/buscar/doc.php?id=BOE-A-2007-20203' in html
    assert '0001 Procesos &lt;b&gt;de&lt;/b&gt; mecanizado' in html and '<b>de</b>' not in html
    assert 'UC0089_2 + UC0092_2' in html
    assert '<a href="/grau/FMEH0109">FMEH0109 Mecanizado &amp; viruta</a>' in html
    assert html.count('Certificados del plan antiguo') == 1


def test_boto_compartir_amb_l_url_canonica(client):
    # Pla 118: the share button shares the canonical URL and loads share.js.
    body = _page(client, 'UF0620~IMA')
    assert f'data-share-url="{SITE}/grau/UF0620~IMA" data-share-name="Replanteo de redes"' in body
    assert '<script src="/share.js?v=' in body
    assert body.count('data-share-url=') == 1
