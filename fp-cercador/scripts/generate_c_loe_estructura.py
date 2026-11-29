#!/usr/bin/env python3
"""
generate_c_loe_estructura.py — Genera backend/data/c_loe_estructura.json (pla 093) a partir dels
Annexos PDF dels Certificats de Profesionalitat C LOE: per certificat, els MF amb hores, les UF de
cada MF amb hores, el mòdul de pràctiques i el total oficial de la formació.

Format: {codi_certificat: {"total_h": 920|None, "mf": [{"codigo": "MF0820_2", "h": 170,
         "uc": "UC0820_2", "uc_font": "UC820_2", "ufs": [{"codigo": "UF0884", "h": 60}]}],
         "mp": {"codigo": "MP0183", "h": 80}|None}}
Només hi surt el que diu l'annex; si no dona una hora, el camp és None (no s'inventa).
Els certificats sense cap MF a l'annex (escanejat) no hi són: l'endpoint cau a bc_loe.json.

`uc` és la UC que l'annex escriu al mòdul («Asociado a la Unidad de Competencia»), tal com s'imprimeix;
només una errada evident es corregeix, i llavors `uc_font` porta la forma impresa (pla 107).

També escriu backend/data/c_loe_ucs.json (pla 107): {codi_certificat: {"ucs": ["UC0969_1", …],
"font": {"UC1517_3": "UC1517-3"}}}, les UC de l'apartat «Relación de unidades de competencia que
configuran el certificado de profesionalidad» de l'annex. És la font de quines UC té el certificat.

Ús: python3 scripts/generate_c_loe_estructura.py [--dry-run N] [--cache DIR]
Necessita `pdftotext` (poppler), xarxa i backend/data/a_loe_pares.json (del refresc); la caché de PDFs és la mateixa que la de generate_bc_loe.py.
"""
import argparse
import json
import logging
import os
import re
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(__file__))
from concurrent.futures import ThreadPoolExecutor  # noqa: E402

import requests  # noqa: E402

from generate_bc_loe import BASE_DAM, _HEADERS, own_segment  # noqa: E402

logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s', datefmt='%H:%M:%S')
logger = logging.getLogger(__name__)

_REPO_ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), '..'))
DATA_PATH = os.path.join(_REPO_ROOT, 'backend', 'data', 'ofertes.json')
BC_LOE_PATH = os.path.join(_REPO_ROOT, 'backend', 'data', 'bc_loe.json')
A_LOE_PARES_PATH = os.path.join(_REPO_ROOT, 'backend', 'data', 'a_loe_pares.json')
OUT_PATH = os.path.join(_REPO_ROOT, 'backend', 'data', 'c_loe_estructura.json')
UCS_OUT_PATH = os.path.join(_REPO_ROOT, 'backend', 'data', 'c_loe_ucs.json')
ERRADES_PATH = os.path.join(_REPO_ROOT, 'backend', 'uc_errades_font.json')

# Alguns annexos escriuen «(390 horas)» o «.390 horas».
_TOTAL_PAT = re.compile(r'Duración de la formación asociada:\s*[.(]?\s*(\d+)\s*horas', re.I)
# «Código: X» obre un mòdul o una unitat; la primera «Duración: N horas» que el segueix és la seva.
_TOKEN_PAT = re.compile(r'Código:?\s*(MF\s?\d{3,4}\s?[_-]\s?\d|UF\s?\d{3,4}|MP\s?\d{3,4})|Duración:\s*(\d+)\s*horas'
                        r'|(Asociado\s+a\s+la\s+Unidad\s+de\s+Competencia)', re.I)
# Un codi d'UC tal com s'imprimeix, també amb errades (minúscules, espai, guionet, xifres de menys o de més).
_UC_PRINTED = r'UC\s?\d{3,5}\s?[_-]?\s?\d'
_UC_STRICT = re.compile(r'UC\d{4}_\d')
# Títols que tanquen la cerca del codi d'un mòdul: ja és el bloc següent.
_STOP = re.compile(r'Duración|Código|Denominación|Capacidades', re.I)
_REL_HEAD = re.compile(r'Relaci[oó]n\s+de\s+unidades\s+de\s+competencia\s+que\s+configuran\s+el\s+certificado', re.I)
_REL_END = re.compile(r'Competencia\s+general|Entorno\s+profesional', re.I)


