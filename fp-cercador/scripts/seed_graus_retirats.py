#!/usr/bin/env python3
"""
seed_graus_retirats.py — Sembrat d'un sol ús del registre de graus retirats (Pla 108).

El VPS ja no té el catàleg anterior als retirats del novembre del 2026; el Mac del
propietari en té una còpia del 2026-11-08 (backend/data/ofertes.json.bak-20261108).
Aquest script compara aquella còpia amb el catàleg actual i escriu el registre amb
la data de cada baixa, treta de refresh_history.json (cada refresc hi guarda les
denominacions que desapareixen per grau):

- vist_per_ultim_cop: el refresc anterior al que en registra la baixa;
- absent_des_de: el refresc que en registra la baixa.

Si la denominació d'un ref retirat continua al catàleg amb un altre ref (l'historial no
en veu la baixa), s'agafa el primer refresc posterior a --des-de on aquell grau perd
registres. Si tampoc n'hi ha, el ref surt a la llista d'avisos i no s'escriu res.

Ús:
  python3 scripts/seed_graus_retirats.py <ofertes_vell> <ofertes_nou> <refresh_history> <sortida> \\
      [--des-de 2026-11-08]
"""
import argparse
import json
import os
import sys

_REPO_ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(_REPO_ROOT, 'backend'))
import graus_retirats  # noqa: E402


def dates_per_ref(old: list, new: list, history: list, des_de: str) -> tuple[dict, list]:
    """{ref: (vist, absent)} dels retirats, i la llista dels que no s'han pogut datar."""
    current = {r['ref'] for r in new}
    entries = sorted((e for e in history if e.get('ts')), key=lambda e: e['ts'])
    days = [e['ts'][:10] for e in entries]
    dates: dict = {}
    unresolved: list = []
    for rec in old:
        ref, grado, den = rec['ref'], rec.get('grado'), rec.get('denominacion')
        if ref in current:
            continue
        hit = None
        for i, e in enumerate(entries):
            if days[i] <= des_de or i == 0:
                continue
            changes = e.get('changes') or {}
            if den in (changes.get('removed_by_grado') or {}).get(grado, []):
                hit = i
                break
        if hit is None:
            hit = next((i for i, e in enumerate(entries)
                        if i and days[i] > des_de and ((e.get('changes') or {}).get('grado_deltas') or {}).get(grado, 0) < 0),
                       None)
        if hit is None:
            unresolved.append(ref)
        else:
            dates[ref] = (days[hit - 1], days[hit])
    return dates, unresolved


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[1])
    ap.add_argument('old')
    ap.add_argument('new')
    ap.add_argument('history')
    ap.add_argument('out')
    ap.add_argument('--des-de', default='2026-11-08')
    args = ap.parse_args()
    load = lambda p: json.load(open(p, encoding='utf-8'))  # noqa: E731
    old, new, history = load(args.old), load(args.new), load(args.history)
    dates, unresolved = dates_per_ref(old, new, history, args.des_de)
    registry: dict = {}
    for (vist, absent) in sorted(set(dates.values())):
        tanda = {ref for ref, d in dates.items() if d == (vist, absent)}
        registry.update(graus_retirats.update_registry(
            {}, [r for r in old if r['ref'] in tanda], new, vist, absent))
        print(f'{vist} → {absent}: {len(tanda)} retirats')
    if unresolved:
        print('Sense data (no s\'escriuen):', ', '.join(unresolved))
    if os.path.exists(args.out):
        print(f'{args.out} ja existeix: no es sobreescriu')
        return 1
    graus_retirats.write_registry(registry, args.out)
    print(f'{len(registry)} graus escrits a {args.out}')
    return 2 if unresolved else 0


if __name__ == '__main__':
    sys.exit(main())
