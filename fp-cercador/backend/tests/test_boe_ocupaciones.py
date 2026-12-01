"""Pla 109: ocupacions dels C LOMLOE llegides del reial decret (scripts/boe_ocupaciones.py),
entrades a ocupaciones.json i cerca per ocupació. Fixtures: trossos reals de l'XML del BOE."""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'scripts'))

import boe_ocupaciones as bo  # noqa: E402

FIX = os.path.join(os.path.dirname(__file__), 'fixtures', 'boe_ocupaciones')


def _xml(name):
    with open(os.path.join(FIX, name), encoding='utf-8') as f:
        return f.read()


def test_decret_individual_rd_1012_2026():
    # Art. 7.2, llista amb lletres: es treuen la lletra i el punt; el gènere doble es queda.
    assert bo.occupations_for(_xml('rd1012_2026_ssc_c_004_4b.xml'), 'SSC_C_004_4B') == [
        'Auxiliares de ayuda a domicilio',
        'Cuidadores y cuidadoras de personas en situación de dependencia y/o con discapacidad en domicilio',
        'Gerocultores y gerocultoras',
        'Cuidadores y cuidadoras de personas en situación de dependencia y/o con discapacidad, en instituciones',
        'Asistentes personales de personas en situación de dependencia y/o con discapacidad',
    ]


def test_decret_de_familia_llegeix_nomes_el_bloc_del_certificat():
    occs = bo.occupations_for(_xml('rd_familia_adg_c_001_3b.xml'), 'ADG_C_001_3B')
    assert occs[0] == 'Auxiliares de oficina'
    assert occs[-1] == 'Operadores/as documentales'
    assert 'Grabadores/as-verificadores/as de datos' in occs
    assert len(occs) == 9


def test_capcalera_en_singular():
    assert bo.occupations_for(_xml('rd_familia_aga_c_008_4b.xml'), 'AGA_C_008_4B') == [
        'Aplicadores/as de productos fitosanitarios']


def test_subvinyetes_no_son_ocupacions_i_la_llista_continua():
    occs = bo.occupations_for(_xml('rd_familia_map_c_008_4b.xml'), 'MAP_C_008_4B')
    assert occs[0].startswith('Buceadores/as profesionales de apoyo en inmersiones')
    assert occs[0].endswith('utilizando aire y nitrox')          # sense els dos punts
    assert not any('acuicultura' in o for o in occs)               # «● En trabajos de acuicultura.»
    assert occs[-1] == 'Buceadores/as profesionales especialistas en construcción y obra hidráulica'
    assert len(occs) == 7


def test_decret_de_titol_d_usa_la_llista_del_c_i_no_la_del_titol():
    xml = _xml('rd_titol_d_ssc_c_001_4b.xml')
    occs = bo.occupations_for(xml, 'SSC_C_001_4B')
    assert occs[0] == 'Auxiliares de asistencia de servicios funerarios'
    assert occs[-1] == 'Asesores y asesoras de ventas de productos y servicios funerarios'
    assert len(occs) == 6
    # Un C que no té bloc en aquest decret no rep mai la llista del títol D.
    assert bo.occupations_for(xml, 'SSC_C_009_4B') is None


def test_decret_sense_ocupacions():
    assert bo.occupations_for(_xml('correccion_sense_ocupacions.xml'), 'SEA_C_001_4B') is None


@pytest.mark.parametrize('raw, occ', [
    ('– Ordenanzas.', 'Ordenanzas'),
    ('− Jefes/as de operaciones.', 'Jefes/as de operaciones'),
    ('ñ) Moldeadores/as de cerámica: coladores/as, montadores/as, pegadores/as.',
     'Moldeadores/as de cerámica: coladores/as, montadores/as, pegadores/as'),
    ('– Mantenedores/as de equipos de climatización', 'Mantenedores/as de equipos de climatización'),
])
def test_neteja_nomes_marcador_i_punt_final(raw, occ):
    assert bo.clean_item(raw) == occ


