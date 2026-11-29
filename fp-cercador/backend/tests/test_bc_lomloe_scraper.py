"""
test_bc_lomloe_scraper.py — Relació C LOMLOE → [B LOMLOE] via fitxa todofp (Pla 057).

Sense xarxa: _fetch_ficha_html i time.sleep mockejats.
"""
import json
import logging

import pytest

from scrapers import bc_lomloe_scraper as bcs


FICHA_HTML = """
<html><head><title>Buscador FP</title><script>var x = 1;</script></head><body>
<h1>Organización de eventos turísticos</h1>
<p>Código: <strong>HOT_C_005_5B</strong></p>
<h2>Módulos Profesionales</h2>
<ul>
  <li>( 0171 )&nbsp; Estructura del mercado tur&iacute;stico</li>
  <li>( 1782 )&nbsp; Prevención de riesgos laborales</li>
</ul>
<p>Nota: El resto de especificaciones...</p>
</body></html>
"""


def _rec(id_, codigo, grado, ficha_id=None):
    return {'id': id_, 'codigo': codigo, 'grado': grado, 'plan_antiguo': False,
            'ficha_id': ficha_id, 'denominacion': 'X', 'familia': 'F', 'nivel': 1}


RECORDS = [
    _rec(60, 'HOT_C_005_5B', 'C', ficha_id=999),
    _rec(50, 'HOT_B_0171', 'B'),
    _rec(51, 'ADG_B_0171', 'B'),
]


def test_parse_modulos_extreu_numeros_i_noms():
    assert bcs.parse_modulos(FICHA_HTML) == [
        ('0171', 'Estructura del mercado turístico'),
        ('1782', 'Prevención de riesgos laborales'),
    ]


def test_parse_codigo_verifica_la_fitxa():
    assert bcs.parse_codigo(FICHA_HTML) == 'HOT_C_005_5B'


def test_build_bc_lomloe_resol_b_mateixa_familia(monkeypatch):
    monkeypatch.setattr(bcs, '_fetch_with_retry', lambda session, fid: FICHA_HTML)
    monkeypatch.setattr(bcs.time, 'sleep', lambda s: None)

    assert bcs.build_bc_lomloe(RECORDS, session=object()) == {'HOT_C_005_5B': ['HOT_B_0171']}


def test_build_bc_lomloe_salta_fitxa_amb_codi_diferent(monkeypatch, caplog):
    altra = FICHA_HTML.replace('HOT_C_005_5B', 'ADG_C_001_3B')
    monkeypatch.setattr(bcs, '_fetch_with_retry', lambda session, fid: altra)
    monkeypatch.setattr(bcs.time, 'sleep', lambda s: None)
    modulos = {}

    with caplog.at_level(logging.WARNING):
        result = bcs.build_bc_lomloe(RECORDS, session=object(), modulos_out=modulos)

    assert result == {}
    assert modulos == {}
    assert 'HOT_C_005_5B' in caplog.text


# Pla 078: la fitxa llista també els mòduls sense Grau B (PRL, 1786…); es desen
# tots, en l'ordre de la fitxa, a part de bc_lomloe (que només té els B existents).
def test_build_bc_lomloe_desa_tots_els_moduls_a_modulos_out(monkeypatch):
    monkeypatch.setattr(bcs, '_fetch_with_retry', lambda session, fid: FICHA_HTML)
    monkeypatch.setattr(bcs.time, 'sleep', lambda s: None)
    modulos = {}

    result = bcs.build_bc_lomloe(RECORDS, session=object(), modulos_out=modulos)

    assert result == {'HOT_C_005_5B': ['HOT_B_0171']}
    assert modulos == {'HOT_C_005_5B': [
        {'num': '0171', 'name': 'Estructura del mercado turístico'},
        {'num': '1782', 'name': 'Prevención de riesgos laborales'},
    ]}


def test_write_c_modulos_es_atomic_i_utf8(tmp_path):
    out = tmp_path / 'data' / 'c_modulos.json'
    index = {'SSC_C_017_5B': [{'num': '1786', 'name': 'Competencia digital para la práctica docente'}]}

    bcs.write_c_modulos(index, str(out))

    assert json.loads(out.read_text(encoding='utf-8')) == index
    assert 'práctica' in out.read_text(encoding='utf-8')
    assert [p.name for p in out.parent.iterdir()] == ['c_modulos.json']


