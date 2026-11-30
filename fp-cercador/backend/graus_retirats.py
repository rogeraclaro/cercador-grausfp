"""
graus_retirats.py — Graus que el ministeri ha tret del catàleg i el seu substitut (Pla 108).

Dos fitxers:
- data/graus_retirats.json (el pipeline l'actualitza a cada refresc):
  {ref: {registre: <l'últim registre tal com era>, vist_per_ultim_cop: 'AAAA-MM-DD',
         absent_des_de: 'AAAA-MM-DD'}}
- graus_substituts.json (versionat, revisat a mà; mai generat pel pipeline):
  {certificats: {codi del certificat derogat: {denominacion, equivalent, norma, font, on, cita}},
   graus: [{retirat, tipus: oficial|deduit|cap, ...}]}
  Un substitut 'oficial' el diu una norma (es cita literalment); un 'deduit' és una deducció
  nostra a partir de dades oficials i porta els motius; 'cap' no en té cap de propi.
  Els B porten `certificat` (el certificat derogat on eren, amb l'equivalència oficial) i
  els A, `moduls` (els B dels quals formaven part).
"""
import json
import logging
import os
import tempfile

logger = logging.getLogger(__name__)

REGISTRY_PATH = os.path.join(os.path.dirname(__file__), 'data', 'graus_retirats.json')
SUBSTITUTS_PATH = os.path.join(os.path.dirname(__file__), 'graus_substituts.json')

TIPUS = ('oficial', 'deduit', 'cap')
_CERT_FIELDS = ('denominacion', 'equivalent', 'norma', 'font', 'on', 'cita')
_OFICIAL_FIELDS = ('norma', 'font', 'on', 'cita')


# ---------------------------------------------------------------------------
# Registre (pas 1): què ha desaparegut i quan
# ---------------------------------------------------------------------------

def update_registry(registry: dict, previous_records: list, new_records: list,
                    vist: str, absent: str) -> dict:
    """
    Registre nou: hi entra cada ref que era a `previous_records` i no és a `new_records`
    (amb el registre tal com era, sense l'id, que es reassigna a cada refresc); en surt
    cada ref que torna a ser al catàleg. Un ref que ja hi era conserva les seves dates.
    """
    current = {r.get('ref') for r in new_records}
    result = {ref: entry for ref, entry in registry.items() if ref not in current}
    for rec in previous_records:
        ref = rec.get('ref')
        if ref and ref not in current and ref not in result:
            result[ref] = {'registre': {k: v for k, v in rec.items() if k != 'id'},
                           'vist_per_ultim_cop': vist, 'absent_des_de': absent}
    return result


def load_registry(path: str = REGISTRY_PATH) -> dict:
    try:
        with open(path, encoding='utf-8') as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def write_registry(registry: dict, path: str = REGISTRY_PATH) -> None:
    with tempfile.NamedTemporaryFile('w', encoding='utf-8', suffix='.json',
                                     dir=os.path.dirname(path), delete=False) as tmp:
        json.dump(registry, tmp, ensure_ascii=False, indent=2, sort_keys=True)
        tmp_path = tmp.name
    os.replace(tmp_path, path)


def record_refresh(previous_records: list, new_records: list, vist: str, absent: str,
                   path: str = REGISTRY_PATH) -> tuple[int, int]:
    """Actualitza el fitxer del registre. Torna (n_nous, n_tornats)."""
    before = load_registry(path)
    after = update_registry(before, previous_records, new_records, vist, absent)
    if after != before:
        write_registry(after, path)
    return len(set(after) - set(before)), len(set(before) - set(after))


# ---------------------------------------------------------------------------
# Substituts (pas 2): fitxer revisat a mà
# ---------------------------------------------------------------------------