def _normalize(code: str) -> str:
    """Els annexos porten errades d'impremta (MF0121-2, MF 1323_1, «Código MF0881_1», UF425, MP093): es porten a MF0121_2, UF0425, MP0093."""
    num = re.search(r'\d+', code).group().zfill(4)
    return code[:2].upper() + num + ('_' + code.strip()[-1] if code.upper().startswith('MF') and re.search(r'[_-]\s*\d$', code) else '')


def uc_form(printed: str, mf_code: str | None = None) -> tuple[str, str | None]:
    """(codi que es desa, forma impresa o None). Errades evidents que es corregeixen: minúscules, espai,
    guionet, i un zero que falta al davant quan el resultat és el número del mòdul (UC820_2 a MF0820_2).
    Qualsevol altra forma es desa tal com s'imprimeix: afegir-hi un zero pot fabricar un codi que no
    surt a l'annex (UC142_2 a MF1042_2 no és UC0142_2)."""
    if _UC_STRICT.fullmatch(printed):
        return printed, None
    num, lvl = re.fullmatch(r'uc\s?(\d{3,5})\s?[_-]?\s?(\d)', printed, re.I).groups()
    if len(num) == 4 or (len(num) == 3 and mf_code and mf_code[2:6] == num.zfill(4)):
        return f'UC{num.zfill(4)}_{lvl}', printed
    return printed, None


def _uc_after(segment: str, phrase: re.Match) -> str | None:
    """Codi d'UC que segueix la frase «Asociado a la Unidad de Competencia», tal com s'imprimeix.
    El busca a la mateixa línia i, si no hi és, a les línies següents però només a la columna de la
    frase: als annexos a dues columnes la mateixa línia porta text de l'altra columna, i un salt de
    pàgina hi pot posar el peu i la capçalera pel mig."""
    line_start = segment.rfind('\n', 0, phrase.start()) + 1
    col = phrase.start() - line_start
    line_end = segment.find('\n', phrase.end())
    line_end = len(segment) if line_end == -1 else line_end
    same = re.match(r':?\s{0,8}(' + _UC_PRINTED + r')', segment[phrase.end():line_end], re.I)
    if same:
        return same.group(1)
    in_column = lambda m: col - 8 <= m.start() <= col + 3  # noqa: E731 (seag0210: 5 columnes a l'esquerra)
    for line in segment[line_end + 1:].split('\n')[:25]:
        if any(in_column(m) for m in _STOP.finditer(line)):
            return None
        below = next((m.group() for m in re.finditer(_UC_PRINTED, line, re.I) if in_column(m)), None)
        if below:
            return below
    return None


def parse_relacion(segment: str) -> dict | None:
    """UC de l'apartat «Relación de unidades de competencia que configuran el certificado de
    profesionalidad»: {'ucs': [codi], 'font': {codi corregit: forma impresa}}, o None si no s'hi troba.
    L'apartat acaba a «Competencia general». Alguns PDF porten el títol amb glifs il·legibles: llavors es
    llegeix la part I de l'annex fins a «Competencia general», on abans només hi ha denominació, codi,
    família, àrea, nivell i qualificació de referència (cap altre codi d'UC)."""
    head = _REL_HEAD.search(segment)
    if head:
        rest = segment[head.end():]
        end = _REL_END.search(rest)
        body = rest[:end.start()] if end else rest[:1500]
    else:
        end = _REL_END.search(segment[:6000])
        if not end:
            return None
        body = segment[:end.start()]
    ucs, font = [], {}
    for m in re.finditer(r'\b' + _UC_PRINTED + r'\b', body, re.I):
        code, printed = uc_form(m.group())
        if code not in ucs:
            ucs.append(code)
        if printed:
            font[code] = printed
    return {'ucs': ucs, 'font': font}


