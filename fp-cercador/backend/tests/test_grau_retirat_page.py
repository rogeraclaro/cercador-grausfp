"""
test_grau_retirat_page.py — /grau/<ref> d'un grau retirat del catàleg i /api/graus-retirats (Pla 108).

Retirat amb substitut oficial (410, «equivale a», norma i cita), amb substitut deduït (410,
«no hemos encontrado ninguna norma» abans de l'enllaç, els motius i mai «lo sustituye» com a
fet), sense substitut (410 i cap enllaç a cap grau), ref inexistent (404) i sitemap sense retirats.
"""
import json
import re

import pytest

import app as app_module
from tests.test_grau_page import SITE, _setup

SSC = 'Servicios Socioculturales y a la Comunidad'


def _old(ref, grado, den, nivel=2):
    return {'ref': ref, 'codigo': ref, 'grado': grado, 'denominacion': den, 'familia': SSC,
            'nivel': nivel, 'plan_antiguo': True, 'observaciones': ''}


REGISTRY = {
    ref: {'registre': rec, 'vist_per_ultim_cop': '2026-11-26', 'absent_des_de': '2026-11-29'}
    for ref, rec in {
        'SSCS0108': _old('SSCS0108', 'C', 'Atención sociosanitaria a personas en el domicilio'),
        'MF1018_2': _old('MF1018_2', 'B', 'Intervención en la atención sociosanitaria en instituciones'),
        'MF0249_2': _old('MF0249_2', 'B', 'Higiene y atención sanitaria domiciliaria'),
        'UF0119': _old('UF0119', 'A', 'Características y necesidades <de> atención'),
        'MF9999_2': _old('MF9999_2', 'B', 'Sense res'),
    }.items()
}
CITA = 'El Certificado … se considera equivalente a todos los efectos … al Certificado profesional ADG_C_001_3B.'
CERT = {'denominacion': 'Atención sociosanitaria a personas en el domicilio', 'equivalent': 'ADG_C_001_3B',
        'norma': 'Real Decreto 1012/2026, de 19 de noviembre', 'font': 'BOE-A-2026-24616',
        'on': 'disposición adicional cuarta, apartado 1.b)', 'cita': CITA}
SUBSTITUTS = {
    'certificats': {'SSCS0108': CERT},
    'graus': [
        {'retirat': 'SSCS0108', 'tipus': 'oficial', 'substituts': ['ADG_C_001_3B'],
         **{k: CERT[k] for k in ('norma', 'font', 'on', 'cita')}},
        {'retirat': 'MF1018_2', 'tipus': 'deduit', 'substituts': ['ADG_B_3001'], 'certificat': 'SSCS0108',
         'motius': [{'motiu': 'competencia', 'detall': 'UC1018_2 y ECP1018_2 tienen el mismo número.'}]},
        {'retirat': 'MF0249_2', 'tipus': 'cap', 'certificat': 'SSCS0108'},
        {'retirat': 'UF0119', 'tipus': 'cap', 'moduls': ['MF0249_2']},
    ],
}


