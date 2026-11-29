"""test_uc_index.py — índex codi UC/ECP → graus i GET /api/uc-index (Pla 106)."""
import json
import os

import pytest

import app as app_module
import uc_index

flask_app = app_module.app
flask_app.config["TESTING"] = True

REF_D = 'informatica-comunicaciones~des-aplicaciones-web'
REF_D2 = 'maritimo-pesquera~navegacion-pesca-litoral'

RECORDS = [
    {'grado': 'C', 'codigo': 'IFCD0210', 'ref': 'IFCD0210', 'plan_antiguo': True},
    {'grado': 'C', 'codigo': 'TCPF0912', 'ref': 'TCPF0912', 'plan_antiguo': True},
    {'grado': 'B', 'codigo': 'MF0493_3', 'ref': 'MF0493_3', 'plan_antiguo': True},
    {'grado': 'B', 'codigo': 'MF0432_1', 'ref': 'MF0432_1~MAM', 'plan_antiguo': True},
    {'grado': 'B', 'codigo': 'MF0432_1', 'ref': 'MF0432_1~COM', 'plan_antiguo': True},
    {'grado': 'B', 'codigo': 'IFC_B_0376', 'ref': 'IFC_B_0376'},
    {'grado': 'C', 'codigo': 'IFC_C_003_5B', 'ref': 'IFC_C_003_5B'},
    {'grado': 'A', 'codigo': 'UF1844', 'ref': 'UF1844', 'plan_antiguo': True},
    {'grado': 'D', 'codigo': None, 'ref': REF_D},
    {'grado': 'D', 'codigo': None, 'ref': REF_D2},
]
C_LOE_UCS = {
    'IFCD0210': {'ucs': ['UC0493_3'], 'font': {}},
    'TCPF0912': {'ucs': ['UC1517_3'], 'font': {'UC1517_3': 'UC1517-3'}},
    'NOEXIST01': {'ucs': ['UC7777_1'], 'font': {}},  # certificat que no és al catàleg
}
B_CONTINGUT = {
    'MF0493_3': {'ecp': [{'codigo': 'ECP0493_3', 'text': 'x'}], 'ra': []},
    'MF0432_1': {'ecp': [{'codigo': 'ECP0432_1', 'text': 'x'}], 'ra': []},
    'IFC_B_0376': {'ecp': [{'codigo': 'ECP0493_3', 'text': 'x'}, {'codigo': 'ECP2596_2', 'text': 'y'}], 'ra': []},
    'UF1844': {'ecp': [{'codigo': 'ECP1844_1', 'text': 'Grau A: no hi ha d entrar'}], 'ra': []},
}
C_ECP = {'IFC_C_003_5B': [{'codigo': 'ECP0493_3', 'text': 'x'}]}
D_UC_CORR = {
    REF_D: {'decret': 'BOE-A-2010-1', 'vigent': 'BOE-A-2024-2', 'notes': [],
            'convalida': [{'uc': ['UC0493_3'], 'moduls': []}], 'acredita': [],
            'convalida_anterior': [{'uc': ['UC0493_3', 'UC0491_3'], 'moduls': []}]},
    REF_D2: {'decret': 'BOE-A-2012-11209', 'vigent': 'BOE-A-2012-11209', 'notes': [],
             'convalida': [], 'acredita': [{'uc': ['UC0736_2'], 'moduls': []}]},
    'familia~cicle-inexistent': {'decret': 'X', 'vigent': 'X', 'notes': [], 'acredita': [],
                                 'convalida': [{'uc': ['UC0493_3'], 'moduls': []}]},
}
ERRADES = [
    {'mostrat': 'UC0736_2', 'font': 'UC736_2', 'document': 'BOE-A-2012-11209'},
    {'mostrat': 'UC0493_3', 'font': 'UC493_3', 'document': 'BOE-A-1999-0'},  # un altre decret: no s'aplica
]


def _build(**overrides):
    args = dict(records=RECORDS, c_loe_ucs=C_LOE_UCS, b_contingut=B_CONTINGUT, c_ecp=C_ECP,
                d_uc_corr=D_UC_CORR, errades=ERRADES)
    args.update(overrides)
    return uc_index.build(**args)


def test_cada_font_sota_el_seu_codi_literal():
    index = _build()
    assert index['UC0493_3']['refs'] == ['IFCD0210', REF_D]
    assert index['ECP0493_3']['refs'] == ['IFC_B_0376', 'IFC_C_003_5B', 'MF0493_3']


