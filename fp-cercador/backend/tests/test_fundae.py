"""
test_fundae.py — Open state-wide subsidised courses from Fundae (plan 110).

Reader with a real trimmed sample (tests/fixtures/fundae_catalogo_mostra.json, 2026-12-03), validation,
the weekly refresh, /api/sepe/especialitats (fu/fut), the detail endpoint and the public page.
No network: requests is always mocked. Nothing is written to backend/data.
"""
import json
import os
from unittest.mock import MagicMock, patch

import pytest

import app as app_module
from scrapers import fundae_scraper as fs
from scrapers import pipeline
from tests.test_especialitat_page import _render
from tests.test_fpo_api import fpo_data  # noqa: F401  (fixture: data paths in tmp_path)
from tests.test_sepe_api import SEPE_ROWS

FIXTURE = os.path.join(os.path.dirname(__file__), 'fixtures', 'fundae_catalogo_mostra.json')
ALLOWED = {'modalitat', 'hores', 'provincies', 'url'}


@pytest.fixture
def mostra():
    with open(FIXTURE, encoding='utf-8') as f:
        return json.load(f)


def _many(n):
    """n valid open courses (distinct codes) in the catalogue's shape."""
    return {'respuesta': [{'codigoTitulacion': f'ADGD{i:04d}', 'idModalidad': 2, 'duracion': 30.0,
                           'inscripcionAbierta': True, 'listaProvincias': [{'provincia': 'MADRID'}]}
                          for i in range(n)]}


# --- Parser ---

def test_parser_with_the_real_sample(mostra):
    cursos = fs.parse_cursos(mostra)
    assert len(cursos) == 22
    adgd = next(c for c in cursos if c['codi'] == 'ADGD0003')
    assert adgd == {'codi': 'ADGD0003', 'modalitat': 'teleformacio', 'hores': 30,
                    'provincies': ['MADRID', 'PALMAS (LAS)'],
                    'url': 'https://experienciafundae.es/ficha-curso/oferta/2/ADGD0003'}
    assert {c['modalitat'] for c in cursos} == {'teleformacio', 'presencial', 'mixta'}
    assert all(set(c) == {'codi'} | ALLOWED for c in cursos)


def test_only_facts_are_kept(mostra):
    """Plan 110 (Fundae's legal notice): no title, objectives, areas or centres."""
    dumped = json.dumps(fs.group_by_codi(fs.parse_cursos(mostra)), ensure_ascii=False)
    item = mostra['respuesta'][0]
    assert item['objetivos'] not in dumped
    assert item['denominacion'] not in dumped
    assert 'descripcionAreasInteres' not in dumped and 'objetivos' not in dumped


def test_grouping_by_code_online_first(mostra):
    grouped = fs.group_by_codi(fs.parse_cursos(mostra))
    assert [c['modalitat'] for c in grouped['ADGD0070']] == ['teleformacio', 'presencial']
    assert [c['url'][-12:] for c in grouped['ADGD050PO']] == ['/2/ADGD050PO', '/1/ADGD050PO']
    assert all(set(c) == ALLOWED for llista in grouped.values() for c in llista)
    assert list(grouped) == sorted(grouped)


def test_closed_courses_are_skipped():
    payload = _many(2)
    payload['respuesta'][1]['inscripcionAbierta'] = False
    assert [c['codi'] for c in fs.parse_cursos(payload)] == ['ADGD0000']


@pytest.mark.parametrize('payload', [None, [], {'respuesta': None}, {'filtros': {}}])
def test_bad_shape_raises(payload):
    with pytest.raises(fs.FundaeDataError):
        fs.parse_cursos(payload)


def test_unknown_modality_raises():
    payload = _many(1)
    payload['respuesta'][0]['idModalidad'] = 9
    with pytest.raises(fs.FundaeDataError, match='modalitat'):
        fs.parse_cursos(payload)


# --- Validation and writing ---

def test_validation_needs_enough_courses():
    with pytest.raises(fs.FundaeDataError):
        fs.validate_cursos([])
    with pytest.raises(fs.FundaeDataError):
        fs.validate_cursos(fs.parse_cursos(_many(fs.MIN_CURSOS - 1)))
    fs.validate_cursos(fs.parse_cursos(_many(fs.MIN_CURSOS)))


@pytest.mark.parametrize('codi', ['', 'adgd0003', 'ADGD 0003', '1234', 'ADGD0003<script>'])
def test_validation_rejects_codes_with_another_shape(codi):
    cursos = fs.parse_cursos(_many(fs.MIN_CURSOS))
    cursos[5]['codi'] = codi
    with pytest.raises(fs.FundaeDataError, match='codi'):
        fs.validate_cursos(cursos)


def _data(n):
    return {'actualitzat': '2026-12-03T10:00:00+00:00', 'cursos': fs.group_by_codi(fs.parse_cursos(_many(n)))}