def test_read_all_separa_els_c_sense_decret(monkeypatch):
    monkeypatch.setattr(bo, 'decree_map', lambda codes, cache_dir, denoms: {'SSC_C_004_4B': 'BOE-A-2026-24616'})
    monkeypatch.setattr(bo, 'fetch_xml', lambda boe_id, cache_dir: _xml('rd1012_2026_ssc_c_004_4b.xml'))
    found, without_decree, without_occ = bo.read_all(['SSC_C_004_4B', 'XXX_C_001_4B'], cache_dir='unused')
    assert list(found) == ['SSC_C_004_4B'] and found['SSC_C_004_4B'][0] == 'BOE-A-2026-24616'
    assert without_decree == ['XXX_C_001_4B'] and without_occ == []


# ── decrets nous: sumaris del BOE ─────────────────────────────────────────────

RD_1012 = ('Real Decreto 1012/2026, de 19 de noviembre, por el que se establece el Certificado profesional '
           'en Apoyos y cuidados a personas en situación de dependencia y/o con discapacidad para la promoción '
           'de su autonomía personal, de la familia profesional Servicios Socioculturales y a la Comunidad, se '
           'fija su currículo y las ofertas de grados B y A incluidas en este certificado profesional.')
DENOM_SSC_C_004 = ('Apoyos y cuidados a personas en situación de dependencia y/o con discapacidad para la '
                   'promoción de su autonomía personal')


@pytest.fixture
def sumaris(monkeypatch):
    """Sumaris de tres dies: un decret nou, una correcció d'errors i un anunci (BOE-B)."""
    import datetime
    days = {
        datetime.date(2026, 11, 24): [{'id': 'BOE-A-2026-24616', 'titulo': RD_1012}],
        datetime.date(2026, 11, 25): [{'id': 'BOE-A-2026-99999', 'titulo': 'Corrección de errores del ' + RD_1012},
                                      {'id': 'BOE-B-2026-1', 'titulo': 'Anuncio de certificado profesional'}],
    }
    calls = {'xml': [], 'cache': []}
    monkeypatch.setattr(bo.audit, 'fetch_sumario',
                        lambda day, cache_dir: calls['cache'].append((day, cache_dir)) or days.get(day, []))

    def fake_xml(boe_id, cache_dir):
        calls['xml'].append(boe_id)
        return _xml('rd1012_2026_ssc_c_004_4b.xml') if boe_id == 'BOE-A-2026-24616' else '<p class="parrafo">res</p>'
    monkeypatch.setattr(bo, 'fetch_xml', fake_xml)
    return calls


def test_descobreix_el_decret_pel_codi_del_text(sumaris):
    import datetime
    found = bo.discover_decrees(['SSC_C_004_4B'], {}, 'cache', until=datetime.date(2026, 11, 26))
    assert found == {'SSC_C_004_4B': 'BOE-A-2026-24616'}
    assert sumaris['xml'] == ['BOE-A-2026-24616']          # ni la correcció ni l'anunci
    assert sumaris['cache'][-1] == (datetime.date(2026, 11, 24), 'cache')  # para quan ja no falta cap


def test_descobreix_pel_nom_exacte_del_catalog_si_el_codi_no_hi_es(sumaris, monkeypatch):
    import datetime
    monkeypatch.setattr(bo, 'fetch_xml', lambda boe_id, cache_dir: '<p class="parrafo">sense codi</p>')
    until = datetime.date(2026, 11, 26)
    assert bo.discover_decrees(['SSC_C_004_4B'], {'SSC_C_004_4B': DENOM_SSC_C_004}, 'c', until=until) == \
        {'SSC_C_004_4B': 'BOE-A-2026-24616'}
    # Un nom semblant no n'hi ha prou: cap deducció.
    assert bo.discover_decrees(['SSC_C_004_4B'], {'SSC_C_004_4B': 'Apoyos y cuidados'}, 'c', until=until) == {}


def test_el_sumari_d_avui_no_es_desa(sumaris):
    import datetime
    bo.discover_decrees(['XXX_C_001_4B'], {}, 'cache', until=datetime.date(2026, 11, 26))
    assert sumaris['cache'][-1] == (datetime.date(2026, 11, 26), None)
    assert all(c == 'cache' for d, c in sumaris['cache'][:-1])


# ── ocupaciones.json ──────────────────────────────────────────────────────────

@pytest.fixture
def gen(monkeypatch):
    pytest.importorskip('pdfplumber')
    import generate_ocupaciones
    return generate_ocupaciones


