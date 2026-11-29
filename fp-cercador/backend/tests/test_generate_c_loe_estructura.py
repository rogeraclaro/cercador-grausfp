"""Tests for scripts/generate_c_loe_estructura.py (plan 093): MF/UF hours from an annex text."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'scripts'))

from generate_c_loe_estructura import (apply_uf_parents, blank_inconsistent_hours, parse_estructura,  # noqa: E402
                                       parse_relacion, unlisted_errata)

# Shape of elee0109.pdf (pdfplumber text), cut down: MF with UF, a shared UF, MF without UF, MP.
SAMPLE = """
Código: ELEE0109
Duración de la formación asociada: 920 horas.
Relación de módulos formativos y de unidades formativas:
Denominación: Instalaciones eléctricas en edificios de viviendas.
Código: MF0820_2
Nivel de cualificación: 2
Asociado a la Unidad de Competencia:
UC0820_2 Montar instalaciones.
Duración: 170 horas.
UNIDAD FORMATIVA 1
Denominación: Montaje de instalaciones de enlace.
Código: UF0884
Duración: 60 horas.
Referente de competencia: Esta unidad formativa se corresponde con la RP1.
Código: UF0885
Duración: 80 horas.
UNIDAD FORMATIVA 3
Denominación: Prevención.
Código: UF0886
Duración: 30 horas.
Código: MF0821_2
Asociado a la Unidad de Competencia: UC0821_2
Duración: 230 horas.
Código: UF0886
Duración: 30 horas.
Código: MF0825_2
Asociado a la Unidad de Competencia: UC0825_2
Duración: 180 horas.
Código: MP0183
Duración: 80 horas.
"""


def test_mf_with_ufs_hours_and_uc():
    info = parse_estructura(SAMPLE)
    first = info['mf'][0]
    assert first['codigo'] == 'MF0820_2' and first['h'] == 170 and first['uc'] == 'UC0820_2'
    assert [(u['codigo'], u['h']) for u in first['ufs']] == [('UF0884', 60), ('UF0885', 80), ('UF0886', 30)]


def test_shared_uf_listed_under_every_mf():
    info = parse_estructura(SAMPLE)
    assert [u['codigo'] for u in info['mf'][1]['ufs']] == ['UF0886']


def test_mf_without_uf_and_practice_module_and_total():
    info = parse_estructura(SAMPLE)
    assert info['mf'][2]['ufs'] == [] and info['mf'][2]['h'] == 180
    assert info['mp'] == {'codigo': 'MP0183', 'h': 80}
    assert info['total_h'] == 920


def test_annex_without_hours_leaves_none():
    info = parse_estructura('Código: MF0001_1\nAsociado a la Unidad de Competencia: UC0001_1\nCódigo: UF0001\n')
    assert info['total_h'] is None
    assert info['mf'][0]['h'] is None and info['mf'][0]['ufs'][0]['h'] is None


def test_typos_in_annex_codes_are_normalised():
    # elesm0108.pdf writes MF0121-2 and UF425: without this the MF is lost and its UF hang from the previous MF.
    info = parse_estructura('Código: MF0120_2\nDuración: 180 horas\nCódigo: MF0121-2\nDuración: 150 horas\n'
                            'Código: UF425\nDuración: 50 horas\nCódigo: MP093\nDuración: 120 horas')
    assert [m['codigo'] for m in info['mf']] == ['MF0120_2', 'MF0121_2']
    assert info['mf'][1]['ufs'] == [{'codigo': 'UF0425', 'h': 50}]
    assert info['mp'] == {'codigo': 'MP0093', 'h': 120}


def test_spaces_and_missing_colon_in_annex_headers():
    info = parse_estructura('Código: MF 1323_1\nDuración: 80 horas\nCódigo MF0881_1\nDuración: 60 horas.')
    assert [(m['codigo'], m['h']) for m in info['mf']] == [('MF1323_1', 80), ('MF0881_1', 60)]


def test_hours_that_do_not_add_up_are_blanked():
    info = parse_estructura('Código: MF0001_1\nDuración: 100 horas\nCódigo: UF0001\nDuración: 30 horas\n'
                            'Código: UF0002\nDuración: 30 horas')
    assert blank_inconsistent_hours(info) == 1
    assert info['mf'][0]['h'] is None and all(u['h'] is None for u in info['mf'][0]['ufs'])
    ok = parse_estructura('Código: MF0001_1\nDuración: 60 horas\nCódigo: UF0001\nDuración: 30 horas\n'
                          'Código: UF0002\nDuración: 30 horas')
    assert blank_inconsistent_hours(ok) == 0 and ok['mf'][0]['h'] == 60


def test_total_hours_tolerates_annex_punctuation():
    # mapn0111.pdf writes «(390 horas)» and coml0309.pdf «.390 horas».
    assert parse_estructura('Duración de la formación asociada: (390 horas)')['total_h'] == 390
    assert parse_estructura('Duración de la formación asociada: .390 horas')['total_h'] == 390


def test_uf_parents_from_the_ministry_fix_two_column_annexes():
    # hotr0408.pdf is laid out in two columns: «Código: UF0063» comes out before «Código: MF0260_2»,
    # so the unit hangs from the previous module. The UF page of todofp says which MF it belongs to.
    info = parse_estructura('Código: MF0259_2\nDuración: 70 horas\nCódigo: UF0063\nDuración: 60 horas\n'
                            'Código: MF0260_2\nDuración: 130 horas\nCódigo: UF0064\nDuración: 70 horas')
    moved = apply_uf_parents(info, {'UF0063': ['MF0260_2'], 'UF0064': ['MF0260_2']})
    assert moved == 2
    assert info['mf'][0]['ufs'] == []
    assert info['mf'][1]['ufs'] == [{'codigo': 'UF0063', 'h': 60}, {'codigo': 'UF0064', 'h': 70}]
    assert blank_inconsistent_hours(info) == 0


def test_uf_parents_add_shared_unit_missing_under_a_module_and_drop_foreign_ones():
    # eles0111.pdf: the shared UF1969 is lost under MF1563_2; fmec0209.pdf prints UF0971 for UF0871.
    info = parse_estructura('Código: MF1562_2\nCódigo: UF1969\nDuración: 30 horas\nCódigo: MF1563_2\n'
                            'Código: UF0971\nDuración: 60 horas')
    apply_uf_parents(info, {'UF1969': ['MF1562_2', 'MF1563_2'], 'UF0971': ['MF0788_3']})
    assert info['mf'][0]['ufs'] == [{'codigo': 'UF1969', 'h': 30}]
    assert info['mf'][1]['ufs'] == [{'codigo': 'UF1969', 'h': 30}]


def test_uf_unknown_to_the_ministry_stays_where_the_annex_puts_it():
    info = parse_estructura('Código: MF0001_1\nCódigo: UF0001\nDuración: 30 horas')
    assert apply_uf_parents(info, {}) == 0
    assert info['mf'][0]['ufs'] == [{'codigo': 'UF0001', 'h': 30}]


# --- Plan 107: UC codes kept as printed, read in two-column annexes, and the annex's UC list ---

def _uc(text: str) -> list:
    return [(m['codigo'], m.get('uc'), m.get('uc_font')) for m in parse_estructura(text)['mf']]


def test_uc_below_the_phrase_in_the_same_column():
    # agao0108.pdf: two columns; the other column's text follows the phrase on the same line.
    text = ('  Código: MF0520_1                                   CE3.5 Identificar las medidas\n'
            '  Asociado a la Unidad de Competencia:                  protección de cultivos.\n'
            '  UC0520_1: Realizar operaciones básicas            Contenidos UC9999_9\n'
            '  Duración: 90 horas\n')
    assert _uc(text) == [('MF0520_1', 'UC0520_1', None)]


def test_uc_after_a_page_break():
    text = ('           Código: MF1790_3\n           Asociado a la Unidad de Competencia:\n\n\n'
            '                                                                cve: BOE-A-2011-20101\n'
            '           UC1790_3: Comercializar productos.\n           Duración: 90 horas\n')
    assert _uc(text) == [('MF1790_3', 'UC1790_3', None)]


def test_uc_in_the_other_column_is_not_taken():
    text = ('Código: MF0001_1                          x\n'
            'Asociado a la Unidad de Competencia:      x\n'
            '                                          UC0002_1 Otra columna\n'
            'Duración: 30 horas\n')
    assert _uc(text) == [('MF0001_1', None, None)]


def test_missing_zero_that_gives_the_module_number_is_fixed_with_the_printed_form():
    assert _uc('Código: MF0820_2\nAsociado a la Unidad de Competencia: UC820_2\n') == \
        [('MF0820_2', 'UC0820_2', 'UC820_2')]


def test_missing_zero_that_gives_another_number_is_kept_as_printed():
    # hotu0109.pdf: MF1042_2 «UC142_2»; a leading zero would make up UC0142_2.
    assert _uc('Código: MF1042_2\nAsociado a la Unidad de Competencia: UC142_2\n') == \
        [('MF1042_2', 'UC142_2', None)]


def test_lowercase_code_is_fixed_with_the_printed_form():
    assert _uc('Código: MF1605_3\nAsociado a la Unidad de Competencia: uc1605_3\n') == \
        [('MF1605_3', 'UC1605_3', 'uc1605_3')]


RELACION = """Código: ADGG0408
Relación de unidades de competencia que configuran el certificado de
profesionalidad:
UC0969_1: Realizar e integrar operaciones de apoyo administrativo básico.
UC0970_1: Transmitir y recibir información operativa.
UC1517-3: Una errata de guion.
Competencia general:
Distribuir la información. UC9999_9 no es de la lista.
"""


def test_relacion_lists_the_codes_up_to_the_next_heading():
    assert parse_relacion(RELACION) == {'ucs': ['UC0969_1', 'UC0970_1', 'UC1517_3'],
                                        'font': {'UC1517_3': 'UC1517-3'}}


def test_relacion_with_an_unreadable_title_reads_part_one_up_to_competencia_general():
    # adgn0110.pdf: the heading comes out as garbage glyphs; only «profesionalidad:» survives.
    text = ('Código: ADGN0110\nCualificación profesional de referencia:\nADG649_3 Gestión (RD 1549/2011)\n'
            '\x02\x03\x04 profesionalidad:\nUC1796_3: Asesorar.\nUC2178_3: Organizar.\n'
            'Competencia general:\nRealizar UC9999_9.\n')
    assert parse_relacion(text) == {'ucs': ['UC1796_3', 'UC2178_3'], 'font': {}}


def test_relacion_absent_gives_none():
    assert parse_relacion('Código: X\nDuración: 30 horas\n') is None


def test_corrections_missing_from_the_errata_registry_are_reported():
    result = {'ELEE0109': {'mf': [{'codigo': 'MF0820_2', 'uc': 'UC0820_2', 'uc_font': 'UC820_2'},
                                  {'codigo': 'MF0821_2', 'uc': 'UC0821_2'}]}}
    ucs_result = {'TCPF0912': {'ucs': ['UC1517_3'], 'font': {'UC1517_3': 'UC1517-3'}}}
    registry = {'errades': [{'mostrat': 'UC0820_2', 'font': 'UC820_2', 'certificat': 'ELEE0109', 'mf': 'MF0820_2'}]}
    assert unlisted_errata(result, ucs_result, registry) == ['TCPF0912 «UC1517-3»']