@pytest.fixture
def client(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    (tmp_path / 'graus_retirats.json').write_text(json.dumps(REGISTRY), encoding='utf-8')
    (tmp_path / 'graus_substituts.json').write_text(json.dumps(SUBSTITUTS), encoding='utf-8')
    monkeypatch.setattr(app_module, 'GRAUS_RETIRATS_PATH', str(tmp_path / 'graus_retirats.json'))
    monkeypatch.setattr(app_module, 'GRAUS_SUBSTITUTS_PATH', str(tmp_path / 'graus_substituts.json'))
    monkeypatch.setattr(app_module, '_substituts_cache', {'mtime': None, 'data': {}})
    app_module.app.config['TESTING'] = True
    with app_module.app.test_client() as c:
        yield c


def _gone(client, ref):
    resp = client.get(f'/api/grau/{ref}')
    assert resp.status_code == 410, resp.get_data(as_text=True)[:300]
    body = resp.get_data(as_text=True)
    assert '<meta name="robots" content="noindex">' in body
    assert 'rel="canonical"' not in body
    assert 'Este grado ya no está en el catálogo oficial del ministerio.' in body
    assert 'Lo vimos en el catálogo por última vez el 26/11/2026 y ya no estaba el 29/11/2026.' in body
    return body


def _grau_links(body):
    return re.findall(r'href="/grau/([^"]+)"', body)


def test_retirat_amb_substitut_oficial(client):
    body = _gone(client, 'SSCS0108')
    assert 'Atención sociosanitaria a personas en el domicilio' in body
    assert 'Según el <a href="https://www.boe.es/buscar/doc.php?id=BOE-A-2026-24616"' in body
    assert 'Real Decreto 1012/2026, de 19 de noviembre</a> (disposición adicional cuarta, apartado 1.b)), equivale a:' in body
    assert _grau_links(body) == ['ADG_C_001_3B']
    assert f'«{CITA}»' in body


def test_retirat_amb_substitut_deduit(client):
    body = _gone(client, 'MF1018_2')
    norma = body.index('No hemos encontrado ninguna norma que diga qué grado lo sustituye.')
    deduccio = body.index('Deducción nuestra')
    assert norma < deduccio < body.index('href="/grau/ADG_B_3001"')
    assert 'podría ser este grado' in body
    assert 'UC1018_2 y ECP1018_2 tienen el mismo número.' in body
    assert 'lo sustituye:' not in body and 'equivale a:</p><ul class="list"><li><a href="/grau/ADG_B_3001"' not in body
    # El certificat on era sí que té una equivalència oficial.
    assert 'Formaba parte del certificado de profesionalidad SSCS0108' in body
    assert _grau_links(body) == ['ADG_B_3001', 'ADG_C_001_3B']


def test_retirat_sense_substitut_propi_mostra_el_certificat(client):
    body = _gone(client, 'MF0249_2')
    assert 'Deducción nuestra' not in body
    assert _grau_links(body) == ['ADG_C_001_3B']


def test_retirat_a_enllaca_al_modul_retirat_i_escapa(client):
    body = _gone(client, 'UF0119')
    assert 'Características y necesidades &lt;de&gt; atención' in body
    assert 'Formaba parte de' in body
    assert _grau_links(body) == ['MF0249_2']
    assert 'Retirado</span>' in body


def test_retirat_sense_cap_substitut_no_enllaca_cap_grau(client):
    body = _gone(client, 'MF9999_2')
    assert _grau_links(body) == []
    assert 'No sabemos de ningún grado que lo sustituya.' in body
    assert f'/index.html?familia={SSC.replace(" ", "%20")}&amp;grado=B' in body


def test_ref_que_no_ha_existit_mai_continua_donant_404(client):
    assert client.get('/api/grau/MF0000_9').status_code == 404


def test_vigent_continua_donant_200(client):
    assert client.get('/api/grau/ADG_C_001_3B').status_code == 200


def test_sitemap_sense_retirats(client):
    xml = client.get('/api/sitemap.xml').get_data(as_text=True)
    for ref in REGISTRY:
        assert f'/grau/{ref}<' not in xml


def test_substituts_invalids_s_ignoren(client, tmp_path):
    bad = dict(SUBSTITUTS, graus=[{'retirat': 'SSCS0108', 'tipus': 'oficial', 'substituts': ['ADG_C_001_3B']}])
    (tmp_path / 'graus_substituts.json').write_text(json.dumps(bad), encoding='utf-8')
    app_module._substituts_cache.update(mtime=None)
    body = _gone(client, 'SSCS0108')
    assert _grau_links(body) == []


def test_api_graus_retirats(client):
    resp = client.get('/api/graus-retirats')
    assert resp.status_code == 200
    data = resp.get_json()
    assert set(data) == set(REGISTRY)
    assert data['SSCS0108']['tipus'] == 'oficial'
    assert data['SSCS0108']['substituts'] == [{'ref': 'ADG_C_001_3B', 'grado': 'C', 'retirat': False,
                                               'denominacion': 'Actividades de grabación de datos'}]
    assert data['SSCS0108']['font'] == 'BOE-A-2026-24616'
    assert 'cita' not in data['SSCS0108']
    assert data['MF1018_2']['tipus'] == 'deduit' and 'font' not in data['MF1018_2']
    assert data['MF1018_2']['motius'][0]['motiu'] == 'competencia'
    assert data['MF0249_2']['certificat']['equivalent']['ref'] == 'ADG_C_001_3B'
    assert data['UF0119']['moduls'][0]['ref'] == 'MF0249_2'
    assert data['MF9999_2']['tipus'] == 'cap' and data['MF9999_2']['certificat'] is None
