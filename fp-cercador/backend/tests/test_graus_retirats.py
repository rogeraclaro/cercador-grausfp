"""
test_graus_retirats.py — Registre de graus retirats i fitxer de substituts (Pla 108).

El pipeline anota els ref que desapareixen del catàleg (amb el registre anterior i les
dates) i en treu els que tornen; si el catàleg no és plausible no toca res. El fitxer
de substituts es valida segons el tipus. Tot a tmp_path: res no s'escriu a backend/data/.
"""
import json

import pytest

import graus_retirats as gr
from scrapers import pipeline


def rec(ref, grado='B', den='Mòdul', id_=1):
    return {'id': id_, 'ref': ref, 'codigo': ref, 'grado': grado, 'denominacion': den,
            'familia': 'Servicios Socioculturales y a la Comunidad', 'nivel': 2}


OLD = [rec('MF0249_2', den='Higiene'), rec('SSCS0108', 'C', 'Atención', 2), rec('ADG_B_1', id_=3)]
NEW = [rec('ADG_B_1', id_=1), rec('SSC_C_004_4B', 'C', 'Apoyos', 2)]


# ---------------------------------------------------------------------------
# Registre
# ---------------------------------------------------------------------------

def test_un_ref_que_desapareix_entra_amb_el_registre_i_les_dates():
    reg = gr.update_registry({}, OLD, NEW, '2026-11-26', '2026-11-29')
    assert set(reg) == {'MF0249_2', 'SSCS0108'}
    assert reg['SSCS0108'] == {
        'registre': {'ref': 'SSCS0108', 'codigo': 'SSCS0108', 'grado': 'C', 'denominacion': 'Atención',
                     'familia': 'Servicios Socioculturales y a la Comunidad', 'nivel': 2},
        'vist_per_ultim_cop': '2026-11-26', 'absent_des_de': '2026-11-29'}


def test_un_ref_que_torna_en_surt():
    reg = gr.update_registry({}, OLD, NEW, '2026-11-26', '2026-11-29')
    tornat = NEW + [rec('MF0249_2')]
    assert set(gr.update_registry(reg, NEW, tornat, '2026-11-29', '2026-12-06')) == {'SSCS0108'}


def test_un_retirat_conserva_les_dates_de_la_primera_baixa():
    reg = gr.update_registry({}, OLD, NEW, '2026-11-26', '2026-11-29')
    again = gr.update_registry(reg, NEW, NEW, '2026-11-29', '2026-12-06')
    assert again == reg


def _publish(tmp_path, monkeypatch, previous, new, previous_date='2026-11-26'):
    monkeypatch.setattr(pipeline, 'DATA_PATH', str(tmp_path / 'ofertes.json'))
    (tmp_path / 'ofertes.json').write_text(json.dumps(previous), encoding='utf-8')
    return pipeline.publish_catalog(previous, new, previous_date, '2026-11-29')


def test_pipeline_escriu_el_cataleg_i_el_registre(tmp_path, monkeypatch):
    assert _publish(tmp_path, monkeypatch, OLD, NEW) is None
    assert json.loads((tmp_path / 'ofertes.json').read_text()) == NEW
    reg = json.loads((tmp_path / 'graus_retirats.json').read_text())
    assert reg['MF0249_2']['vist_per_ultim_cop'] == '2026-11-26'
    assert reg['MF0249_2']['absent_des_de'] == '2026-11-29'


def test_cataleg_no_plausible_no_toca_el_registre(tmp_path, monkeypatch):
    previous = [rec(f'B{i}', id_=i) for i in range(10)]
    (tmp_path / 'graus_retirats.json').write_text('{"X": {}}', encoding='utf-8')
    with pytest.raises(pipeline.ImplausibleCatalogError):
        _publish(tmp_path, monkeypatch, previous, previous[:2])
    assert (tmp_path / 'graus_retirats.json').read_text() == '{"X": {}}'
    assert json.loads((tmp_path / 'ofertes.json').read_text()) == previous


def test_primer_refresc_sense_cataleg_anterior_no_crea_registre(tmp_path, monkeypatch):
    monkeypatch.setattr(pipeline, 'DATA_PATH', str(tmp_path / 'ofertes.json'))
    assert pipeline.publish_catalog([], NEW, None, '2026-11-29') is None
    assert not (tmp_path / 'graus_retirats.json').exists()


def test_registre_que_falla_no_atura_el_refresc(tmp_path, monkeypatch):
    def boom(*a, **k):
        raise OSError('disc ple')
    monkeypatch.setattr(gr, 'record_refresh', boom)
    warning = _publish(tmp_path, monkeypatch, OLD, NEW)
    assert 'graus_retirats.json' in warning
    assert json.loads((tmp_path / 'ofertes.json').read_text()) == NEW


# ---------------------------------------------------------------------------
# Fitxer de substituts
# ---------------------------------------------------------------------------

CERT = {'denominacion': 'Atención sociosanitaria a personas en el domicilio', 'equivalent': 'SSC_C_004_4B',
        'norma': 'Real Decreto 1012/2026', 'font': 'BOE-A-2026-24616',
        'on': 'disposición adicional cuarta, 1.b)', 'cita': 'se considera equivalente…'}
