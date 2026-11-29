#!/usr/bin/env python3
"""
audit_uc_literal.py — Pla 107, pas 0: què passaria si la web només fes servir codis UC llegits.

Compara, amb les dades locals de backend/data/:
  - bc_loe.json (els «UC» són capçaleres MF de l'annex amb el prefix canviat: deduïts);
  - c_loe_estructura.json, camp `uc` de cada MF (frase «Asociado a la Unidad de Competencia» de
    l'annex: llegit).

Escriu plans/outputs/audit_uc_literal.md amb:
  1. per certificat, els mòduls MF i la UC llegida de cada un (o per què no n'hi ha);
  2. els mòduls on la UC llegida té un altre número que el MF;
  3. l'efecte sobre les arestes C→D amb convalidació (abans / només UC llegides), amb la llista de
     les que canvien, i sobre «certificats que porten aquestes UC» i els mòduls B de «Què em falta?».

Només lectura: no escriu res a backend/data/ ni a la BD (fa servir una BD temporal i no engega el
scheduler). Sense xarxa. Ús: python3 scripts/audit_uc_literal.py
"""
import datetime
import json
import os
import sys
import tempfile

_REPO_ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), '..'))
BACKEND = os.path.join(_REPO_ROOT, 'backend')
DATA_DIR = os.path.join(BACKEND, 'data')
OUT_PATH = os.path.join(_REPO_ROOT, 'plans', 'outputs', 'audit_uc_literal.md')

# Certificats que el recompte del 2026-11-28 (plans/outputs/recompte_uc_annexos.md) no va poder llegir.
_NO_PDF = {'COML0121_1', 'AFDA0119_2', 'FMEC0119_2', 'FMEC0219_2', 'FMEC0319_2'}
_SCANNED = {'EOCH0108', 'MAMD0209', 'ARGI0310', 'HOTU0111', 'MAPU0112', 'SANT0108', 'AFDA0111',
            'INAJ0110', 'QUIB0108'}


def _load_app():
    """Importa app.py amb una BD temporal i sense engegar el scheduler (l'import fa les dues coses)."""
    sys.path.insert(0, BACKEND)
    os.environ.setdefault('ADMIN_TOKEN', 'audit')
    os.environ['DB_PATH'] = os.path.join(tempfile.mkdtemp(), 'audit.db')
    import scheduler_service
    scheduler_service.init_scheduler = lambda: None
    import app
    return app


def _read(name: str) -> dict:
    with open(os.path.join(DATA_DIR, name), encoding='utf-8') as f:
        return json.load(f)


def deduced_ucs() -> dict:
    """El que la web feia servir abans del pla 107: bc_loe.json amb uc_corr_overrides.json."""
    ucs = dict(_read('bc_loe.json'))
    with open(os.path.join(BACKEND, 'uc_corr_overrides.json'), encoding='utf-8') as f:
        ucs.update({k: v for k, v in json.load(f).items() if isinstance(v, list)})
    return ucs


def literal_ucs(estructura: dict, skip: set = frozenset()) -> dict:
    """{certificat: [UC llegides]} del camp `uc` de c_loe_estructura.json; `skip`: {(cert, mf)} a excloure."""
    out = {}
    for cert, info in estructura.items():
        ucs = [m['uc'] for m in info['mf'] if m.get('uc') and (cert, m['codigo']) not in skip]
        if ucs:
            out[cert] = list(dict.fromkeys(ucs))
    return out


def edges(app, loe_ucs: dict, catalog: dict) -> dict:
    """{(cert, ref_cicle): {conv: [núm. mòdul], derogada}}: la mateixa tria que _get_c_loe_corr."""
    out = {}
    for cert, ucs in loe_ucs.items():
        if not isinstance(ucs, list):
            continue
        for c in app._corr_cycles_for(ucs, catalog):
            key = (cert, c['ref'])
            if key not in out or len(c['moduls_convalidats']) > len(out[key]['conv']):
                out[key] = {'conv': c['moduls_convalidats'], 'derogada': c['derogada'],
                            'total': c['moduls_cicle'], 'denominacion': c['denominacion']}
    return out


def certs_by_uc_pairs(app, loe_ucs: dict, catalog: dict) -> set:
    """{(ref_cicle, UC, cert)} de _corr_certs_by_uc amb aquestes UC."""
    orig = app._get_loe_ucs
    app._get_loe_ucs = lambda: loe_ucs
    try:
        return {(ref, uc, c['codigo']) for ref, entry in app._get_d_uc_corr().items()
                for uc, certs in app._corr_certs_by_uc(entry, catalog).items() for c in certs}
    finally:
        app._get_loe_ucs = orig


def _fmt_conv(e: dict | None) -> str:
    if not e:
        return '—'
    total = f"/{e['total']}" if e['total'] else ''
    return f"{len(e['conv'])}{total} ({', '.join(e['conv']) or '—'})" + (' derogada' if e['derogada'] else '')