def parse_estructura(segment: str) -> dict:
    """Estructura del certificat a partir del tros de text del seu annex."""
    total = _TOTAL_PAT.search(segment)
    mfs: list[dict] = []
    mp = None
    current = None
    for m in _TOKEN_PAT.finditer(segment):
        code, hours, phrase = m.groups()
        code = _normalize(code) if code else None
        if phrase:
            printed = _uc_after(segment, m)
            if printed and mfs and 'uc' not in mfs[-1]:
                mfs[-1]['uc'], font = uc_form(printed, mfs[-1]['codigo'])
                if font:
                    mfs[-1]['uc_font'] = font
        elif code is None:
            if current is not None and current['h'] is None:
                current['h'] = int(hours)
        elif code.upper().startswith('MF'):
            current = {'codigo': code, 'h': None, 'ufs': []}
            mfs.append(current)
        elif code.upper().startswith('MP'):
            current = mp = {'codigo': code, 'h': None}
        elif mfs and not any(u['codigo'] == code for u in mfs[-1]['ufs']):
            current = {'codigo': code, 'h': None}
            mfs[-1]['ufs'].append(current)
        else:
            current = {'codigo': code, 'h': None}  # UF repetida o sense MF: la seva hora no compta
    return {'total_h': int(total.group(1)) if total else None, 'mf': mfs, 'mp': mp}


def _annex_text(codigo: str, cache_dir: str) -> str:
    """Text de l'annex amb `pdftotext -layout` (és el que ordena bé les columnes); '' si dona 404."""
    pdf = os.path.join(cache_dir, f'{codigo.lower()}.pdf')
    if not os.path.exists(pdf):
        resp = requests.get(f'{BASE_DAM}/anexos/{codigo.lower()}.pdf', headers=_HEADERS, timeout=60)
        time.sleep(1)
        if resp.status_code == 404:
            return ''
        resp.raise_for_status()
        with open(pdf, 'wb') as f:
            f.write(resp.content)
    return subprocess.run(['pdftotext', '-layout', pdf, '-'], capture_output=True, check=True,
                          text=True, encoding='utf-8', errors='replace').stdout


def _read_json(path: str) -> dict:
    if not os.path.exists(path):
        return {}
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def _contradicts_bc_loe(codigo: str, info: dict, bc_loe: dict) -> bool:
    """Els MF de l'annex no són els números de les UC de bc_loe.json (que és el que la resta de la web usa).
    Els pocs certificats amb UC corregides a mà (uc_corr_overrides.json) no es comparen."""
    ucs = bc_loe.get(codigo)
    if not ucs:
        return False
    overrides = _read_json(os.path.join(_REPO_ROOT, 'backend', 'uc_corr_overrides.json'))
    return codigo not in overrides and {m['codigo'][2:6] for m in info['mf']} != {u[2:6] for u in ucs}


def apply_uf_parents(info: dict, pares: dict) -> int:
    """Corregeix de quin MF penja cada UF amb a_loe_pares.json ({codi_uf: [codi_mf]}, de la fitxa de
    cada UF a todofp). Cal perquè els annexos a dues columnes surten de `pdftotext` amb el «Código: UF…»
    abans del «Código: MF…» del seu mòdul, i la UF queda penjada del mòdul anterior (pla 094: en 20 casos
    mirats a mà, la fitxa tenia raó sempre). Una UF que la fitxa no coneix es queda on la posa l'annex.
    Retorna quants MF han canviat de llista d'UF."""
    hours: dict[str, int] = {}
    for mf in info['mf']:
        for uf in mf['ufs']:
            if uf['h'] is not None:
                hours.setdefault(uf['codigo'], uf['h'])
    changed = 0
    for mf in info['mf']:
        parsed = [u['codigo'] for u in mf['ufs']]
        kept = [c for c in parsed if c not in pares or mf['codigo'] in pares[c]]
        missing = [uf for uf, mfs in pares.items() if mf['codigo'] in mfs and uf not in kept]
        if kept == parsed and not missing:
            continue
        mf['ufs'] = [{'codigo': c, 'h': hours.get(c)} for c in sorted(kept + missing)]
        changed += 1
    return changed


def blank_inconsistent_hours(info: dict) -> int:
    """Un MF amb UF sense hores o amb UF que no sumen les seves: les hores del MF i de les seves UF es
    buiden (el text d'alguns annexos va a dues columnes i la durada pot caure a un altre codi).
    Retorna quantes vegades ho ha fet."""
    blanked = 0
    for mf in info['mf']:
        known = [u['h'] for u in mf['ufs']]
        if mf['ufs'] and None not in known and mf['h'] is not None and sum(known) != mf['h']:
            mf['h'] = None
            for u in mf['ufs']:
                u['h'] = None
            blanked += 1
    return blanked


