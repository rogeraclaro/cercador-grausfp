"""Pla 113: equivalències oficials «certificat derogat → certificat nou» llegides del BOE
(scripts/boe_equivalencies.py). Fixtures: trossos reals de l'XML del BOE, un per redacció."""
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'scripts'))

import boe_equivalencies as be  # noqa: E402

FIX = os.path.join(os.path.dirname(__file__), 'fixtures', 'boe_equivalencies')


def _xml(name):
    with open(os.path.join(FIX, name), encoding='utf-8') as f:
        return f.read()


def _brief(entries):
    return [(e['old_code'], e['old_name'], e['ref'], e['on']) for e in entries]


def test_paragraf_amb_codi_i_cometes_rd_86_2026():
    [e] = be.equivalences_in(_xml('rd86_2026_ssce0110.xml'), 'BOE-A-2026-3210')
    assert (e['old_code'], e['old_name'], e['ref']) == (
        'SSCE0110', 'Docencia de la formación profesional para el empleo', 'SSC_C_017_5B')
    assert e['old_norma'] == 'Real Decreto 1697/2011'
    assert e['norma'] == 'Real Decreto 86/2026, de 11 de febrero'
    assert e['boe_id'] == 'BOE-A-2026-3210'
    assert e['on'] == 'disposición adicional cuarta, 1'
    # La cita és el paràgraf literal; els apartats 2 (centres) i 3 (docència) no hi entren.
    assert e['cita'].startswith('El certificado de profesionalidad «Docencia de la formación profesional')
    assert 'se considera equivalente a todos los efectos' in e['cita']


def test_paragraf_amb_codi_i_nom_entre_comes_rd_1157_2024():
    assert _brief(be.equivalences_in(_xml('rd1157_2024_seag.xml'), 'BOE-A-2024-24102')) == [
        ('SEAG0110', 'Servicios para el control de plagas', 'SEA_C_001_4B',
         'disposición adicional quinta, 1.a)'),
        ('SEAG0212', 'Mantenimiento higiénico-sanitario de instalaciones susceptibles de proliferación de '
                     'microorganismos nocivos y su diseminación por aerosolización', 'SEA_C_002_4B',
         'disposición adicional quinta, 1.b)'),
    ]


def test_paragraf_amb_codi_i_nivell_rd_533_2025():
    assert _brief(be.equivalences_in(_xml('rd533_2025_ssci.xml'), 'BOE-A-2025-14086')) == [
        ('SSCI0312', 'Atención al cliente y organización de actos de protocolo en servicios funerarios',
         'SSC_C_001_4B', 'disposición adicional quinta, 1.a)'),
        ('SSCI0412', 'Operaciones en servicios funerarios', 'SSC_C_002_4B',
         'disposición adicional quinta, 1.b)'),
    ]


def test_equivalencia_sense_codi_rd_1012_2026():
    entries = be.equivalences_in(_xml('rd1012_2026_sscs.xml'), 'BOE-A-2026-24616')
    assert _brief(entries) == [
        (None, 'Auxiliar de ayuda a domicilio', 'SSC_C_004_4B', 'disposición adicional cuarta, 1.a)'),
        ('SSCS0108', 'Atención sociosanitaria a personas en el domicilio', 'SSC_C_004_4B',
         'disposición adicional cuarta, 1.b)'),
        ('SSCS0208', 'Atención sociosanitaria a personas dependientes en instituciones sociales',
         'SSC_C_004_4B', 'disposición adicional cuarta, 1.c)'),
    ]
    assert entries[0]['old_norma'] == 'Real Decreto 331/1997'


def test_taula_rd_143_2024():
    entries = be.equivalences_in(_xml('rd143_2024_fmec_taula.xml'), 'BOE-A-2024-3537')
    assert _brief(entries) == [
        ('FMEC0110', 'Soldadura con electrodo revestido y TIG', 'FMEC0219_2',
         'disposición adicional única del Real Decreto 569/2023, añadida por la disposición final segunda, apartado uno'),
        ('FMEC0210', 'Soldadura oxigás y soldadura MIG/MAG', 'FMEC0119_2',
         'disposición adicional única del Real Decreto 569/2023, añadida por la disposición final segunda, apartado uno'),
    ]
    # La cita de la taula: les dues capçaleres i les dues cel·les, literals.
    assert entries[0]['cita'] == (
        'Certificados de profesionalidad que se derogan: Soldadura con electrodo revestido y TIG (FMEC0110). '
        'Certificados de profesionalidad equivalentes: Soldadura por arco bajo gas protector con electrodo '
        'no consumible, soldeo “TIG” (FMEC0219_2).')
    assert entries[0]['norma'] == 'Real Decreto 143/2024, de 6 de febrero'


