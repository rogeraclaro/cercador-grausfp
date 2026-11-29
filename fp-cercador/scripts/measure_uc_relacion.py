#!/usr/bin/env python3
"""
measure_uc_relacion.py — Pla 107, pas 1 (mesura): quantes UC dona l'apartat «Relación de unidades de
competencia que configuran el certificado de profesionalidad» de cada annex, i quants parells de
bc_loe.json confirma.

Només lectura: no regenera c_loe_estructura.json ni escriu a backend/data/. Escriu
plans/outputs/mesura_uc_relacion.md. Necessita `pdftotext`, i xarxa si la caché és buida.
Ús: python3 scripts/measure_uc_relacion.py --cache DIR
"""
import argparse
import datetime
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
from audit_uc_literal import _load_app, deduced_ucs, edges, literal_ucs  # noqa: E402
from generate_bc_loe import own_segment  # noqa: E402
from generate_c_loe_estructura import _annex_text  # noqa: E402

_REPO_ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), '..'))
DATA_DIR = os.path.join(_REPO_ROOT, 'backend', 'data')
OUT_PATH = os.path.join(_REPO_ROOT, 'plans', 'outputs', 'mesura_uc_relacion.md')

_HEAD = re.compile(r'Relaci[oó]n\s+de\s+unidades\s+de\s+competencia\s+que\s+configuran\s+el\s+certificado', re.I)
# L'apartat acaba al títol següent de la fitxa del certificat.
_END = re.compile(r'Competencia\s+general|Entorno\s+profesional|Ocupaciones\s+o\s+puestos', re.I)
# Qualsevol forma impresa d'un codi d'UC, també les que porten errades (espais, guionet, xifres de menys).
_ANY_UC = re.compile(r'\bUC\s?\d{3,5}\s?[_\-]?\s?\d\b', re.I)
_STRICT_UC = re.compile(r'UC\d{4}_\d')


def relacion(segment: str) -> tuple[str | None, list[str]]:
    """(estat, codis tal com s'imprimeixen) de l'apartat. Estat: None si no hi és, 'sense_final' si
    no se'n troba el final (es llegeixen 1.500 caràcters), 'ok' si està delimitat, 'sense_titol' si el
    títol no es llegeix (alguns PDF el porten amb glifs il·legibles) i es llegeix la part I de l'annex
    fins a «Competencia general»: abans només hi ha denominació, codi, família, àrea, nivell i
    qualificació de referència, cap altre codi d'UC."""
    head = _HEAD.search(segment)
    if not head:
        end = _END.search(segment[:6000])
        if not end:
            return None, []
        return 'sense_titol', list(dict.fromkeys(m.group() for m in _ANY_UC.finditer(segment[:end.start()])))
    rest = segment[head.end():]
    end = _END.search(rest)
    body = rest[:end.start()] if end else rest[:1500]
    return ('ok' if end else 'sense_final'), list(dict.fromkeys(m.group() for m in _ANY_UC.finditer(body)))