def test_write_is_atomic_and_keeps_the_previous_file_if_invalid(tmp_path):
    fs.write_fundae_data(_data(fs.MIN_CURSOS), str(tmp_path))
    path = tmp_path / fs.FUNDAE_FILE
    before = path.read_text(encoding='utf-8')
    assert len(json.loads(before)['cursos']) == fs.MIN_CURSOS
    for bad in ({'cursos': {}}, _data(10)):
        with pytest.raises(fs.FundaeDataError):
            fs.write_fundae_data(bad, str(tmp_path))
        assert path.read_text(encoding='utf-8') == before
    assert [p.name for p in tmp_path.iterdir()] == [fs.FUNDAE_FILE]   # no temporary files left


# --- HTTP: one GET, never POST, verification never off ---

def test_reader_only_does_one_get_with_a_ca_bundle(tmp_path, monkeypatch, mostra):
    cert = tmp_path / 'fnmt.pem'
    cert.write_text('# FNMT test\n', encoding='utf-8')
    monkeypatch.setattr(fs, 'CERT_PATH', str(cert))
    session = MagicMock()
    seen = {}

    def fake_get(url, **kwargs):
        seen['url'], seen['kwargs'] = url, kwargs
        with open(kwargs['verify'], encoding='utf-8') as f:
            seen['bundle'] = f.read()
        resp = MagicMock()
        resp.json.return_value = mostra
        return resp

    session.get.side_effect = fake_get
    assert fs.fetch_catalogo(session) == mostra
    assert session.get.call_count == 1
    assert seen['url'] == fs.CATALOGO_URL and 'AltaHistorialBusquedas' not in seen['url']
    assert seen['kwargs']['verify'] not in (False, None) and seen['bundle'].rstrip().endswith('# FNMT test')
    assert 'BEGIN CERTIFICATE' in seen['bundle']            # certifi is in the bundle
    assert not os.path.exists(seen['kwargs']['verify'])     # temporary bundle removed
    assert [c[0] for c in session.method_calls] == ['get']   # one GET and nothing else
    session.post.assert_not_called()
    session.request.assert_not_called()


def test_non_json_answer_raises(tmp_path, monkeypatch):
    cert = tmp_path / 'fnmt.pem'
    cert.write_text('', encoding='utf-8')
    monkeypatch.setattr(fs, 'CERT_PATH', str(cert))
    session = MagicMock()
    session.get.return_value.json.side_effect = ValueError('no json')
    with pytest.raises(fs.FundaeDataError):
        fs.fetch_catalogo(session)


# --- Weekly refresh ---

def test_refresh_writes_the_file(tmp_path):
    with patch('scrapers.fundae_scraper.build_fundae_data', return_value=_data(fs.MIN_CURSOS)):
        assert pipeline.refresh_fundae_cursos(str(tmp_path)) == fs.MIN_CURSOS
    assert (tmp_path / 'fundae_cursos.json').exists()


def test_refresh_failure_is_non_fatal_keeps_file_and_alerts(tmp_path):
    path = tmp_path / 'fundae_cursos.json'
    path.write_text('{"cursos": {"OLD": []}}', encoding='utf-8')
    with patch('scrapers.fundae_scraper.build_fundae_data', side_effect=fs.FundaeDataError('boom')), \
         patch('scrapers.pipeline._notify_admin_soc_failure') as notify:
        assert pipeline.refresh_fundae_cursos(str(tmp_path)) is None
    assert path.read_text(encoding='utf-8') == '{"cursos": {"OLD": []}}'
    args, kwargs = notify.call_args
    assert args[0] == str(tmp_path) and isinstance(args[1], fs.FundaeDataError)
    assert kwargs == {'source': 'Fundae', 'stamp_name': 'last_fundae_alert.json'}


# --- API ---

FUNDAE_FILE = {'actualitzat': '2026-12-03T10:00:00+00:00', 'cursos': {
    'SSCE22': [
        {'modalitat': 'teleformacio', 'hores': 50, 'provincies': ['MADRID'],
         'url': 'https://experienciafundae.es/ficha-curso/oferta/2/SSCE22'},
        {'modalitat': 'presencial', 'hores': 50, 'provincies': ['BARCELONA', 'SEVILLA'],
         'url': 'https://experienciafundae.es/ficha-curso/oferta/1/SSCE22'},
        # Not from Fundae: never shown
        {'modalitat': 'presencial', 'hores': 1, 'provincies': [], 'url': 'javascript:alert(1)'},
    ],
    'IFCD0112': [{'modalitat': 'presencial', 'hores': 590, 'provincies': ['MADRID'],
                  'url': 'https://experienciafundae.es/ficha-curso/oferta/1/IFCD0112',
                  'objetivos': 'should never leak', 'centro': 'should never leak'}],
}}


