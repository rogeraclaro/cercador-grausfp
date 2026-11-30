"""Plan 103, part 2: measure the "related grades" of each SEPE specialty.

Crosses, by normalised name, the occupations the SEPE lists in each programme
(backend/data/sepe_programes.json, plan 100) with the occupations of the grades
(backend/data/ocupaciones.json). Read-only: writes only the markdown report.

Usage (from fp-cercador/):  python3 scripts/measure_sepe_graus_relacionats.py [output.md]
"""
import collections
import json
import os
import random
import re
import sys
import unicodedata
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'backend', 'data')
FORCED = ['SSCE22', 'IFCD0025']
SAMPLE = 30
SEED = 103


def norm(text):
    """Same normalisation as app._norm_ocup (the occupation search)."""
    s = (text or '').lower()
    s = ''.join(c for c in unicodedata.normalize('NFD', s) if unicodedata.category(c) != 'Mn')
    s = re.sub(r'/\s+', '/', s)
    return re.sub(r'\s+', ' ', s).strip()


_GENDER = re.compile(r'/(a|as|es|ora|oras)\b|\((a|as)\)')


def norm_loose(text):
    """Sensitivity check only: also drops gender endings ("mozos/as" → "mozos")."""
    return re.sub(r'\s+', ' ', _GENDER.sub('', norm(text))).strip()


def load(name):
    with open(os.path.join(DATA, name), encoding='utf-8') as f:
        return json.load(f)


def grade_key(e):
    return (e['grado'], e.get('codigo') or e['denominacion'])


def main(out_path):
    programes = load('sepe_programes.json')
    especs = {e['codi']: e for e in load('sepe_especs.json') if isinstance(e, dict) and e.get('codi')}
    ocupaciones = load('ocupaciones.json')

    grades_by = {'exact': collections.defaultdict(dict), 'loose': collections.defaultdict(dict)}
    for e in ocupaciones:
        for mode, fn in (('exact', norm), ('loose', norm_loose)):
            grades_by[mode][fn(e['ocupacio'])][grade_key(e)] = e

    def related(codi, mode):
        fn = norm if mode == 'exact' else norm_loose
        out, names = {}, []
        for o in programes.get(codi, {}).get('ocupacions') or []:
            hit = grades_by[mode].get(fn(o['nom']))
            if hit:
                names.append(o['nom'])
                out.update(hit)
        return out, names

    in_catalog = [c for c in programes if c in especs]
    with_occ = [c for c in in_catalog if programes[c].get('ocupacions')]
    sepe_names = {o['nom'] for c in with_occ for o in programes[c]['ocupacions']}
    stats = {}
    for mode, fn in (('exact', norm), ('loose', norm_loose)):
        counts = {c: len(related(c, mode)[0]) for c in with_occ}
        buckets = collections.Counter()
        for n in counts.values():
            buckets['0' if n == 0 else '1' if n == 1 else '2–5' if n <= 5 else '6–20' if n <= 20 else '>20'] += 1
        stats[mode] = {
            'names': sum(1 for n in sepe_names if fn(n) in grades_by[mode]),
            'with_grade': sum(1 for n in counts.values() if n),
            'buckets': buckets,
            'counts': counts,
        }

    rng = random.Random(SEED)
    pool = sorted(c for c, n in stats['exact']['counts'].items() if n and c not in FORCED)
    sample = FORCED + rng.sample(pool, min(SAMPLE - len(FORCED), len(pool)))

    lines = [
        f'# Pla 103, part 2: «graus relacionats» de les especialitats SEPE ({date.today().isoformat()})',
        '',
        'Generat per `scripts/measure_sepe_graus_relacionats.py` (només lectura). Creuament pel **nom',
        'normalitzat** de l\'ocupació (minúscules, sense accents, la mateixa normalització que la cerca per',
        'ocupació): les ocupacions que el SEPE posa al programa de cada especialitat (`sepe_programes.json`)',
        'contra les ocupacions dels graus (`ocupaciones.json`). Cap de les dues fonts porta un codi comú: el',
        'SEPE dona codis CNO de 8 xifres, `ocupaciones.json` només noms.',
        '',
        '## Xifres',
        '',
        f'- Especialitats del catàleg amb programa: {len(in_catalog)}; amb alguna ocupació informada: '
        f'{len(with_occ)}.',
        f'- Noms d\'ocupació diferents del SEPE: {len(sepe_names)}; dels graus: '
        f'{len(grades_by["exact"])}.',
        '',
        '| | Nom exacte | Sense terminacions de gènere («/as», «(a)») |',
        '|---|---|---|',
        f'| Noms del SEPE que surten també als graus | {stats["exact"]["names"]} | {stats["loose"]["names"]} |',
        f'| Especialitats amb algun grau relacionat | {stats["exact"]["with_grade"]} | {stats["loose"]["with_grade"]} |',
    ]
    for b in ('0', '1', '2–5', '6–20', '>20'):
        lines.append(f'| … amb {b} graus | {stats["exact"]["buckets"][b]} | {stats["loose"]["buckets"][b]} |')
    lines += [
        '',
        'La segona columna és només per veure quant depèn el resultat de la manera d\'escriure el nom; la',
        'part 1 (cerca per ocupació) fa servir la primera regla.',
        '',
        f'## {len(sample)} exemples (SSCE22 i IFCD0025 forçats, la resta a l\'atzar amb llavor {SEED})',
        '',
        'Per a cada especialitat: les ocupacions que casen i els graus que se\'n deduirien (fins a 8).',
        '',
    ]
    for codi in sample:
        grades, names = related(codi, 'exact')
        title = especs[codi].get('titol_mostra') or especs[codi].get('titol_es') or codi
        lines.append(f'### {codi} — {title}')
        lines.append('')
        if not grades:
            lines.append('- Cap grau relacionat amb nom exacte.')
            loose, _ = related(codi, 'loose')
            if loose:
                lines.append(f'- Sense terminacions de gènere: {len(loose)} graus.')
        else:
            lines.append('- Ocupacions que casen: ' + '; '.join(sorted(set(names))))
            ordered = sorted(grades.values(), key=lambda e: (e['grado'], e['denominacion']))
            for e in ordered[:8]:
                lines.append(f'- {e["grado"]} {e.get("codigo") or ""} {e["denominacion"]} ({e["familia"]})'.replace('  ', ' '))
            if len(ordered) > 8:
                lines.append(f'- … i {len(ordered) - 8} més')
        lines.append('')
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))
    print(out_path)
    print({m: {k: v for k, v in s.items() if k != 'counts'} for m, s in stats.items()})


if __name__ == '__main__':
    default = os.path.join(ROOT, 'plans', 'outputs', f'sepe-graus-relacionats-{date.today().isoformat()}.md')
    main(sys.argv[1] if len(sys.argv) > 1 else default)