def evident_fix(printed: str) -> str | None:
    """Forma `UC####_N` d'un codi amb una errada evident (minúscules, espai, guionet, un zero que falta
    al davant). None si ja és estricta o si no és una errada evident."""
    if _STRICT_UC.fullmatch(printed):
        return None
    m = re.fullmatch(r'uc\s?(\d{3,4})\s?[_\-]?\s?(\d)', printed, re.I)
    return f'UC{m.group(1).zfill(4)}_{m.group(2)}' if m else None


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--cache', required=True, metavar='DIR')
    args = parser.parse_args()
    os.makedirs(args.cache, exist_ok=True)
    app = _load_app()
    catalog = app._get_catalog()
    with open(os.path.join(DATA_DIR, 'bc_loe.json'), encoding='utf-8') as f:
        bc_loe = json.load(f)
    with open(os.path.join(DATA_DIR, 'c_loe_estructura.json'), encoding='utf-8') as f:
        est = json.load(f)
    certs = sorted({r['codigo'] for r in catalog['records']
                    if r.get('grado') == 'C' and r.get('plan_antiguo') and r.get('codigo')})

    status: dict[str, str] = {}
    printed: dict[str, list[str]] = {}
    for c in certs:
        text = _annex_text(c, args.cache)
        seg = own_segment(text, c) if text else ''
        if not text:
            status[c] = 'sense PDF'
        elif not seg:
            status[c] = 'sense segment (escanejat)'
        else:
            st, codes = relacion(seg)
            status[c] = {None: 'sense apartat', 'sense_final': 'apartat sense final', 'ok': 'apartat',
                         'sense_titol': 'apartat amb el títol il·legible'}[st]
            printed[c] = codes

    strict = {c: [p for p in v if _STRICT_UC.fullmatch(p)] for c, v in printed.items()}
    fixed = {c: [(p, evident_fix(p)) for p in v if not _STRICT_UC.fullmatch(p)] for c, v in printed.items()}
    phrase = literal_ucs(est)  # lector actual: frase de cada mòdul

    pairs = [(c, u) for c in certs for u in bc_loe.get(c, [])]
    by_strict = [(c, u) for c, u in pairs if u in strict.get(c, [])]
    by_fix = [(c, u) for c, u in pairs if u not in strict.get(c, []) and u in {f for _, f in fixed.get(c, [])}]
    by_phrase = {(c, u) for c, u in pairs if u in phrase.get(c, [])}
    by_any = set(by_strict) | by_phrase
    unconfirmed = [(c, u) for c, u in pairs if (c, u) not in by_any]
    extra = [(c, u) for c, v in strict.items() for u in v if u not in bc_loe.get(c, [])]
    # Mateix conjunt d'UC per les dues lectures, per als certificats que tenen totes dues.
    both = [c for c in certs if strict.get(c) and phrase.get(c)]
    # Contradicció: la frase d'un mòdul dona un codi que l'apartat no porta. La resta de diferències són
    # UC de l'apartat que la frase no ha capturat.
    disagree = [c for c in both if set(phrase[c]) - set(strict[c])]
    only_rel = [c for c in both if set(strict[c]) - set(phrase[c]) and c not in disagree]

    before = edges(app, deduced_ucs(), catalog)
    by_phrase_edges = edges(app, phrase, catalog)
    rel_only = edges(app, {c: v for c, v in strict.items() if v}, catalog)
    union = {c: list(dict.fromkeys(strict.get(c, []) + phrase.get(c, []))) for c in certs}
    rel_phrase = edges(app, {c: v for c, v in union.items() if v}, catalog)

    def n_conv(e: dict) -> int:
        return sum(1 for x in e.values() if x['conv'])

    count = {s: sum(1 for v in status.values() if v == s) for s in dict.fromkeys(status.values())}
    with_codes = sum(1 for v in strict.values() if v)
    nonstrict = [(c, p, f) for c, v in fixed.items() for p, f in v]
    lines = [
        "# Mesura: apartat «Relación de unidades de competencia» dels annexos (pla 107, pas 1)", '',
        f'Data: {datetime.date.today().isoformat()}. Només lectura: `c_loe_estructura.json` no es regenera. '
        'Generat per `scripts/measure_uc_relacion.py`.', '',
        "Apartat = des de «Relación de unidades de competencia que configuran el certificado» fins a "
        "«Competencia general» (o «Entorno profesional»). Hi compten els codis `UC…` tal com s'imprimeixen; "
        "«estricte» vol dir exactament `UC####_N`.", '',
        '## Annexos', '', '| Estat | Certificats |', '|---|---|',
        *[f'| {s} | {n} |' for s, n in count.items()],
        f'| **Total** | {len(certs)} |', '',
        f'- Certificats amb algun codi estricte a l\'apartat: **{with_codes}**. Codis estrictes: '
        f'{sum(len(v) for v in strict.values())}.',
        f'- Codis no estrictes a l\'apartat: {len(nonstrict)}'
        + (': ' + ', '.join(f'{c} `{p}`' + (f' → `{f}`' if f else ' (no evident)') for c, p, f in nonstrict)
           if nonstrict else '') + '.', '',
        '## Parells de `bc_loe.json` (deduïts)', '',
        '| Què | Parells |', '|---|---|',
        f'| Total | {len(pairs)} |',
        f'| Confirmats per l\'apartat (codi estricte idèntic) | {len(by_strict)} |',
        f'| Confirmats per l\'apartat només corregint una errada evident | {len(by_fix)} |',
        f'| Confirmats per la frase de cada mòdul (lector actual) | {len(by_phrase)} |',
        f'| Confirmats per l\'apartat o per la frase | {len(by_any)} |',
        f'| **No confirmats per cap de les dues** | **{len(unconfirmed)}** |', '',
        f'- Codis estrictes de l\'apartat que `bc_loe.json` no té: {len(extra)}'
        + (': ' + ', '.join(f'{c} `{u}`' for c, u in extra) if extra else '') + '.',
        f'- Certificats amb totes dues lectures: {len(both)}; l\'apartat hi afegeix UC que la frase no captura '
        f'en {len(only_rel)}; **contradiccions** (la frase dona un codi que l\'apartat no porta): {len(disagree)}'
        + (': ' + '; '.join(f'{c} (apartat {", ".join(sorted(set(strict[c]) - set(phrase[c]))) or "—"}'
                             f' / frase {", ".join(sorted(set(phrase[c]) - set(strict[c]))) or "—"})'
                             for c in disagree) if disagree else '') + '.', '',
        '## Efecte sobre les convalidacions', '',
        '| UC que es fan servir | Arestes C→D | Amb algun mòdul convalidat | Mòduls convalidats |',
        '|---|---|---|---|',
        f'| Ara (deduïdes) | {len(before)} | {n_conv(before)} | {sum(len(e["conv"]) for e in before.values())} |',
        f'| Frase de cada mòdul (pas 0) | {len(by_phrase_edges)} | {n_conv(by_phrase_edges)} | '
        f'{sum(len(e["conv"]) for e in by_phrase_edges.values())} |',
        f'| Només l\'apartat (estrictes) | {len(rel_only)} | {n_conv(rel_only)} | '
        f'{sum(len(e["conv"]) for e in rel_only.values())} |',
        f'| Apartat + frase | {len(rel_phrase)} | {n_conv(rel_phrase)} | '
        f'{sum(len(e["conv"]) for e in rel_phrase.values())} |', '',
        '## Parells no confirmats', '',
        '| Certificat | UC deduïda | Estat de l\'annex | Codis de l\'apartat |', '|---|---|---|---|',
        *[f'| {c} | {u} | {status[c]} | {", ".join(printed.get(c, [])) or "—"} |' for c, u in unconfirmed],
        '',
        '## Certificats sense apartat llegible', '',
        ', '.join(f'{c} ({s})' for c, s in status.items() if s not in ('apartat', 'apartat amb el títol il·legible'))
        or 'Cap.', '',
    ]
    with open(OUT_PATH, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))
    print(f'Escrit {OUT_PATH}: {len(by_any)} de {len(pairs)} parells confirmats, {len(unconfirmed)} no')


if __name__ == '__main__':
    main()