@pytest.fixture
def client(fpo_data, monkeypatch):  # noqa: F811
    (fpo_data / 'sepe_especs.json').write_text(json.dumps(SEPE_ROWS), encoding='utf-8')
    (fpo_data / 'fundae_cursos.json').write_text(json.dumps(FUNDAE_FILE), encoding='utf-8')
    monkeypatch.setattr(app_module, 'SEPE_PROGRAMES_PATH', str(fpo_data / 'sepe_programes.json'))
    monkeypatch.setattr(app_module, '_sepe_programes_cache', {'mtime': None, 'data': None})
    monkeypatch.setattr(app_module, '_sepe_llista_cache', {'key': None, 'data': None})
    monkeypatch.setattr(app_module, '_title_overrides', lambda: {})
    app_module.app.config['TESTING'] = True
    with app_module.app.test_client() as c:
        yield c


def test_llistat_porta_fu_i_fut(client, fpo_data):  # noqa: F811
    by_codi = {e['c']: e for e in client.get('/api/sepe/especialitats').get_json()['especialitats']}
    assert (by_codi['SSCE22']['fu'], by_codi['SSCE22']['fut']) == (2, 1)
    assert (by_codi['IFCD0112']['fu'], by_codi['IFCD0112']['fut']) == (1, 0)
    os.remove(fpo_data / 'fundae_cursos.json')     # without the file: 0, and the cache follows the mtime
    by_codi = {e['c']: e for e in client.get('/api/sepe/especialitats').get_json()['especialitats']}
    assert (by_codi['SSCE22']['fu'], by_codi['SSCE22']['fut']) == (0, 0)


def test_detall_porta_els_cursos_nomes_amb_camps_permesos(client):
    d = client.get('/api/sepe/especialitat/SSCE22').get_json()['fundae']
    assert d['actualitzat'] == '2026-12-03T10:00:00+00:00'
    assert [c['url'].rsplit('/', 2)[-2:] for c in d['cursos']] == [['2', 'SSCE22'], ['1', 'SSCE22']]
    ifc = client.get('/api/sepe/especialitat/IFCD0112').get_json()['fundae']['cursos']
    assert all(set(c) == ALLOWED for c in ifc)
    assert 'never leak' not in client.get('/api/sepe/especialitat/IFCD0112').get_data(as_text=True)


def test_detall_sense_cursos(client, fpo_data):  # noqa: F811
    os.remove(fpo_data / 'fundae_cursos.json')
    assert client.get('/api/sepe/especialitat/SSCE22').get_json()['fundae'] == {'actualitzat': None, 'cursos': []}


def test_fitxer_corrupte_no_trenca_res(client, fpo_data):  # noqa: F811
    (fpo_data / 'fundae_cursos.json').write_text('{no json', encoding='utf-8')
    by_codi = {e['c']: e for e in client.get('/api/sepe/especialitats').get_json()['especialitats']}
    assert by_codi['SSCE22']['fu'] == 0


def test_pagina_publica_amb_cursos(client):
    body = client.get('/api/especialitat/SSCE22').get_data(as_text=True)
    assert 'Cursos subvencionados en toda España' in body
    assert '2 cursos con la inscripción abierta' in body
    assert 'href="https://experienciafundae.es/ficha-curso/oferta/2/SSCE22" rel="noopener"' in body
    assert 'Provincias de los centros: BARCELONA, SEVILLA' in body
    assert 'consultado el 03/12/2026' in body
    assert 'BDNS 782005' in body and 'javascript:' not in body


# --- Public page (pure renderer) ---

def test_pagina_sense_cursos_no_porta_el_bloc():
    assert 'Cursos subvencionados en toda España' not in _render(fundae={'actualitzat': None, 'cursos': []})
    assert 'Cursos subvencionados en toda España' not in _render()


def test_pagina_escapa_i_no_mostra_res_mes():
    body = _render(fundae={'actualitzat': '2026-12-03', 'cursos': [
        {'modalitat': 'mixta', 'hores': 20.5, 'provincies': ['<b>MADRID</b>'],
         'url': 'https://experienciafundae.es/ficha-curso/oferta/3/X"onmouseover="y'}]})
    assert '1 curso con la inscripción abierta' in body and 'Mixta · 20.5 h' in body
    assert '&lt;b&gt;MADRID&lt;/b&gt;' in body and '<b>MADRID' not in body
    assert '"onmouseover="' not in body


def test_pagina_d_una_retirada_no_porta_el_bloc():
    body = _render(retirada={'vist_per_ultim_cop': '2026-11-01', 'absent_des_de': '2026-11-08'},
                   fundae={'actualitzat': None, 'cursos': [{'modalitat': 'presencial', 'hores': 1, 'provincies': [],
                                                             'url': 'https://experienciafundae.es/x'}]})
    assert 'Cursos subvencionados' not in body
