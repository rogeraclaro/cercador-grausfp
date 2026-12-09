#!/usr/bin/env python3
"""
check_conforcat.py — Weekly watch on Conforcat's open data, meant to run ON the VPS from cron (standard
library only, plus python-dotenv for --email). Prints a few lines in Catalan.

Conforcat (Consorci per a la Formació Contínua de Catalunya) publishes two datasets on
analisi.transparenciacatalunya.cat:
  - hhvr-cedj: courses "previstes" (catalogue, ~4,400 rows, NO dates);
  - qv5z-dgk3: courses "programades" (with data_inici / data_final).
On 2026-12-09 qv5z-dgk3 held only 2 rows and the Power BI search showed every course as "Pendent de data",
so integrating Conforcat into the FPO search waits until scheduled courses with future dates appear. This
script says when that happens.

Exit code: 0 ready (at least --min courses start today or later), 1 not yet, 2 the API failed.
Usage: python3 scripts/check_conforcat.py [--min N] [--email]
  --email   send a mail to ADMIN_ALERT_EMAIL (Brevo, reading backend/.env) ONLY when ready. Needs the venv.
"""
import argparse
import json
import os
import sys
import urllib.parse
import urllib.request
from datetime import date

SODA = 'https://analisi.transparenciacatalunya.cat/resource'
PROGRAMADES = 'qv5z-dgk3'
PREVISTES = 'hhvr-cedj'
BACKEND = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'backend'))


def _soda(dataset: str, **params) -> list:
    url = f'{SODA}/{dataset}.json?' + urllib.parse.urlencode({f'${k}': v for k, v in params.items()})
    req = urllib.request.Request(url, headers={'User-Agent': 'GrausFP-check/1.0'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def check(min_future: int) -> tuple[int, list[str]]:
    today = date.today()
    lines = [f'GrausFP · cursos programats de Conforcat ({today:%d/%m/%Y})']
    try:
        total = int(_soda(PROGRAMADES, select='count(*)')[0]['count'])
        future = _soda(PROGRAMADES, select='count(*) AS n, min(data_inici) AS primer, max(data_inici) AS darrer',
                       where=f"data_inici >= '{today.isoformat()}T00:00:00'")[0]
        previstes = int(_soda(PREVISTES, select='count(*)')[0]['count'])
    except (OSError, ValueError, KeyError, IndexError) as exc:
        return 2, lines + [f'❌ Les dades obertes no responen: {exc}']

    n = int(future.get('n') or 0)
    ready = n >= min_future
    lines.append(f"{'✅' if ready else '⏳'} Programats amb data d'avui en endavant: {n} (de {total} files)"
                 + (f" · del {future['primer'][:10]} al {future['darrer'][:10]}" if n else ''))
    lines.append(f'Catàleg previst (sense dates): {previstes} cursos')
    lines.append('Ja es pot planificar la integració al cercador FPO.' if ready
                 else f'Encara no: cal que n\'hi hagi almenys {min_future}.')
    return (0 if ready else 1), lines


def send(text: str) -> None:
    from dotenv import load_dotenv          # the venv has it (backend requirement)
    load_dotenv(os.path.join(BACKEND, '.env'))
    sys.path.insert(0, BACKEND)
    import email_service                    # reads the SMTP settings from the environment on import
    to = os.environ.get('ADMIN_ALERT_EMAIL')
    if not to:
        raise SystemExit('ADMIN_ALERT_EMAIL no és al .env: no s\'ha enviat cap correu')
    email_service.send_email(to, 'GrausFP · Conforcat ja té cursos programats', text)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--min', type=int, default=50, dest='min_future', metavar='N')
    parser.add_argument('--email', action='store_true')
    args = parser.parse_args()
    code, lines = check(args.min_future)
    text = '\n'.join(lines)
    print(text)
    if args.email and code == 0:
        send(text)
    return code


if __name__ == '__main__':
    sys.exit(main())