def test_fetch_reintenta_amb_backoff(monkeypatch):
    calls = []
    sleeps = []

    def flaky(session, fid, timeout=30):
        calls.append(fid)
        if len(calls) < 3:
            raise RuntimeError('boom')
        return FICHA_HTML

    monkeypatch.setattr(bcs, '_fetch_ficha_html', flaky)
    monkeypatch.setattr(bcs.time, 'sleep', lambda s: sleeps.append(s))

    assert bcs._fetch_with_retry(object(), 999) == FICHA_HTML
    assert len(calls) == 3
    assert sleeps == [5, 15]


def test_fetch_reintenta_i_finalment_falla(monkeypatch):
    def always(session, fid, timeout=30):
        raise RuntimeError('boom')

    monkeypatch.setattr(bcs, '_fetch_ficha_html', always)
    monkeypatch.setattr(bcs.time, 'sleep', lambda s: None)

    with pytest.raises(RuntimeError):
        bcs._fetch_with_retry(object(), 999)


# Pla 106: estàndards de competència de la fitxa del C (mateix format que la fitxa d'un B).
FICHA_ECP_HTML = FICHA_HTML.replace('<h2>Módulos Profesionales</h2>', """
<h4>Estándares de competencia</h4>
<ol class="list-group">
  <li class="list-group-item mb-2">
  (<span>ECP1068_3</span>)&nbsp<span>Supervisar los procesos del departamento de pisos</span></li>
  <li class="list-group-item mb-2">
  (<span>ECP9999_3</span>)&nbsp<span>Comunicarse en lengua inglesa (b1)</span></li>
</ol>
<h2>Módulos Profesionales</h2>""")


def test_parse_ecp_llegeix_codis_i_textos():
    assert bcs.parse_ecp(FICHA_ECP_HTML) == [
        {'codigo': 'ECP1068_3', 'text': 'Supervisar los procesos del departamento de pisos'},
        {'codigo': 'ECP9999_3', 'text': 'Comunicarse en lengua inglesa (b1)'},
    ]
    # els mòduls «( 0171 ) …» no són estàndards
    assert bcs.parse_modulos(FICHA_ECP_HTML)[0][0] == '0171'


def test_parse_ecp_fitxa_sense_seccio_dona_llista_buida():
    assert bcs.parse_ecp(FICHA_HTML) == []


def test_build_bc_lomloe_desa_estandards_a_ecp_out(monkeypatch):
    monkeypatch.setattr(bcs, '_fetch_with_retry', lambda session, fid: FICHA_ECP_HTML)
    monkeypatch.setattr(bcs.time, 'sleep', lambda s: None)
    ecp = {}

    bcs.build_bc_lomloe(RECORDS, session=object(), ecp_out=ecp)

    assert [e['codigo'] for e in ecp['HOT_C_005_5B']] == ['ECP1068_3', 'ECP9999_3']


def test_build_bc_lomloe_no_desa_estandards_de_fitxa_amb_codi_diferent(monkeypatch):
    altra = FICHA_ECP_HTML.replace('HOT_C_005_5B', 'ADG_C_001_3B')
    monkeypatch.setattr(bcs, '_fetch_with_retry', lambda session, fid: altra)
    monkeypatch.setattr(bcs.time, 'sleep', lambda s: None)
    ecp = {}

    bcs.build_bc_lomloe(RECORDS, session=object(), ecp_out=ecp)

    assert ecp == {}


def test_write_c_ecp_es_atomic(tmp_path):
    out = tmp_path / 'data' / 'c_ecp.json'
    index = {'HOT_C_002_5B': [{'codigo': 'ECP1068_3', 'text': 'Supervisar'}]}

    bcs.write_c_ecp(index, str(out))

    assert json.loads(out.read_text(encoding='utf-8')) == index
    assert [p.name for p in out.parent.iterdir()] == ['c_ecp.json']
