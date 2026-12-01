"""
sepe_retirades.py — Plan 101: SEPE specialties that leave the catalogue keep their public page for
a while (with a "no longer in the current catalogue" notice) instead of a sudden 404.

backend/data/sepe_retirades.json: {codi: {fila, vist_per_ultim_cop, absent_des_de}}, written by the
SEPE catalogue refresh (pipeline.refresh_sepe_especs). An entry is dropped after KEEP_DAYS, or as
soon as the specialty is back in the catalogue.
"""
import json
import os
import tempfile
from datetime import date, timedelta

REGISTRY_FILE = 'sepe_retirades.json'
KEEP_DAYS = 365


def load(path: str) -> dict:
    try:
        with open(path, encoding='utf-8') as f:
            data = json.load(f)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def update(registry: dict, old_rows: list, new_rows: list, vist: str, today: date) -> dict:
    """New registry: the codes of old_rows missing from new_rows are added (vist = day the old
    catalogue was written, absent_des_de = today); codes back in the catalogue and entries older
    than KEEP_DAYS are dropped."""
    new_codes = {r.get('codi') for r in new_rows if isinstance(r, dict)}
    out = {c: v for c, v in registry.items()
           if c not in new_codes and v.get('absent_des_de', '') >= (today - timedelta(days=KEEP_DAYS)).isoformat()}
    for r in old_rows:
        codi = r.get('codi') if isinstance(r, dict) else None
        if codi and codi not in new_codes and codi not in out:
            out[codi] = {'fila': r, 'vist_per_ultim_cop': vist, 'absent_des_de': today.isoformat()}
    return out


def find(registry: dict, codi: str) -> dict | None:
    """Entry by clean code or by old code (codiAntic)."""
    if codi in registry:
        return registry[codi]
    return next((v for v in registry.values() if (v.get('fila') or {}).get('codiAntic') == codi), None)


def write(path: str, registry: dict) -> None:
    d = os.path.dirname(path)
    with tempfile.NamedTemporaryFile('w', encoding='utf-8', dir=d, suffix='.tmp', delete=False) as tmp:
        json.dump(registry, tmp, ensure_ascii=False, indent=1)
    os.replace(tmp.name, path)
