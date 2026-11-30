"""test_ocupaciones_sepe.py — especialitats SEPE a la cerca per ocupació (Pla 103)."""
import pytest

import app as app_module

flask_app = app_module.app
flask_app.config["TESTING"] = True

PROGRAMES = {
    'FMEC0110': {'ocupacions': [{'codi': '73121027', 'nom': 'SOLDADORES POR ARCO ELÉCTRICO'},
                                {'codi': '73121036', 'nom': 'SOLDADORES POR TIG'}]},
    'TMVL01': {'ocupacions': [{'codi': '73121036', 'nom': 'SOLDADORES POR TIG'}]},
    'HOTR32': {'ocupacions': [{'codi': '50101011', 'nom': 'COCINEROS'}]},
    'ADGD01PO': {'ocupacions': []},                                   # sense ocupacions informades
    'FORA0001': {'ocupacions': [{'codi': '1', 'nom': 'SOLDADORES POR TIG'}]},  # no és al catàleg
    'IFCD0104': {'ocupacions': [{'codi': '2', 'nom': 'Programador en PHP'}]},   # ja en minúscules
}


def _esp(codi, t, tca=None, h=60.0, m='Presencial'):
    return {'c': codi, 't': t, 'tm': t.capitalize(), 'tca': tca, 'h': h, 'm': m}


LLISTA = {'especialitats': [
    _esp('FMEC0110', 'SOLDADURA OXIGÁS Y SOLDADURA MIG/MAG', 'Soldadura oxigàs', 640.0),
    _esp('TMVL01', 'SOLDADURA TIG PARA ACERO CARBONO'),
    _esp('HOTR32', 'APROVISIONAMIENTO EN RESTAURACIÓN', h=10.0),
    _esp('ADGD01PO', 'OFIMÁTICA'),
    _esp('IFCD0104', 'DESARROLLADOR BACK END CON PHP', m='Presencial y teleformación'),
]}


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(app_module, '_get_ocupaciones', lambda: [])
    monkeypatch.setattr(app_module, '_get_sepe_programes', lambda: PROGRAMES)
    monkeypatch.setattr(app_module, '_sepe_llista', lambda: LLISTA)
    monkeypatch.setattr(app_module, '_sepe_ocup_cache', {'key': None, 'index': None})
    return flask_app.test_client()


def test_index_agrupa_especialitats_per_ocupacio_normalitzada(client):
    index = app_module._sepe_ocup_index()
    assert index['soldadores por tig']['codis'] == ['FMEC0110', 'TMVL01', 'FORA0001']
    assert index['soldadores por tig']['nom'] == 'SOLDADORES POR TIG'


def test_cerca_retorna_especialitats_amb_les_ocupacions_coincidents(client):
    sepe = client.get('/api/ocupaciones?q=soldadores').get_json()['sepe']
    assert [s['c'] for s in sepe] == ['FMEC0110', 'TMVL01']   # primer la que en té més
    assert sepe[0]['ocupacions'] == ['Soldadores por arco eléctrico', 'Soldadores por TIG']
    assert sepe[0]['h'] == 640.0 and sepe[0]['tca'] == 'Soldadura oxigàs'


def test_mateixa_regla_de_paraula_completa_que_els_graus(client):
    assert client.get('/api/ocupaciones?q=tig').get_json()['sepe'][0]['c'] == 'FMEC0110'
    assert client.get('/api/ocupaciones?q=soldad').get_json()['sepe'] == []
    assert [s['c'] for s in client.get('/api/ocupaciones?q=soldadores arco').get_json()['sepe']] == ['FMEC0110']


def test_equivalencia_catala_castella(client, monkeypatch):
    monkeypatch.setattr(app_module, '_expand_token',
                        lambda t: [t, 'cocineros'] if t == 'cuiners' else [t])
    assert [s['c'] for s in client.get('/api/ocupaciones?q=cuiners').get_json()['sepe']] == ['HOTR32']


def test_especialitat_sense_ocupacions_o_fora_del_cataleg_no_surt(client):
    codis = {s['c'] for s in client.get('/api/ocupaciones?q=soldadores tig').get_json()['sepe']}
    assert 'FORA0001' not in codis and 'ADGD01PO' not in codis


def test_nom_ja_en_minuscules_no_es_toca(client):
    sepe = client.get('/api/ocupaciones?q=php').get_json()['sepe']
    assert sepe[0]['ocupacions'] == ['Programador en PHP']


def test_cerca_buida_porta_llista_sepe_buida(client):
    assert client.get('/api/ocupaciones?q=').get_json()['sepe'] == []