def test_cap_clau_que_no_surti_escrita_en_una_font():
    written = {'UC0493_3', 'UC1517_3', 'UC7777_1', 'ECP0493_3', 'ECP0432_1', 'ECP2596_2', 'ECP1844_1',
               'UC0491_3', 'UC0736_2'}
    index = _build()
    assert set(index) <= written
    assert 'UC2596_2' not in index and 'ECP0736_2' not in index


def test_b_amb_codi_repetit_dona_tots_els_refs():
    assert _build()['ECP0432_1']['refs'] == ['MF0432_1~COM', 'MF0432_1~MAM']


def test_ref_nomes_de_taula_derogada_va_a_derogats():
    index = _build()
    assert index['UC0491_3'] == {'refs': [REF_D], 'derogats': [REF_D]}
    # també a la taula vigent: no és derogat
    assert index['UC0493_3']['derogats'] == []


def test_ref_inexistent_i_graus_a_descartats():
    index = _build()
    assert 'UC7777_1' not in index
    assert 'ECP1844_1' not in index
    assert 'familia~cicle-inexistent' not in index['UC0493_3']['refs']


def test_errades_corregides_guarden_la_forma_impresa():
    index = _build()
    assert index['UC0736_2'] == {'refs': [REF_D2], 'derogats': [], 'font': {REF_D2: 'UC736_2'}}
    assert index['UC1517_3']['font'] == {'TCPF0912': 'UC1517-3'}
    assert 'font' not in index['UC0493_3']  # l'errada és d'un altre decret


def test_sense_fonts_index_buit():
    assert uc_index.build(RECORDS, None, None, None, None, None) == {}
    assert uc_index.build([], C_LOE_UCS, B_CONTINGUT, C_ECP, D_UC_CORR, ERRADES) == {}


# ---------------------------------------------------------------------------
# GET /api/uc-index
# ---------------------------------------------------------------------------

FILES = {
    'DATA_PATH': RECORDS, 'C_LOE_UCS_PATH': C_LOE_UCS, 'B_CONTINGUT_PATH': B_CONTINGUT,
    'C_ECP_PATH': C_ECP, 'D_UC_CORR_PATH': D_UC_CORR, 'UC_ERRADES_PATH': {'errades': ERRADES},
}


@pytest.fixture
def paths(tmp_path, monkeypatch):
    out = {}
    for attr, data in FILES.items():
        path = tmp_path / f'{attr.lower()}.json'
        path.write_text(json.dumps(data), encoding='utf-8')
        monkeypatch.setattr(app_module, attr, str(path))
        out[attr] = path
    monkeypatch.setattr(app_module, '_uc_index_cache', {'key': None, 'body': None})
    return out


def test_api_retorna_l_index(paths):
    resp = flask_app.test_client().get('/api/uc-index')
    assert resp.status_code == 200
    assert resp.get_json() == _build()


def test_api_fitxer_que_falta_o_invalid_s_ignora(paths, caplog):
    paths['C_ECP_PATH'].unlink()
    paths['B_CONTINGUT_PATH'].write_text('{no és json', encoding='utf-8')
    body = flask_app.test_client().get('/api/uc-index').get_json()
    assert 'ECP0493_3' not in body
    assert body['UC0493_3']['refs'] == ['IFCD0210', REF_D]
    assert 'c_ecp_path.json no existeix' in caplog.text


def test_api_sense_cap_fitxer_dona_objecte_buit(paths):
    for p in paths.values():
        p.unlink()
    resp = flask_app.test_client().get('/api/uc-index')
    assert resp.status_code == 200
    assert resp.get_json() == {}


def test_api_cache_s_invalida_en_canviar_un_mtime(paths):
    client = flask_app.test_client()
    assert 'ECP0493_3' in client.get('/api/uc-index').get_json()
    paths['C_ECP_PATH'].write_text(json.dumps({'IFC_C_003_5B': [{'codigo': 'ECP9999_3', 'text': 'z'}]}),
                                   encoding='utf-8')
    st = os.stat(paths['C_ECP_PATH'])
    os.utime(paths['C_ECP_PATH'], (st.st_atime, st.st_mtime + 10))
    body = client.get('/api/uc-index').get_json()
    assert body['ECP9999_3']['refs'] == ['IFC_C_003_5B']
    assert body['ECP0493_3']['refs'] == ['IFC_B_0376', 'MF0493_3']