def test_build_nomes_accepta_refs_del_cataleg(tmp_path):
    for name in ('rd86_2026_ssce0110.xml', 'rd1012_2026_sscs.xml'):
        (tmp_path / name.replace('.xml', '').upper()).with_suffix('.xml').write_text(_xml(name), encoding='utf-8')
    entries, unresolved = be.build(str(tmp_path), catalog_refs={'SSC_C_017_5B'}, decrees_path=None)
    assert [e['old_code'] for e in entries] == ['SSCE0110']
    assert {u['ref'] for u in unresolved} == {'SSC_C_004_4B'}


def test_write_es_atomic_i_respecta_el_llindar(tmp_path):
    out = tmp_path / 'c_equivalencies.json'
    entries = be.equivalences_in(_xml('rd1012_2026_sscs.xml'), 'BOE-A-2026-24616')
    be.write(entries, str(out))
    assert len(json.loads(out.read_text(encoding='utf-8'))) == 3
    from scrapers.plausibility import ImplausibleDataError
    with pytest.raises(ImplausibleDataError):
        be.write(entries[:1], str(out))
    assert len(json.loads(out.read_text(encoding='utf-8'))) == 3


def test_hi_son_les_10_del_pla_108(tmp_path):
    # Informe del pla 108 (plans/outputs/graus-retirats-2026-11-30.md, §2): codi antic → equivalent.
    for name in os.listdir(FIX):
        (tmp_path / name).write_text(_xml(name), encoding='utf-8')
    entries, unresolved = be.build(str(tmp_path), catalog_refs=None, decrees_path=None)
    assert unresolved == []
    assert {e['old_code']: e['ref'] for e in entries if e['old_code']} == {
        'SSCS0108': 'SSC_C_004_4B', 'SSCS0208': 'SSC_C_004_4B', 'SSCE0110': 'SSC_C_017_5B',
        'IMAQ0110': 'IMA_C_010_4B', 'SSCI0312': 'SSC_C_001_4B', 'SSCI0412': 'SSC_C_002_4B',
        'SEAG0110': 'SEA_C_001_4B', 'SEAG0212': 'SEA_C_002_4B', 'FMEC0110': 'FMEC0219_2',
        'FMEC0210': 'FMEC0119_2',
    }


# --- Pla 115: cerca del decret d'una baixa als sumaris del BOE ---

SUMARIS = os.path.join(os.path.dirname(__file__), 'fixtures', 'boe_sumaris')


@pytest.fixture
def boe_offline(tmp_path, monkeypatch):
    """Sumaris de les fixtures (404 la resta de dies) i cap XML de la xarxa: només el de la memòria cau."""
    import datetime

    class Resp:
        def __init__(self, status, body=None):
            self.status_code, self._body = status, body

        def raise_for_status(self):
            pass

        def json(self):
            return self._body

    def fake_get(url, **_kw):
        if '/sumario/' not in url:
            raise AssertionError('cap XML de la xarxa: ' + url)
        path = os.path.join(SUMARIS, url.rsplit('/', 1)[1] + '.json')
        if not os.path.exists(path):
            return Resp(404)
        with open(path, encoding='utf-8') as f:
            return Resp(200, json.load(f))

    # audit i boe_ocupaciones comparteixen el mòdul requests: un sol get per a tots dos.
    monkeypatch.setattr(be.bo.audit.requests, 'get', fake_get)
    monkeypatch.setattr(be.bo.audit.time, 'sleep', lambda _s: None)
    (tmp_path / 'BOE-A-2024-3537.xml').write_text(_xml('rd143_2024_fmec_taula.xml'), encoding='utf-8')
    return tmp_path, datetime.date


def test_filtre_ample_agafa_el_rd_143_2024_i_no_la_resta():
    titols = [it['titulo'] for name in ('20240223', '20240224')
              for it in _items(os.path.join(SUMARIS, name + '.json'))]
    assert [t[:21] for t in titols if be.SEARCH_TITLE_RE.search(t)] == ['Real Decreto 143/2024']
    # El filtre estret dels C no l'agafa: per això calia EXTRA_DECREES.
    assert not any(be.bo.audit._SUMARIO_RE.search(t) for t in titols)


def _items(path):
    with open(path, encoding='utf-8') as f:
        body = json.load(f)
    return [it for d in body['data']['sumario']['diario'] for s in d['seccion'] for dep in s['departamento']
            for ep in dep['epigrafe'] for it in ep['item']]


def test_find_decrees_for_troba_el_rd_143_2024(boe_offline):
    cache, d = boe_offline
    found = be.find_decrees_for(['FMEC0110', 'FMEC0210'], d(2024, 2, 22), d(2024, 2, 26), str(cache))
    assert found == {'FMEC0110': 'BOE-A-2024-3537', 'FMEC0210': 'BOE-A-2024-3537'}
    # La memòria cau dels sumaris porta el nom del filtre ample, no el del lector d'ocupacions.
    assert (cache / 'sumario-fp-20240224.json').exists() and not (cache / 'sumario2-20240224.json').exists()


