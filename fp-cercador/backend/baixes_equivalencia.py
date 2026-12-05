"""
baixes_equivalencia.py — Grau C retirats del catàleg sense equivalència oficial (Pla 115).

Després de cada refresc setmanal, cada C del registre de baixes (graus_retirats.json, Pla 108) que no
surt a c_equivalencies.json (ni pel codi ni pel ref) es busca als sumaris del BOE: 24 mesos abans de
la baixa fins avui (scripts/boe_equivalencies.find_decrees_for). Els decrets trobats s'afegeixen a
decrets_equivalencies.json i c_equivalencies.json es torna a generar. El lector del Pla 113 no canvia:
una equivalència només existeix si una norma la diu.

Si una baixa continua sense equivalència, s'avisa l'admin (correu, com a molt un per setmana, i panell
d'admin). Pot ser legítim: un certificat derogat sense substitut. L'admin la pot marcar com a revisada
(baixes_revisades.json) perquè deixi d'avisar.

Tots els fitxers són a `data_dir` (backend/data/ en producció; tmp_path als tests).
"""
import json
import logging
import os
import sys
from datetime import date, timedelta

logger = logging.getLogger(__name__)

WINDOW_DAYS = 730  # 24 mesos abans de la baixa (decisió del propietari, 2026-12-05)
# Un correu per setmana com a molt: el refresc és setmanal, i 6 dies deixen marge si un refresc
# comença abans que el de la setmana anterior.
ALERT_INTERVAL = 6 * 24 * 3600
ALERT_STAMP = 'last_equiv_alert.json'
REVISADES = 'baixes_revisades.json'


def _load(path: str, default):
    try:
        with open(path, encoding='utf-8') as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return default
    return data if isinstance(data, type(default)) else default


def pending(registry: dict, equivalences: list, revisades: dict) -> list[dict]:
    """Baixes de C sense cap equivalència ni marca de revisada, les més antigues primer."""
    known = {e.get('old_code') for e in equivalences if isinstance(e, dict) and e.get('old_code')}
    out = []
    for ref, entry in registry.items():
        rec = entry.get('registre') or {}
        if rec.get('grado') != 'C':
            continue
        codi = rec.get('codigo') or ref
        if {ref, codi} & known or codi in revisades:
            continue
        absent = entry.get('absent_des_de')
        out.append({'codi': codi, 'ref': ref, 'denominacion': rec.get('denominacion'),
                    'absent_des_de': absent, 'cercat_des_de': search_since(absent).isoformat()})
    return sorted(out, key=lambda p: (p['absent_des_de'] or '', p['codi']))


def search_since(absent_des_de: str | None) -> date:
    """Primer dia de la finestra de cerca d'una baixa."""
    try:
        absent = date.fromisoformat(absent_des_de)
    except (TypeError, ValueError):
        absent = date.today()
    return absent - timedelta(days=WINDOW_DAYS)


def list_pending(data_dir: str) -> list[dict]:
    return pending(_load(os.path.join(data_dir, 'graus_retirats.json'), {}),
                   _load(os.path.join(data_dir, 'c_equivalencies.json'), []),
                   _load(os.path.join(data_dir, REVISADES), {}))


def mark_revisada(data_dir: str, codi: str, today: str) -> None:
    path = os.path.join(data_dir, REVISADES)
    revisades = _load(path, {})
    revisades[codi] = {'revisat': today}
    tmp_path = path + '.tmp'
    with open(tmp_path, 'w', encoding='utf-8') as fh:
        json.dump(revisades, fh, ensure_ascii=False, indent=1, sort_keys=True)
    os.replace(tmp_path, path)


def _scripts():
    scripts_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts')
    if scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)
    import boe_equivalencies
    return boe_equivalencies


def _find_decrees(codes: list[str], since: date, until: date, data_dir: str) -> dict[str, str]:
    return _scripts().find_decrees_for(codes, since, until, os.path.join(data_dir, 'boe_cerca'))


def _rebuild(records: list, found: dict[str, str], today: str, data_dir: str) -> None:
    be = _scripts()
    decrees_path = os.path.join(data_dir, 'decrets_equivalencies.json')
    be.add_decrees(found, today, decrees_path)
    be.build_and_write(records, cache_dir=os.path.join(data_dir, 'boe_xml'),
                       out_path=os.path.join(data_dir, 'c_equivalencies.json'), decrees_path=decrees_path)


def _notify(data_dir: str, items: list[dict], until: date) -> None:
    from scrapers.pipeline import notify_admin
    lines = [f"- {p['codi']} {p['denominacion'] or ''} — absent des del {p['absent_des_de']}; "
             f"cercat als sumaris del BOE del {p['cercat_des_de']} al {until.isoformat()}" for p in items]
    notify_admin(
        data_dir,
        f'{len(items)} baixa(es) de Grau C sense equivalència',
        "Aquests certificats han sortit del catàleg i no s'ha trobat cap norma que en digui "
        "l'equivalència:\n\n" + '\n'.join(lines) +
        "\n\nPot ser que no en tinguin (certificat derogat sense substitut). Es poden marcar com a "
        "revisats al panell d'admin, secció «Baixes sense equivalència».",
        stamp_name=ALERT_STAMP, interval=ALERT_INTERVAL)


def after_refresh(records: list, data_dir: str, today: date) -> str | None:
    """Pas no fatal del refresc setmanal. Torna el text de l'avís per a l'admin, o None."""
    todo = list_pending(data_dir)
    if not todo:
        return None
    since = min(search_since(p['absent_des_de']) for p in todo)
    try:
        found = _find_decrees([p['codi'] for p in todo], since, today, data_dir)
        if found:
            _rebuild(records, found, today.isoformat(), data_dir)
            logger.info("baixes: decrets d'equivalència trobats: %s", found)
    except Exception as exc:
        logger.warning("baixes: cerca d'equivalències fallida (no fatal): %s", exc)
        return f"Equivalències de les baixes: la cerca al BOE ha fallat, es torna a provar al proper refresc: {exc}"
    still = list_pending(data_dir)
    if not still:
        return None
    _notify(data_dir, still, today)
    return ("Baixes de C sense equivalència (cap norma trobada): "
            + ', '.join(p['codi'] for p in still))