def main() -> None:
    app = _load_app()
    catalog = app._get_catalog()
    bc_loe = _read('bc_loe.json')
    est = _read('c_loe_estructura.json')
    certs = sorted({r['codigo'] for r in _read('ofertes.json')
                    if r.get('grado') == 'C' and r.get('plan_antiguo') and r.get('codigo')})
    lines: list[str] = []
    w = lines.append

    # --- 1. Per certificat -------------------------------------------------------------------------
    pairs_deduced = sum(len(v) for v in bc_loe.values())
    mods = [(c, m) for c in certs if c in est for m in est[c]['mf']]
    with_uc = [(c, m) for c, m in mods if m.get('uc')]
    certs_any = {c for c, _ in with_uc}
    no_struct = [c for c in certs if c not in est]
    bc_confirmed = sum(1 for c, ucs in bc_loe.items() for u in ucs
                       if c in est and u in {m.get('uc') for m in est[c]['mf']})

    rows = []
    reasons = {'altres': 0, 'cap': 0}
    for c in certs:
        if c not in est:
            why = ('annex sense PDF (404)' if c in _NO_PDF else 'annex escanejat' if c in _SCANNED
                   else "sense estructura (els MF de l'annex no quadren amb bc_loe.json)")
            rows.append(f"| {c} | — | {why}; bc_loe.json (deduït): {', '.join(bc_loe.get(c, [])) or '—'} |")
            continue
        has_any = any(m.get('uc') for m in est[c]['mf'])
        parts, missing = [], []
        for m in est[c]['mf']:
            parts.append(f"{m['codigo']} → {m.get('uc') or '—'}")
            if not m.get('uc'):
                missing.append(m['codigo'])
                reasons['altres' if has_any else 'cap'] += 1
        why = ('' if not missing else
               f"sense UC llegida: {', '.join(missing)} (" +
               ("l'annex la dona en altres mòduls" if has_any else "cap UC llegida al certificat") + ')')
        rows.append(f"| {c} | {'; '.join(parts)} | {why} |")

    # --- 2. Discrepàncies --------------------------------------------------------------------------
    disc = [(c, m['codigo'], m['uc']) for c, m in with_uc if m['uc'][2:] != m['codigo'][2:]]
    disc_set = {(c, mf) for c, mf, _ in disc}

    # --- 3. Efecte ---------------------------------------------------------------------------------
    before = edges(app, deduced_ucs(), catalog)
    lit = literal_ucs(est)
    after = edges(app, lit, catalog)
    after_strict = edges(app, literal_ucs(est, disc_set), catalog)
    changed = sorted(k for k in set(before) | set(after)
                     if (before.get(k) or {}).get('conv') != (after.get(k) or {}).get('conv')
                     or (before.get(k) or {}).get('derogada') != (after.get(k) or {}).get('derogada'))
    pb, pa = certs_by_uc_pairs(app, deduced_ucs(), catalog), certs_by_uc_pairs(app, lit, catalog)

    # Mòduls B del pla antic a «Què em falta?»: UC deduïda ('UC' + número) contra les llegides als annexos.
    read_by_mf: dict[str, set] = {}
    for c, m in with_uc:
        read_by_mf.setdefault(m['codigo'], set()).add(m['uc'])
    b_codes = sorted({r['codigo'] for r in catalog['records'] if r.get('grado') == 'B'
                      and r.get('plan_antiguo') and (r.get('codigo') or '').startswith('MF')})
    b_same = sum(1 for b in b_codes if read_by_mf.get(b) == {'UC' + b[2:]})
    b_other = [b for b in b_codes if len(read_by_mf.get(b, ())) == 1 and read_by_mf[b] != {'UC' + b[2:]}]
    b_multi = [b for b in b_codes if len(read_by_mf.get(b, ())) > 1]
    b_none = sum(1 for b in b_codes if b not in read_by_mf)

    today = datetime.date.today().isoformat()
    head = [
        '# Auditoria: codis UC llegits contra deduïts (pla 107, pas 0)', '',
        f'Data: {today}. Només lectura, dades locals de `backend/data/`. Generat per '
        '`scripts/audit_uc_literal.py`.', '',
        "«Llegida» = camp `uc` de `c_loe_estructura.json` (frase «Asociado a la Unidad de Competencia» "
        "de l'annex, lector actual). «Deduïda» = `bc_loe.json` (capçalera MF amb el prefix canviat) més "
        "`uc_corr_overrides.json`, que és el que fa servir avui la web (`_get_loe_ucs`).", '',
        '## Resum', '',
        '| Què | Quant |', '|---|---|',
        f'| Certificats del pla antic al catàleg | {len(certs)} |',
        f'| — amb estructura (`c_loe_estructura.json`) / sense | {len(certs) - len(no_struct)} / {len(no_struct)} |',
        f'| — amb alguna UC llegida / sense cap | {len(certs_any)} / {len(certs) - len(certs_any)} |',
        f'| Mòduls MF amb estructura | {len(mods)} |',
        f'| — amb UC llegida | {len(with_uc)} |',
        f"| — sense: l'annex la dona en altres mòduls del certificat | {reasons['altres']} |",
        f"| — sense: cap UC llegida a tot el certificat | {reasons['cap']} |",
        f'| Parells certificat–UC de `bc_loe.json` (deduïts) | {pairs_deduced} |',
        f'| — confirmats per una UC llegida al mateix certificat | {bc_confirmed} |',
        f'| Mòduls amb UC llegida d\'un altre número que el MF | {len(disc)} |', '',
        '## Efecte sobre les convalidacions', '',
        '| Què | Ara (deduïdes) | Només llegides | Llegides sense les discrepàncies |', '|---|---|---|---|',
        f'| Arestes certificat→cicle amb convalidació | {len(before)} | {len(after)} | {len(after_strict)} |',
        f'| — amb algun mòdul convalidat (la resta només té files a mitges) '
        f'| {sum(1 for e in before.values() if e["conv"])} | {sum(1 for e in after.values() if e["conv"])} '
        f'| {sum(1 for e in after_strict.values() if e["conv"])} |',
        f'| Certificats amb alguna aresta | {len({c for c, _ in before})} | {len({c for c, _ in after})} '
        f'| {len({c for c, _ in after_strict})} |',
        f'| Mòduls convalidats (suma de totes les arestes) | {sum(len(e["conv"]) for e in before.values())} '
        f'| {sum(len(e["conv"]) for e in after.values())} | {sum(len(e["conv"]) for e in after_strict.values())} |',
        f'| Parells (cicle, UC de la taula, certificat) de «certificats que les inclouen» | {len(pb)} | {len(pa)} | — |', '',
        f'- Arestes que canvien (llegides contra ara): **{len(changed)}** — desapareixen '
        f'{sum(1 for k in changed if k not in after)}, apareixen {sum(1 for k in changed if k not in before)}, '
        f'canvien de mòduls {sum(1 for k in changed if k in before and k in after)}.',
        f'- «Certificats que les inclouen»: es perden {len(pb - pa)} parells i n\'apareixen {len(pa - pb)}.',
        f'- Arestes que depenen d\'una discrepància (hi són amb «només llegides» i no sense les discrepàncies, '
        f'o hi canvien): {sum(1 for k in after if after_strict.get(k, {}).get("conv") != after[k]["conv"])}.', '',
        '### Mòduls B del pla antic a «Què em falta?» (`held_ucs`)', '',
        f'Avui cada mòdul `MF####_N` aporta `UC####_N`. Dels {len(b_codes)} mòduls B del pla antic del catàleg:', '',
        f'- {b_same}: els annexos hi llegeixen una sola UC i és la del mateix número (el resultat no canvia);',
        f'- {len(b_other)}: hi llegeixen una sola UC, d\'un altre número: {", ".join(f"{b} → {next(iter(read_by_mf[b]))}" for b in b_other) or "cap"};',
        f'- {len(b_multi)}: diferents annexos hi llegeixen UC diferents: '
        f'{", ".join(f"{b} → {"/".join(sorted(read_by_mf[b]))}" for b in b_multi) or "cap"};',
        f'- {b_none}: cap annex hi llegeix cap UC (deixarien d\'aportar-ne).', '',
    ]
    lines[:0] = head

    w('## Arestes que canvien (només UC llegides contra ara)')
    w('')
    w('| Certificat | Cicle | Ara | Només llegides |')
    w('|---|---|---|---|')
    for cert, ref in changed:
        e = before.get((cert, ref)) or after.get((cert, ref))
        w(f"| {cert} | {e['denominacion'] or ref} (`{ref}`) | {_fmt_conv(before.get((cert, ref)))} "
          f"| {_fmt_conv(after.get((cert, ref)))} |")
    w('')
    w("## Mòduls on la UC llegida té un altre número que el MF")
    w('')
    w("Vegeu també `plans/outputs/recompte_uc_annexos.md`: HOTU0109 i ARTG0512 s'imprimeixen `UC142_2` i "
      "`UC217_3` i el generador hi afegeix un zero.")
    w('')
    w('| Certificat | MF | UC llegida |')
    w('|---|---|---|')
    for c, mf, uc in disc:
        w(f'| {c} | {mf} | {uc} |')
    w('')
    w('## Per certificat')
    w('')
    w('| Certificat | Mòdul → UC llegida | Sense UC llegida (motiu) |')
    w('|---|---|---|')
    lines.extend(rows)
    w('')

    with open(OUT_PATH, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))
    print(f'Escrit {OUT_PATH}: {len(before)} arestes ara, {len(after)} amb UC llegides, {len(changed)} canvien')


if __name__ == '__main__':
    main()