def test_find_decrees_for_sense_decret_rellevant(boe_offline):
    cache, d = boe_offline
    assert be.find_decrees_for(['FMEC0110'], d(2024, 2, 22), d(2024, 2, 23), str(cache)) == {}
    assert be.find_decrees_for(['XXXX0000'], d(2024, 2, 22), d(2024, 2, 26), str(cache)) == {}


def test_load_decrees_migra_el_rd_143_2024(tmp_path):
    path = str(tmp_path / 'decrets_equivalencies.json')
    assert be.load_decrees(path) == {'BOE-A-2024-3537': {'codis': ['FMEC0110', 'FMEC0210'], 'trobat': '2026-12-05'}}
    assert be.add_decrees({'SSCS0108': 'BOE-A-2026-24616', 'SSCS0208': 'BOE-A-2026-24616'}, '2026-12-06', path) == 1
    assert be.load_decrees(path)['BOE-A-2026-24616'] == {'codis': ['SSCS0108', 'SSCS0208'], 'trobat': '2026-12-06'}
    assert be.add_decrees({'SSCS0108': 'BOE-A-2026-24616'}, '2026-12-07', path) == 0


def test_build_llegeix_els_decrets_del_fitxer(tmp_path, monkeypatch):
    monkeypatch.setattr(be.bo.requests, 'get', lambda *a, **k: (_ for _ in ()).throw(AssertionError('xarxa')))
    (tmp_path / 'BOE-A-2024-3537.xml').write_text(_xml('rd143_2024_fmec_taula.xml'), encoding='utf-8')
    entries, _ = be.build(str(tmp_path), catalog_refs=None, decrees_path=str(tmp_path / 'decrets.json'))
    assert {e['old_code'] for e in entries} == {'FMEC0110', 'FMEC0210'}


# --- API (pla 113, pas 2) ---

EQUIV = [{'old_code': 'SSCE0110', 'old_name': 'Docencia de la formación profesional para el empleo',
          'old_norma': 'Real Decreto 1697/2011', 'ref': 'ADG_B_3001', 'norma': 'Real Decreto 86/2026, de 11 de febrero',
          'boe_id': 'BOE-A-2026-3210', 'on': 'disposición adicional cuarta, 1',
          'cita': 'El certificado de profesionalidad «Docencia de la formación profesional para el empleo», '
                  'con código SSCE0110, […] se considera equivalente a todos los efectos […].'}]


@pytest.fixture
def client(tmp_path, monkeypatch):
    import app as app_module
    from tests.test_grau_page import _setup
    _setup(tmp_path, monkeypatch)
    app_module.app.config['TESTING'] = True
    with app_module.app.test_client() as c:
        yield c, tmp_path


def test_api_sense_fitxer_retorna_llista_buida(client):
    c, _ = client
    resp = c.get('/api/equivalencies')
    assert resp.status_code == 200 and resp.get_json() == []


def test_api_serveix_les_equivalencies_sense_la_cita(client):
    c, tmp_path = client
    (tmp_path / 'c_equivalencies.json').write_text(json.dumps(EQUIV), encoding='utf-8')
    resp = c.get('/api/equivalencies')
    assert resp.headers['Cache-Control'] == 'public, max-age=3600'
    [e] = resp.get_json()
    assert e['old_code'] == 'SSCE0110' and e['ref'] == 'ADG_B_3001'
    assert e['on'] == 'disposición adicional cuarta, 1'
    assert 'cita' not in e


# --- Pàgina del grau nou (pla 113, pas 4) ---

def test_pagina_del_grau_nou_mostra_el_certificat_anterior(client):
    c, tmp_path = client
    sense = dict(EQUIV[0], old_code=None, old_name='Auxiliar de ayuda a domicilio', old_norma='Real Decreto 331/1997',
                 on='disposición adicional cuarta, 1.a)')
    (tmp_path / 'c_equivalencies.json').write_text(json.dumps([EQUIV[0], sense]), encoding='utf-8')
    body = c.get('/api/grau/ADG_B_3001').get_data(as_text=True)
    assert '<h2>Certificados anteriores equivalentes</h2>' in body
    assert ('Según el <a href="https://www.boe.es/buscar/doc.php?id=BOE-A-2026-3210" rel="noopener">'
            'Real Decreto 86/2026, de 11 de febrero</a>, disposición adicional cuarta, 1, el certificado de '
            'profesionalidad derogado <strong>SSCE0110</strong> «Docencia de la formación profesional para el '
            'empleo» (Real Decreto 1697/2011) se considera equivalente a todos los efectos a este certificado:') in body
    assert 'derogado «Auxiliar de ayuda a domicilio» (Real Decreto 331/1997) se considera' in body
    assert body.count('<blockquote class="cita">') == 2


def test_pagina_sense_equivalencies_no_mostra_la_seccio(client):
    c, _ = client
    assert 'Certificados anteriores' not in c.get('/api/grau/ADG_B_3001').get_data(as_text=True)