def unlisted_errata(result: dict, ucs_result: dict, registry: dict) -> list[str]:
    """Codis corregits que no consten a uc_errades_font.json: cal afegir-los-hi (i a fonts.html#errors)."""
    listed = {(e.get('certificat'), e.get('mf'), e['font']) for e in registry.get('errades', [])}
    out = [f"{c} {m['codigo']} «{m['uc_font']}»" for c, v in result.items() for m in v['mf']
           if m.get('uc_font') and (c, m['codigo'], m['uc_font']) not in listed]
    return out + [f"{c} «{p}»" for c, v in ucs_result.items() for p in v['font'].values() if (c, None, p) not in listed]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--dry-run', type=int, metavar='N')
    parser.add_argument('--cache', metavar='DIR', required=True)
    args = parser.parse_args()
    os.makedirs(args.cache, exist_ok=True)
    with open(DATA_PATH, encoding='utf-8') as f:
        records = json.load(f)
    c_loe = [r['codigo'] for r in records
             if r.get('grado') == 'C' and r.get('plan_antiguo') and r.get('codigo')]
    if args.dry_run:
        c_loe = c_loe[:args.dry_run]

    def load(codigo: str):
        try:
            return codigo, own_segment(_annex_text(codigo, args.cache), codigo)
        except Exception as exc:
            logger.error("%s — %s", codigo, exc)
            return codigo, None

    bc_loe = _read_json(BC_LOE_PATH)
    pares = _read_json(A_LOE_PARES_PATH)
    if not pares:
        logger.warning("Sense a_loe_pares.json: les UF es queden on les posa l'annex")
    result: dict[str, dict] = {}
    ucs_result: dict[str, dict] = {}
    blanked = moved = 0
    with ThreadPoolExecutor(max_workers=3) as pool:  # 3 baixades alhora, cadascuna amb 1 s de pausa
        for i, (codigo, segment) in enumerate(pool.map(load, c_loe), 1):
            info = parse_estructura(segment or '')
            relacion = parse_relacion(segment) if segment else None
            if relacion and relacion['ucs']:
                ucs_result[codigo] = relacion
            moved += apply_uf_parents(info, pares)
            blanked += blank_inconsistent_hours(info)
            if info['mf'] and not _contradicts_bc_loe(codigo, info, bc_loe):
                result[codigo] = info
            elif info['mf']:
                logger.warning("%s: els MF de l'annex no quadren amb bc_loe.json; no s'hi desa l'estructura", codigo)
            elif segment is not None:
                logger.warning("[%d/%d] %s: cap MF a l'annex", i, len(c_loe), codigo)

    no_hours = [c for c, v in result.items() if v['total_h'] is None or any(m['h'] is None for m in v['mf'])]
    logger.info("MF amb la llista d'UF corregida amb a_loe_pares.json: %d", moved)
    logger.info("MF amb hores buidades per incoherents: %d", blanked)
    logger.info("Certificats amb estructura: %d de %d; amb alguna hora absent: %d", len(result), len(c_loe), len(no_hours))
    logger.info("Mòduls amb UC llegida: %d; certificats amb la relació d'UC de l'annex: %d de %d",
                sum(1 for v in result.values() for m in v['mf'] if m.get('uc')), len(ucs_result), len(c_loe))
    for item in unlisted_errata(result, ucs_result, _read_json(ERRADES_PATH)):
        logger.warning("Codi d'UC corregit que no és a uc_errades_font.json: %s", item)
    if args.dry_run:
        logger.info("DRY-RUN: no s'escriu res.")
        return
    if len(result) < 0.8 * len(c_loe):
        logger.error("COBERTURA INSUFICIENT: no s'escriu el fitxer.")
        sys.exit(1)
    for path, data in ((OUT_PATH, result), (UCS_OUT_PATH, ucs_result)):
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, separators=(',', ':'))
        logger.info("Escrit %s", path)


if __name__ == '__main__':
    main()
