"""test_cecot_scraper.py — Cursos de Cecot, ara IFEP (Pla 066; font canviada el 2026-12-13). Sense xarxa."""
from scrapers import cecot_scraper as ce

ITEM = {
    'codi': 'A2026FOAP0005000005', 'nom': 'Activitats administratives', 'durada': '830',
    'data_inici': '01/02/2027', 'data_fi': '15/12/2027', 'poblacio': 'Terrassa',
    'modalitat': 'Presencial', 'es_de_pagament': 'N',
    'dies_setmana': {'dl': '1', 'dm': '1', 'dc': '1', 'dj': '1', 'dv': '1', 'ds': '0', 'dg': '0'},
    'sessions': [{'num_sess': '1', 'data': '01/02/2027', 'hora_in': '09:30', 'hora_fi': '13:30'},
                 {'num_sess': '2', 'data': '02/02/2027', 'hora_in': '09:30', 'hora_fi': '13:30'}],
}


def test_normalize():
    c = ce.normalize(ITEM)
    assert c['idCurs'] == 'CECOT:A2026FOAP0005000005' and c['font'] == 'cecot'
    assert c['tipus'] == 'Subvencionat' and c['estat'] == '' and c['familiaCodi'] == ''
    assert c['titol'] == {'ca': 'Activitats administratives', 'es': 'Activitats administratives'}
    assert (c['dataInici'], c['dataFi'], c['hores']) == ('2027-02-01', '2027-12-15', 830.0)
    assert (c['modalitat'], c['municipi'], c['centre']['municipi']) == ('PRESENCIAL', 'Terrassa', 'Terrassa')
    assert c['horariText'] == 'DL DM DC DJ DV · De 09:30 a 13:30'
    assert c['centre']['nom'] == 'Cecot'
    assert c['fitxaUrl'] == 'https://ifep.cat/curs/?codi=A2026FOAP0005000005'


def test_normalize_online_de_pagament_sense_dates_ni_sessions():
    item = dict(ITEM, codi='P1', poblacio='Online', modalitat='Online', es_de_pagament='S',
                durada='3', data_inici='', data_fi='', sessions=[],
                dies_setmana={k: '0' for k in ('dl', 'dm', 'dc', 'dj', 'dv', 'ds', 'dg')})
    c = ce.normalize(item)
    assert c['tipus'] == 'Altres' and c['modalitat'] == 'TELEFORMACIÓ' and c['municipi'] == ''
    assert (c['dataInici'], c['dataFi'], c['hores']) == (None, None, 3.0)
    assert c['horariText'] == ''


def test_horari_amb_sessions_d_hores_diferents_nomes_dona_els_dies():
    item = dict(ITEM, modalitat='Virtual', poblacio='Virtual',
                sessions=[{'hora_in': '09:00', 'hora_fi': '13:00'}, {'hora_in': '15:00', 'hora_fi': '19:00'}])
    c = ce.normalize(item)
    assert c['horariText'] == 'DL DM DC DJ DV' and c['modalitat'] == 'VIDEOCONFERÈNCIA' and c['municipi'] == ''


class _Resp:
    def __init__(self, data):
        self._data = data

    def raise_for_status(self):
        pass

    def json(self):
        return self._data


class _Sess:
    def __init__(self, data):
        self.data, self.calls = data, []

    def get(self, url, headers=None, timeout=None):
        self.calls.append(url)
        return _Resp(self.data)


def test_build_una_sola_crida_a_la_llista():
    sess = _Sess([ITEM, dict(ITEM, codi='X2')])
    out = ce.build_cecot_cursos(session=sess)
    assert [c['idCurs'] for c in out] == ['CECOT:A2026FOAP0005000005', 'CECOT:X2']
    assert sess.calls == [ce.LIST_URL]


def test_build_resposta_inesperada_peta():
    try:
        ce.build_cecot_cursos(session=_Sess({'error': 'x'}))
    except ValueError:
        return
    raise AssertionError('havia de fallar')
