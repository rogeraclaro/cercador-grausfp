"""Pla 115: disparador setmanal de les equivalències de les baixes de C, avís i panell d'admin.
Tot va a tmp_path: cap fitxer de backend/data, cap petició de xarxa (la cerca és simulada)."""
import json
import os
from datetime import date

import pytest

os.environ.setdefault("ADMIN_TOKEN", "test-token")

import baixes_equivalencia as baixes  # noqa: E402

_AUTH = {"Authorization": "Bearer test-token"}
TODAY = date(2026, 12, 6)


def _registre(tmp_path, entries):
    (tmp_path / 'graus_retirats.json').write_text(json.dumps(entries), encoding='utf-8')


def _baixa(codi, grado='C', absent='2026-11-29', denominacion='Certificat de prova'):
    return {codi: {'registre': {'ref': codi, 'codigo': codi, 'grado': grado, 'denominacion': denominacion},
                   'vist_per_ultim_cop': '2026-11-26', 'absent_des_de': absent}}


def _equivalencies(tmp_path, codes):
    (tmp_path / 'c_equivalencies.json').write_text(
        json.dumps([{'old_code': c, 'ref': 'SSC_C_004_4B'} for c in codes]), encoding='utf-8')


@pytest.fixture
def spy(monkeypatch):
    calls = {'find': [], 'rebuild': [], 'mail': []}

    def find(codes, since, until, data_dir):
        calls['find'].append((sorted(codes), since, until))
        return calls.get('found', {})

    def rebuild(records, found, today, data_dir):
        calls['rebuild'].append(found)
        _equivalencies_dir(data_dir, sorted(found))

    monkeypatch.setattr(baixes, '_find_decrees', find)
    monkeypatch.setattr(baixes, '_rebuild', rebuild)
    monkeypatch.setattr("email_service.send_email", lambda *a: calls['mail'].append(a))
    return calls


def _equivalencies_dir(data_dir, codes):
    with open(os.path.join(data_dir, 'c_equivalencies.json'), 'w', encoding='utf-8') as fh:
        json.dump([{'old_code': c, 'ref': 'SSC_C_004_4B'} for c in codes], fh)


def test_baixa_amb_equivalencia_no_fa_res(tmp_path, spy):
    _registre(tmp_path, {**_baixa('SSCS0108'), **_baixa('ADG_B_1', grado='B')})
    _equivalencies(tmp_path, ['SSCS0108'])
    assert baixes.after_refresh([], str(tmp_path), TODAY) is None
    assert spy['find'] == [] and spy['mail'] == []


def test_baixa_sense_equivalencia_es_busca_24_mesos_enrere(tmp_path, spy):
    _registre(tmp_path, _baixa('SSCS0108'))
    spy['found'] = {'SSCS0108': 'BOE-A-2026-24616'}
    assert baixes.after_refresh([], str(tmp_path), TODAY) is None
    assert spy['find'] == [(['SSCS0108'], date(2024, 11, 29), TODAY)]
    assert spy['rebuild'] == [{'SSCS0108': 'BOE-A-2026-24616'}]
    assert spy['mail'] == []


def test_no_trobada_avisa_un_cop_i_surt_al_panell(tmp_path, spy):
    _registre(tmp_path, _baixa('XXXX0108', denominacion='Certificat derogat'))
    warning = baixes.after_refresh([], str(tmp_path), TODAY)
    assert 'XXXX0108' in warning and 'cap norma trobada' in warning
    [(to, subject, body)] = spy['mail']
    assert 'XXXX0108 Certificat derogat' in body and '2026-11-29' in body and '2024-11-29' in body
    # La setmana següent (o un refresc manual): torna a buscar, però no torna a enviar el correu.
    baixes.after_refresh([], str(tmp_path), TODAY)
    assert len(spy['find']) == 2 and len(spy['mail']) == 1
    assert [p['codi'] for p in baixes.list_pending(str(tmp_path))] == ['XXXX0108']


def test_revisada_deixa_d_avisar(tmp_path, spy):
    _registre(tmp_path, _baixa('XXXX0108'))
    baixes.mark_revisada(str(tmp_path), 'XXXX0108', '2026-12-06')
    assert baixes.list_pending(str(tmp_path)) == []
    assert baixes.after_refresh([], str(tmp_path), TODAY) is None
    assert spy['find'] == []


def test_cerca_fallida_no_es_fatal_ni_avisa(tmp_path, spy, monkeypatch):
    _registre(tmp_path, _baixa('XXXX0108'))

    def down(*_a):
        raise ConnectionError('BOE caigut')
    monkeypatch.setattr(baixes, '_find_decrees', down)
    warning = baixes.after_refresh([], str(tmp_path), TODAY)
    assert 'BOE caigut' in warning and 'proper refresc' in warning
    assert spy['mail'] == []


# --- Endpoint d'admin ---

@pytest.fixture
def client(tmp_path, monkeypatch):
    import app as app_module
    from tests.test_grau_page import _setup
    _setup(tmp_path, monkeypatch)
    app_module.app.config['TESTING'] = True
    with app_module.app.test_client() as c:
        yield c, tmp_path


def test_endpoint_requereix_admin(client):
    c, _ = client
    assert c.get('/api/admin/baixes-sense-equivalencia').status_code == 401
    assert c.post('/api/admin/baixes-sense-equivalencia/XXXX0108/revisada').status_code == 401


def test_endpoint_llista_i_marca_revisada(client):
    c, tmp_path = client
    _registre(tmp_path, {**_baixa('XXXX0108'), **_baixa('SSCS0108')})
    _equivalencies(tmp_path, ['SSCS0108'])
    resp = c.get('/api/admin/baixes-sense-equivalencia', headers=_AUTH)
    assert resp.status_code == 200
    assert resp.get_json() == [{'codi': 'XXXX0108', 'ref': 'XXXX0108', 'denominacion': 'Certificat de prova',
                                'absent_des_de': '2026-11-29', 'cercat_des_de': '2024-11-29'}]
    assert c.post('/api/admin/baixes-sense-equivalencia/SSCS0108/revisada', headers=_AUTH).status_code == 404
    assert c.post('/api/admin/baixes-sense-equivalencia/XXXX0108/revisada', headers=_AUTH).status_code == 204
    assert c.get('/api/admin/baixes-sense-equivalencia', headers=_AUTH).get_json() == []
