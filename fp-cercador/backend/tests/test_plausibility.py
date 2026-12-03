"""
test_plausibility.py — Guards of the secondary data files (plan 111, block 2).

An empty or too short snapshot never replaces the previous file: SOC, ocupaciones.json and the
centres files. No network; everything in tmp_path.
"""
import json
import os
import sys

import pytest

from scrapers import centres_scraper as cs
from scrapers import plausibility as pl
from scrapers import soc_scraper

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'scripts'))


def _write(path, data):
    path.write_text(json.dumps(data), encoding='utf-8')
    return path


# --- Rule ---

@pytest.mark.parametrize('prev, new, ok', [
    (0, 1, True), (0, 0, False), (10, 5, True), (10, 4, False), (10, 0, False), (10, 30, True),
])
def test_is_plausible(prev, new, ok):
    assert pl.is_plausible(prev, new) is ok


def test_count_entries(tmp_path):
    assert pl.count_entries(str(tmp_path / 'missing.json')) == 0
    assert pl.count_entries(str(_write(tmp_path / 'l.json', [1, 2, 3]))) == 3
    assert pl.count_entries(str(_write(tmp_path / 'd.json', {'a': 1}))) == 1
    (tmp_path / 'bad.json').write_text('{no', encoding='utf-8')
    assert pl.count_entries(str(tmp_path / 'bad.json')) == 0


def test_require_plausible_message(tmp_path):
    path = _write(tmp_path / 'x.json', list(range(10)))
    with pytest.raises(pl.ImplausibleDataError, match=r"x.json: 4 entrades \(abans 10\)"):
        pl.require_plausible(str(path), 4, 'x.json')
    pl.require_plausible(str(path), 5, 'x.json')



def test_refresh_allow_drop_turns_the_guard_off(tmp_path, monkeypatch):
    """Same switch as the main catalogue, for a real drop at the source."""
    path = _write(tmp_path / 'x.json', list(range(10)))
    monkeypatch.setenv('REFRESH_ALLOW_DROP', '1')
    pl.require_plausible(str(path), 1, 'x.json')
    monkeypatch.setenv('REFRESH_ALLOW_DROP', '0')
    with pytest.raises(pl.ImplausibleDataError):
        pl.require_plausible(str(path), 1, 'x.json')

# --- SOC ---

def _soc(n):
    return {'cursos': [{'idCurs': i} for i in range(n)], 'especs': [{'codi': 'X'}], 'centres': [{'id': 1}]}


def test_soc_short_snapshot_keeps_all_three_files(tmp_path):
    soc_scraper.write_soc_data(_soc(10), str(tmp_path))
    before = {f: (tmp_path / f).read_text() for f in ('soc_cursos.json', 'soc_especs.json', 'soc_centres.json')}
    for n in (0, 4):
        with pytest.raises(pl.ImplausibleDataError):
            soc_scraper.write_soc_data(_soc(n), str(tmp_path))
        assert {f: (tmp_path / f).read_text() for f in before} == before
    soc_scraper.write_soc_data(_soc(5), str(tmp_path))
    assert len(json.loads((tmp_path / 'soc_cursos.json').read_text())) == 5


# --- ocupaciones.json ---

@pytest.fixture
def gen():
    pytest.importorskip('pdfplumber')
    import generate_ocupaciones
    return generate_ocupaciones


def test_ocupaciones_write_is_guarded_and_atomic(gen, tmp_path):
    path = tmp_path / 'ocupaciones.json'
    gen.write_entries([{'ocupacio': str(i)} for i in range(10)], str(path))
    before = path.read_text()
    for entries in ([], [{'ocupacio': 'a'}] * 4):
        with pytest.raises(pl.ImplausibleDataError):
            gen.write_entries(entries, str(path))
        assert path.read_text() == before
    gen.write_entries([{'ocupacio': 'a'}] * 6, str(path))
    assert len(json.loads(path.read_text())) == 6
    assert sorted(os.listdir(tmp_path)) == ['ocupaciones.json']


# --- Centres ---

@pytest.fixture
def centres_paths(tmp_path, monkeypatch):
    monkeypatch.setattr(cs, '_DATA_DIR', str(tmp_path))
    monkeypatch.setattr(cs, '_CENTRES_PATH', str(tmp_path / 'centres.json'))
    monkeypatch.setattr(cs, '_OFERTA_CENTRES_PATH', str(tmp_path / 'oferta_centres.json'))
    _write(tmp_path / 'centres.json', [{'id': str(i)} for i in range(4)])
    _write(tmp_path / 'oferta_centres.json', {f'ref{i}': ['1'] for i in range(10)})
    return tmp_path


def _prod(tmp_path):
    return {f: (tmp_path / f).read_text() for f in ('centres.json', 'oferta_centres.json')}


def test_centres_intermediate_saves_never_touch_production(centres_paths):
    before = _prod(centres_paths)
    cs._save({'9': {'id': '9'}}, {'refA': ['9']})
    assert _prod(centres_paths) == before
    assert json.loads((centres_paths / 'oferta_centres.json.partial').read_text()) == {'refA': ['9']}


def test_centres_final_save_needs_half_of_the_refs(centres_paths):
    before = _prod(centres_paths)
    with pytest.raises(pl.ImplausibleDataError):
        cs._save({'1': {'id': '1'}}, {f'ref{i}': ['1'] for i in range(4)}, final=True)
    assert _prod(centres_paths) == before
    cs._save({'1': {'id': '1'}}, {'refA': ['1']})                       # leaves .partial files
    cs._save({'1': {'id': '1'}}, {f'ref{i}': ['1'] for i in range(5)}, final=True)
    assert len(json.loads((centres_paths / 'oferta_centres.json').read_text())) == 5
    assert not any(p.name.endswith('.partial') for p in centres_paths.iterdir())


def test_centres_failure_mid_scrape_keeps_production(centres_paths, monkeypatch):
    before = _prod(centres_paths)

    def boom(on_progress=None):
        cs._save({'1': {'id': '1'}}, {'refA': ['1']})   # an intermediate save, then the scrape fails
        raise RuntimeError('429 persistent')

    monkeypatch.setattr(cs, 'scrape_centres', boom)
    with pytest.raises(RuntimeError):
        cs.build_centres_data()
    assert _prod(centres_paths) == before