OFICIAL = {'retirat': 'SSCS0108', 'tipus': 'oficial', 'substituts': ['SSC_C_004_4B'],
           'norma': 'Real Decreto 1012/2026', 'font': 'BOE-A-2026-24616',
           'on': 'disposición adicional cuarta, 1.b)', 'cita': 'se considera equivalente…'}
DEDUIT = {'retirat': 'MF1018_2', 'tipus': 'deduit', 'substituts': ['SSC_B_1878'], 'certificat': 'SSCS0108',
          'motius': [{'motiu': 'competencia', 'detall': 'UC1018_2 y ECP1018_2'}]}
CAP = {'retirat': 'MF0249_2', 'tipus': 'cap', 'certificat': 'SSCS0108'}


def _data(*graus, certs=None):
    return {'certificats': {'SSCS0108': CERT} if certs is None else certs, 'graus': list(graus)}


def test_fitxer_valid():
    assert gr.validate_substituts(_data(OFICIAL, DEDUIT, CAP)) == ([], [])


@pytest.mark.parametrize('camp', ['norma', 'font', 'on', 'cita'])
def test_oficial_exigeix_norma_font_on_i_cita(camp):
    errors, _ = gr.validate_substituts(_data({k: v for k, v in OFICIAL.items() if k != camp}))
    assert errors == [f'SSCS0108: oficial sense {camp}']


def test_deduit_exigeix_un_motiu_amb_detall():
    errors, _ = gr.validate_substituts(_data(dict(DEDUIT, motius=[{'motiu': 'competencia'}])))
    assert errors == ['MF1018_2: deduït sense cap motiu amb detall']


def test_deduit_no_pot_portar_font():
    errors, _ = gr.validate_substituts(_data(dict(DEDUIT, font='BOE-A-2026-24616')))
    assert errors == ['MF1018_2: un deduït no pot portar font ni cita']


def test_tipus_obligatori_i_cap_sense_substituts():
    errors, _ = gr.validate_substituts(_data({'retirat': 'X'}, dict(CAP, substituts=['Y'])))
    assert errors == ["X: tipus ha de ser un de ('oficial', 'deduit', 'cap')",
                      'MF0249_2: cap no pot portar substituts']


def test_certificat_ha_de_ser_a_la_taula_i_complet():
    errors, _ = gr.validate_substituts(_data(CAP, certs={'SSCS0108': dict(CERT, cita='')}))
    assert errors == ['certificat SSCS0108: falta cita']
    errors, _ = gr.validate_substituts(_data(CAP, certs={}))
    assert errors == ['MF0249_2: certificat SSCS0108 no és a certificats']


def test_substitut_inexistent_es_un_avis_no_un_error():
    errors, warnings = gr.validate_substituts(_data(OFICIAL, DEDUIT), catalog_refs={'SSC_B_1878'})
    assert errors == []
    assert warnings == ["certificat SSCS0108: l'equivalent SSC_C_004_4B ja no és al catàleg",
                        'SSCS0108: el substitut SSC_C_004_4B ja no és al catàleg']


def test_el_fitxer_del_repositori_es_valid():
    with open(gr.SUBSTITUTS_PATH, encoding='utf-8') as fh:
        errors, _ = gr.validate_substituts(json.load(fh))
    assert errors == []


# ---------------------------------------------------------------------------
# Vista d'un retirat
# ---------------------------------------------------------------------------

REG = gr.update_registry({}, OLD + [rec('UF0119', 'A', 'Unitat', 9)], NEW, '2026-11-26', '2026-11-29')
BY_REF = {r['ref']: r for r in NEW + [rec('SSC_B_1878', den='Apoyos centrados')]}


def test_info_oficial():
    i = gr.info('SSCS0108', REG, _data(OFICIAL), BY_REF)
    assert i['tipus'] == 'oficial'
    assert i['substituts'] == [{'ref': 'SSC_C_004_4B', 'denominacion': 'Apoyos', 'grado': 'C', 'retirat': False}]
    assert i['cita'] == 'se considera equivalente…'
    assert i['absent_des_de'] == '2026-11-29'


def test_info_deduit_amb_certificat():
    i = gr.info('MF1018_2', dict(REG, MF1018_2=REG['MF0249_2']), _data(DEDUIT), BY_REF)
    assert i['tipus'] == 'deduit'
    assert i['motius'] == [{'motiu': 'competencia', 'detall': 'UC1018_2 y ECP1018_2'}]
    assert 'font' not in i
    assert i['certificat']['equivalent']['ref'] == 'SSC_C_004_4B'


def test_info_substitut_que_ja_no_hi_es_queda_sense_substitut():
    i = gr.info('SSCS0108', REG, _data(OFICIAL), {})
    assert i['tipus'] == 'cap' and i['substituts'] == []


def test_info_a_enllaca_al_modul_retirat():
    i = gr.info('UF0119', REG, _data({'retirat': 'UF0119', 'tipus': 'cap', 'moduls': ['MF0249_2']}), BY_REF)
    assert i['moduls'] == [{'ref': 'MF0249_2', 'denominacion': 'Higiene', 'grado': 'B', 'retirat': True}]


def test_info_ref_no_retirat():
    assert gr.info('ADG_B_1', REG, {}, BY_REF) is None
