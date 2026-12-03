#!/usr/bin/env python3
"""
check_weekly_refresh.py — Short health check after the Sunday refresh, meant to run ON the VPS
(standard library only) and to be read on a phone: prints a few lines in Catalan.

Checks:
  1. the refresh is not running and its last success is today;
  2. c_ecp.json (plan 106) exists, was written today and covers every new-plan Grado C of ofertes.json;
  3. SEPE titles use lowercase after ": " (commit bf2bcd8, applied by the SEPE catalogue refresh).

Exit code: 0 all OK, 1 something to look at, 2 refresh still running (try again later).
Usage: python3 scripts/check_weekly_refresh.py [--api http://127.0.0.1:8033]
"""
import argparse
import json
import os
import re
import sys
import urllib.request
from datetime import date

DATA = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'backend', 'data'))
LOMLOE_C = re.compile(r'^[A-Z]{3}_C_\d{3}_\d[A-Z]$')
# Capital after ": " where display_title would now lowercase it: a capital followed by lowercase
# letters. Proper nouns (Microsoft, Excel…) also match, so this is a count, not a failure by itself.
COLON_CAPITAL = re.compile(r': [A-ZÁÉÍÓÚÑ][a-záéíóúñ]')


def _load(name):
    with open(os.path.join(DATA, name), encoding='utf-8') as f:
        return json.load(f)


def _mdate(name):
    return date.fromtimestamp(os.path.getmtime(os.path.join(DATA, name)))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--api', default='http://127.0.0.1:8033')
    args = parser.parse_args()
    today = date.today()
    lines, problems = [f'GrausFP · comprovació del refresc ({today:%d/%m/%Y})'], 0

    try:
        with urllib.request.urlopen(args.api + '/api/refresh-status', timeout=20) as r:
            status = json.load(r)
    except OSError as exc:
        print('\n'.join(lines + [f'❌ L\'API no respon: {exc}']))
        return 1
    if status.get('status') == 'running':
        print('\n'.join(lines + [f"⏳ El refresc encara és en marxa (fase: {status.get('phase') or '?'}). "
                                 'Torna-ho a provar més tard.']))
        return 2
    last = (status.get('last_success') or '')[:10]
    ok = last == today.isoformat()
    problems += not ok
    lines.append(f"{'✅' if ok else '❌'} Últim refresc correcte: {last or 'cap'}"
                 + ('' if ok else ' (no és d\'avui)')
                 + (f" · errors: {len(status['errors'])}" if status.get('errors') else ''))

    try:
        c_ecp = _load('c_ecp.json')
        written = _mdate('c_ecp.json')
        codes = {r['codigo'] for r in _load('ofertes.json')
                 if r.get('grado') == 'C' and LOMLOE_C.match(r.get('codigo') or '')}
        missing = sorted(codes - set(c_ecp))
        ok = written == today and not missing and 'SSC_C_004_4B' in c_ecp
        problems += not ok
        lines.append(f"{'✅' if ok else '❌'} c_ecp.json: {len(set(c_ecp) & codes)}/{len(codes)} C del pla nou, "
                     f"escrit el {written:%d/%m}"
                     + (f" · falten {len(missing)}: {', '.join(missing[:8])}{'…' if len(missing) > 8 else ''}"
                        if missing else ''))
    except FileNotFoundError:
        problems += 1
        lines.append('❌ c_ecp.json no existeix (el refresc no l\'ha escrit)')

    sepe = _load('sepe_especs.json')
    coaching = next((r.get('titol_mostra') for r in sepe
                     if (r.get('titol_es') or '').startswith('COACHING: DESARROLLO')), None)
    n_caps = sum(1 for r in sepe if COLON_CAPITAL.search(r.get('titol_mostra') or ''))
    ok = coaching == 'Coaching: desarrollo de personas'
    problems += not ok
    lines.append(f"{'✅' if ok else '❌'} Títols SEPE (escrits el {_mdate('sepe_especs.json'):%d/%m}): "
                 f"«{coaching}» · {n_caps} encara amb majúscula després de «: »")

    lines.append('Tot correcte.' if not problems else f'{problems} punt(s) per revisar.')
    print('\n'.join(lines))
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
