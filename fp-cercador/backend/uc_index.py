"""
uc_index.py — Índex codi d'unitat/estàndard de competència → graus (Pla 106).

Cada codi es desa tal com l'escriu la seva font, amb el seu prefix: `UC…` dels annexos dels
certificats del pla antic i dels decrets dels cicles, `ECP…` de les fitxes de todofp (B i C del pla
nou). No es reescriu ni es normalitza cap codi: `UC0493_3` i `ECP0493_3` són dues claus diferents.
L'única excepció són les errades d'impremta evidents que ja corregeixen els lectors (pla 107): la
clau és el codi corregit i `font` en guarda la forma impresa, per poder-ho anotar.

Sortida: {codi: {"refs": [ref], "derogats": [ref], "font": {ref: forma impresa}}}; `derogats` són els
`ref` que porten el codi només per una taula de convalidació derogada, i `font` només hi és si cal.
"""

_GRADOS = ('B', 'C', 'D')  # decisió del propietari: els Graus A no surten


def build(records: list, c_loe_ucs: dict, b_contingut: dict, c_ecp: dict,
          d_uc_corr: dict, errades: list) -> dict:
    refs_by_codigo: dict = {}
    grado_by_ref: dict = {}
    for r in records:
        if isinstance(r, dict) and r.get('ref') and r.get('grado') in _GRADOS:
            grado_by_ref[r['ref']] = r['grado']
            if r.get('codigo'):
                refs_by_codigo.setdefault((r['grado'], r['codigo']), []).append(r['ref'])

    index: dict = {}
    vigent: set = set()  # (codi, ref) vistos en una font que no és una taula derogada

    def add(code, ref, printed=None, derogat=False):
        if not isinstance(code, str) or not code or grado_by_ref.get(ref) is None:
            return
        entry = index.setdefault(code, {'refs': set(), 'font': {}})
        entry['refs'].add(ref)
        if printed and printed != code:
            entry['font'][ref] = printed
        if not derogat:
            vigent.add((code, ref))

    # C del pla antic: relació d'UC de l'annex (c_loe_ucs.json, pla 107), mai bc_loe.json
    for cp, value in (c_loe_ucs or {}).items():
        if not isinstance(value, dict) or not isinstance(value.get('ucs'), list):
            continue
        printed = value.get('font') if isinstance(value.get('font'), dict) else {}
        for ref in refs_by_codigo.get(('C', cp), []):
            for uc in value['ucs']:
                add(uc, ref, printed.get(uc))

    # B (pla nou i antic): estàndards de la fitxa de todofp
    for codigo, value in (b_contingut or {}).items():
        items = value.get('ecp') if isinstance(value, dict) else None
        for ref in refs_by_codigo.get(('B', codigo), []):
            for item in items if isinstance(items, list) else []:
                add(item.get('codigo') if isinstance(item, dict) else None, ref)

    # C del pla nou: estàndards de la fitxa de todofp (c_ecp.json)
    for codigo, items in (c_ecp or {}).items():
        for ref in refs_by_codigo.get(('C', codigo), []):
            for item in items if isinstance(items, list) else []:
                add(item.get('codigo') if isinstance(item, dict) else None, ref)

    # Cicles D: taules de convalidació i acreditació del decret; la taula anterior és derogada
    boe_errades = {}
    for e in errades or []:
        if isinstance(e, dict) and e.get('document') and not e.get('certificat'):
            boe_errades[(e['document'], e.get('mostrat'))] = e.get('font')
    for ref, entry in (d_uc_corr or {}).items():
        if not isinstance(entry, dict):
            continue
        docs = {v for v in entry.values() if isinstance(v, str)}
        for key, derogat in (('convalida', False), ('acredita', False), ('convalida_anterior', True)):
            for row in entry.get(key) or []:
                for uc in (row.get('uc') or []) if isinstance(row, dict) else []:
                    printed = next((boe_errades[(d, uc)] for d in docs if (d, uc) in boe_errades), None)
                    add(uc, ref, printed, derogat=derogat)

    out = {}
    for code in sorted(index):
        entry = index[code]
        refs = sorted(entry['refs'])
        item = {'refs': refs, 'derogats': [r for r in refs if (code, r) not in vigent]}
        if entry['font']:
            item['font'] = dict(sorted(entry['font'].items()))
        out[code] = item
    return out
