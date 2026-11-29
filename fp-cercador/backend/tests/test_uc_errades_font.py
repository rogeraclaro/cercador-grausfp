"""Plan 107: the UC codes shown corrected and the annex discrepancies are listed on fonts.html#errors."""
import json
import os
import re

_BACKEND = os.path.join(os.path.dirname(__file__), '..')


def _registry() -> dict:
    with open(os.path.join(_BACKEND, 'uc_errades_font.json'), encoding='utf-8') as f:
        return json.load(f)


def _table_rows(table_id: str) -> list[str]:
    with open(os.path.join(_BACKEND, '..', 'frontend', 'fonts.html'), encoding='utf-8') as f:
        page = re.sub(r'\s+', ' ', f.read())
    table = re.search(rf'<table [^>]*id="{table_id}".*?<tbody>(.*?)</tbody>', page).group(1)
    return re.findall(r'<tr>.*?</tr>', table)


def test_every_corrected_code_is_on_the_sources_page():
    errades = _registry()['errades']
    rows = _table_rows('uc-errades')
    assert len(rows) == len(errades)
    for e, row in zip(errades, rows):
        doc = e.get('document') or e['certificat']
        assert doc in row and (e.get('mf') or '') in row, e
        assert f'<td><code>{e["font"]}</code></td> <td><code>{e["mostrat"]}</code></td>' in row, e


def test_every_annex_discrepancy_is_on_the_sources_page():
    discrepancies = _registry()['discrepancies']
    rows = _table_rows('uc-discrepancies')
    assert len(rows) == len(discrepancies)
    for d, row in zip(discrepancies, rows):
        assert f'<code>{d["certificat"]}</code>' in row and f'<td><code>{d["mf"]}</code></td>' in row, d
        assert f'<td><code>{d["uc_modul"]}</code></td>' in row, d
        assert all(f'<code>{u}</code>' in row for u in d['relacio']), d


def test_corrections_are_only_evident_typos():
    # Decision 3 of plan 107: a missing zero, a space, a hyphen or lowercase; never another number.
    for e in _registry()['errades']:
        digits = re.sub(r'\D', '', e['font'])
        assert e['mostrat'] == 'UC' + digits[:-1].zfill(4) + '_' + digits[-1], e
        if e.get('mf'):
            assert e['mostrat'][2:] == e['mf'][2:], e
