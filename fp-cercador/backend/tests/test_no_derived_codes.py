"""Plan 107: no production code builds a UC or MF code out of another code («0 invents o inferències»)."""
import pathlib
import re

_BACKEND = pathlib.Path(__file__).resolve().parent.parent
_BUILD = re.compile(r"""['"](UC|MF)['"]\s*\+|\bf['"](UC|MF)\{""")


def test_no_production_code_builds_a_uc_or_mf_code():
    # backend/*.py only: tests/ and the generators (scrapers/, scripts/) are out of scope.
    found = []
    for path in sorted(_BACKEND.glob('*.py')):
        for n, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
            # `uc_key` is the join key into bc_loe.json (certificate ↔ its B modules); it is never shown.
            if _BUILD.search(line) and not line.strip().startswith('uc_key ='):
                found.append(f'{path.name}:{n}: {line.strip()}')
    assert found == []