def test_entrades_lomloe_porten_sempre_font(gen):
    den_c = {'SSC_C_004_4B': {'id': 9001, 'denominacion': 'Apoyos y cuidados', 'familia': 'Servicios'},
             'ADG_C_001_3B': {'id': 9002, 'denominacion': 'Actividades de grabación', 'familia': 'Administración'}}
    found = {'SSC_C_004_4B': ('BOE-A-2026-24616', ['Gerocultores y gerocultoras', 'Auxiliares de ayuda a domicilio']),
             'ADG_C_001_3B': ('BOE-A-2025-6797', ['Ordenanzas'])}
    entries = gen.build_lomloe_entries(den_c, found)
    assert len(entries) == 3
    assert all(e['font'].startswith('BOE-A-') and e['grado'] == 'C' and e['ficha_url'] is None for e in entries)
    e = next(e for e in entries if e['ocupacio'] == 'Gerocultores y gerocultoras')
    assert (e['codigo'], e['id'], e['norm'], e['font']) == \
        ('SSC_C_004_4B', 9001, 'gerocultores y gerocultoras', 'BOE-A-2026-24616')


# ── cerca per ocupació ────────────────────────────────────────────────────────

ENTRADES = [
    {'ocupacio': 'Gerocultores y gerocultoras', 'norm': 'gerocultores y gerocultoras', 'grado': 'C',
     'codigo': 'SSC_C_004_4B', 'id': 9001, 'denominacion': 'Apoyos y cuidados', 'ficha_url': None,
     'familia': 'Servicios Socioculturales y a la Comunidad', 'font': 'BOE-A-2026-24616'},
    {'ocupacio': 'Cocineros/as', 'norm': 'cocineros/as', 'grado': 'C', 'codigo': 'HOT_C_001_4B', 'id': 9003,
     'denominacion': 'Cocina', 'ficha_url': None, 'familia': 'Hostelería', 'font': 'BOE-A-2025-7040'},
    {'ocupacio': 'Camarero', 'norm': 'camarero', 'grado': 'C', 'codigo': 'HOTR0608', 'id': 11,
     'denominacion': 'Servicios de restaurante', 'ficha_url': None, 'familia': 'Hostelería'},
]


@pytest.fixture
def client(monkeypatch, tmp_path):
    import app as app_module
    import db
    test_db = str(tmp_path / 'test.db')
    monkeypatch.setenv('DB_PATH', test_db)
    db.init_db(db_path=test_db)
    monkeypatch.setattr(app_module, '_search_terms_cache', {'key': None, 'data': None})
    monkeypatch.setattr(app_module, '_get_ocupaciones', lambda: ENTRADES)
    monkeypatch.setattr(app_module, '_get_sepe_programes', lambda: {})
    monkeypatch.setattr(app_module, '_sepe_ocup_cache', {'key': None, 'index': None})
    app_module.app.config['TESTING'] = True
    return app_module.app.test_client()


def _codis(client, q):
    return [r['codigo'] for r in client.get('/api/ocupaciones?q=' + q).get_json()['resultados']]


@pytest.mark.parametrize('q', ['gerocultor', 'gerocultora', 'Gerocultores'])
def test_cerca_troba_ssc_c_004_4b_per_gerocultor(client, q):
    assert _codis(client, q) == ['SSC_C_004_4B']


def test_singular_troba_plural_i_plural_troba_singular(client):
    assert _codis(client, 'cocinero') == ['HOT_C_001_4B']
    assert _codis(client, 'camareros') == ['HOTR0608']


def test_continua_sent_paraula_sencera(client):
    assert _codis(client, 'geroc') == []
    assert _codis(client, 'cocin') == []


@pytest.mark.parametrize('word, expected', [
    ('gerocultor', {'gerocultor', 'gerocultors', 'gerocultores'}),
    ('cocineros', {'cocineros', 'cocinero', 'cocineross', 'cocineroses'}),
    ('capataz', {'capataz', 'capataces'}),
    ('jefes', {'jefes', 'jefe'}),          # «jef» no: l'arrel ha de tenir més de 3 lletres
])
def test_number_variants(word, expected):
    import app as app_module
    assert expected <= set(app_module._number_variants([word]))
    assert 'jef' not in app_module._number_variants(['jefes'])
