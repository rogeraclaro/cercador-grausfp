"""
uc_corr.py — Pla 091: què convalida un conjunt d'unitats de competència (UC) en un cicle,
segons les taules oficials del BOE (d_uc_corr.json). Funcions pures, sense Flask.

Regla: una fila de la taula A només convalida els seus mòduls quan totes les UC de la fila
estan acreditades.

Pla 107: les UC d'un certificat o d'un mòdul del pla antic són només les que s'han llegit als annexos
(c_loe_ucs.json i el camp `uc` de c_loe_estructura.json). Mai no es construeix un codi a partir d'un
altre (UC… a partir de MF…).
"""
from cd_lomloe import normalize_module_name
from gap import _NOTE_PREFIX


def convalidated(rows: list[dict], ucs) -> tuple[list[dict], list[dict]]:
    """
    (files complertes, files a mitges) d'una taula A per a les UC acreditades.

    Complerta: {'moduls', 'uc'}. A mitges (hi ha alguna UC de la fila però no totes):
    {'moduls', 'uc', 'falten'}; no convalida res.
    """
    held = set(ucs)
    full, partial = [], []
    for row in rows:
        missing = [u for u in row['uc'] if u not in held]
        if not missing:
            full.append({'moduls': row['moduls'], 'uc': row['uc']})
        elif len(missing) < len(row['uc']):
            partial.append({'moduls': row['moduls'], 'uc': row['uc'], 'falten': missing})
    return full, partial


def loe_modules(estructura: dict | None, relacio: list[str], fallback_mfs: list[str]) -> list[dict]:
    """
    Mòduls formatius d'un certificat LOE amb la seva UC: [{mf, uc, uc_font}]. La UC del mòdul només
    hi és si la frase del mòdul la dona i la relació d'UC del mateix annex (relacio) la porta; si es
    contradiuen, el mòdul va sense UC (decisió 2 del pla 107). uc_font: forma impresa d'una errada
    corregida. Sense estructura de l'annex, fallback_mfs (codis MF que són al catàleg) i cap UC.
    """
    if not estructura:
        return [{'mf': mf, 'uc': None, 'uc_font': None} for mf in fallback_mfs]
    rel = set(relacio)
    return [{'mf': m['codigo'], 'uc': m.get('uc') if m.get('uc') in rel else None,
             'uc_font': m.get('uc_font') if m.get('uc') in rel else None} for m in estructura['mf']]


def module_ucs(estructura: dict, relacions: dict) -> dict:
    """
    {MF: UC} dels mòduls B del pla antic: la UC que les frases dels annexos donen al mòdul i que la
    relació d'UC del mateix annex confirma. Si un annex en dona una altra, o cap no la confirma, el
    mòdul no hi és. estructura: c_loe_estructura.json; relacions: {certificat: [UC]}.
    """
    readings: dict[str, set] = {}
    confirmed: dict[str, set] = {}
    for cert, info in estructura.items():
        rel = set(relacions.get(cert) or [])
        for m in info.get('mf') or []:
            if m.get('uc'):
                readings.setdefault(m['codigo'], set()).add(m['uc'])
                if m['uc'] in rel:
                    confirmed.setdefault(m['codigo'], set()).add(m['uc'])
    return {mf: next(iter(ucs)) for mf, ucs in confirmed.items() if len(ucs) == 1 and readings[mf] == ucs}


def held_ucs(held: list[dict], loe_ucs: dict, mf_ucs: dict) -> list[str]:
    """
    UC que aporten els graus que algú ja té: les del certificat LOE (loe_ucs: {codi: [UC]}) i la
    del mòdul B del pla antic llegida als annexos (mf_ucs: {MF: UC}, de module_ucs). Els graus del
    pla nou no van per UC.
    """
    ucs: list[str] = []
    for rec in held:
        code = rec.get('codigo') or ''
        if not rec.get('plan_antiguo'):
            continue
        if rec.get('grado') == 'C':
            ucs += loe_ucs.get(code) or []
        elif rec.get('grado') == 'B' and code in mf_ucs:
            ucs.append(mf_ucs[code])
    return list(dict.fromkeys(ucs))


def cycles_for_ucs(entry: dict, ucs) -> list[dict]:
    """
    Correspondència d'un cicle per a unes UC: cap resultat, un o dos.

    Mana la taula vigent. La taula que un decret posterior va substituir ('convalida_anterior')
    s'hi afegeix, amb 'derogada': True, quan convalida algun mòdul que la vigent no dona: els
    certificats d'abans del canvi porten els codis d'UC antics i l'equivalència no és a la taula.
    """
    held = set(ucs)
    out: list[dict] = []
    for key, derogada in (('convalida', False), ('convalida_anterior', True)):
        rows = entry.get(key) or []
        used = [u for u in dict.fromkeys(u for r in rows for u in r['uc']) if u in held]
        if not used:
            continue
        full, partial = convalidated(rows, held)
        nums = list(dict.fromkeys(m['num'] for r in full for m in r['moduls']))
        if derogada and out and not set(nums) - set(out[0]['moduls_convalidats']):
            continue
        out.append({'decret': entry['decret'], 'vigent': entry['decret'] if derogada else entry['vigent'],
                    'derogada': derogada, 'substituida_per': entry['vigent'] if derogada else None,
                    'uc': used, 'convalida': full, 'a_mitges': partial, 'moduls_convalidats': nums})
    return out


def certs_with_all(ucs: list[str], by_uc: dict) -> list[dict]:
    """Certificats ({codigo, …}) que porten totes les UC d'una fila; by_uc: {UC: [certificat]}."""
    lists = [by_uc.get(u) or [] for u in ucs]
    return [c for c in (lists[0] if lists else [])
            if all(any(x['codigo'] == c['codigo'] for x in other) for other in lists[1:])]


def cycle_modules(modulos: list[dict], entry: dict) -> list[dict]:
    """
    Mòduls d'un cicle ({num, name}) amb el número que falta omplert des de les taules del
    BOE, casant pel nom normalitzat. No toca els que ja en porten i salta la nota sobre la
    formació en empresa que les fitxes llisten com a mòdul.
    """
    by_name: dict[str, str] = {}
    for key in ('convalida', 'acredita', 'convalida_anterior'):
        for row in entry.get(key) or []:
            for m in row['moduls']:
                by_name.setdefault(normalize_module_name(m['name']), m['num'])
    out = []
    for m in modulos:
        name = normalize_module_name(m.get('name') or '')
        if not name.startswith(_NOTE_PREFIX):
            out.append({'num': m.get('num') or by_name.get(name), 'name': m.get('name')})
    return out