def validate_substituts(data, catalog_refs=None) -> tuple[list, list]:
    """
    (errors, avisos). Errors: estructura o camps obligatoris segons `tipus`. Avisos: un
    substitut o un equivalent que ja no és al catàleg (`catalog_refs`, si es passa).
    """
    errors: list = []
    warnings: list = []
    if not isinstance(data, dict):
        return ['el fitxer ha de ser un objecte {certificats, graus}'], []
    certs = data.get('certificats') or {}
    graus = data.get('graus') or []
    if not isinstance(certs, dict) or not isinstance(graus, list):
        return ['certificats ha de ser un objecte i graus una llista'], []

    def _missing(entry, fields):
        return [f for f in fields if not (isinstance(entry.get(f), str) and entry[f].strip())]

    for codi, cert in certs.items():
        if not isinstance(cert, dict):
            errors.append(f'certificat {codi}: ha de ser un objecte')
            continue
        for f in _missing(cert, _CERT_FIELDS):
            errors.append(f'certificat {codi}: falta {f}')
        if catalog_refs is not None and cert.get('equivalent') not in catalog_refs:
            warnings.append(f'certificat {codi}: l\'equivalent {cert.get("equivalent")} ja no és al catàleg')

    vistos = set()
    for entry in graus:
        if not isinstance(entry, dict) or not entry.get('retirat'):
            errors.append(f'entrada sense retirat: {entry!r}')
            continue
        ref, tipus = entry['retirat'], entry.get('tipus')
        if ref in vistos:
            errors.append(f'{ref}: repetit')
        vistos.add(ref)
        if tipus not in TIPUS:
            errors.append(f'{ref}: tipus ha de ser un de {TIPUS}')
            continue
        substituts = entry.get('substituts') or []
        if tipus in ('oficial', 'deduit') and not substituts:
            errors.append(f'{ref}: {tipus} sense substituts')
        if tipus == 'cap' and substituts:
            errors.append(f'{ref}: cap no pot portar substituts')
        if tipus == 'oficial':
            for f in _missing(entry, _OFICIAL_FIELDS):
                errors.append(f'{ref}: oficial sense {f}')
        if tipus == 'deduit':
            if entry.get('font') or entry.get('cita'):
                errors.append(f'{ref}: un deduït no pot portar font ni cita')
            motius = entry.get('motius') or []
            if not any(isinstance(m, dict) and m.get('motiu') and m.get('detall') for m in motius):
                errors.append(f'{ref}: deduït sense cap motiu amb detall')
        if entry.get('certificat') and entry['certificat'] not in certs:
            errors.append(f'{ref}: certificat {entry["certificat"]} no és a certificats')
        if catalog_refs is not None:
            for s in substituts:
                if s not in catalog_refs:
                    warnings.append(f'{ref}: el substitut {s} ja no és al catàleg')
    return errors, warnings


def load_substituts(path: str = SUBSTITUTS_PATH) -> dict:
    """Fitxer de substituts validat; {} (amb un avís al log) si no hi és o té errors."""
    try:
        with open(path, encoding='utf-8') as fh:
            data = json.load(fh)
    except (OSError, ValueError) as exc:
        logger.warning('graus_substituts: no es pot llegir %s: %s', path, exc)
        return {}
    errors, _ = validate_substituts(data)
    if errors:
        logger.warning('graus_substituts: %d errors, s\'ignora el fitxer: %s', len(errors), errors[:5])
        return {}
    return data


# ---------------------------------------------------------------------------
# Vista d'un grau retirat (pàgina /grau/<ref> i /api/graus-retirats)
# ---------------------------------------------------------------------------

def _node(ref: str, by_ref: dict, registry: dict) -> dict | None:
    """{ref, denominacion, grado, retirat} d'un grau vigent o retirat; None si no se'n sap res."""
    rec = by_ref.get(ref)
    if rec:
        return {'ref': ref, 'denominacion': rec.get('denominacion'), 'grado': rec.get('grado'),
                'retirat': False}
    old = (registry.get(ref) or {}).get('registre')
    if old:
        return {'ref': ref, 'denominacion': old.get('denominacion'), 'grado': old.get('grado'),
                'retirat': True}
    return None


def info(ref: str, registry: dict, substituts: dict, by_ref: dict) -> dict | None:
    """
    Tot el que se sap d'un grau retirat, o None si no és al registre:
    {ref, denominacion, grado, nivel, familia, codigo, vist_per_ultim_cop, absent_des_de,
     tipus, substituts: [node], norma, font, on, cita, motius,
     certificat: {codigo, denominacion, equivalent: node, norma, font, on, cita} | None,
     moduls: [node]}
    Els substituts que ja no són al catàleg no hi surten (el validador ja n'avisa).
    """
    entry = registry.get(ref)
    if not entry:
        return None
    rec = entry.get('registre') or {}
    sub = next((g for g in substituts.get('graus') or [] if g.get('retirat') == ref), None) or {}
    tipus = sub.get('tipus') or 'cap'
    nodes = [n for n in (_node(s, by_ref, {}) for s in sub.get('substituts') or []) if n]
    if tipus != 'cap' and not nodes:
        tipus = 'cap'
    result = {
        'ref': ref,
        **{k: rec.get(k) for k in ('denominacion', 'grado', 'nivel', 'familia', 'codigo', 'plan_antiguo')},
        'vist_per_ultim_cop': entry.get('vist_per_ultim_cop'),
        'absent_des_de': entry.get('absent_des_de'),
        'tipus': tipus,
        'substituts': nodes if tipus != 'cap' else [],
        'certificat': None,
        'moduls': [n for n in (_node(m, by_ref, registry) for m in sub.get('moduls') or []) if n],
    }
    if tipus == 'oficial':
        result.update({k: sub.get(k) for k in _OFICIAL_FIELDS})
    elif tipus == 'deduit':
        result['motius'] = [{'motiu': m['motiu'], 'detall': m['detall']} for m in sub.get('motius') or []]
    cert = (substituts.get('certificats') or {}).get(sub.get('certificat') or '')
    if cert:
        result['certificat'] = {'codigo': sub['certificat'], 'denominacion': cert['denominacion'],
                                'equivalent': _node(cert['equivalent'], by_ref, {}),
                                **{k: cert[k] for k in _OFICIAL_FIELDS}}
    return result
