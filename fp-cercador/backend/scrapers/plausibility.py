"""
plausibility.py — Shared guard for the secondary data files (plan 111).

A new snapshot only replaces the previous one if it is not empty and has at least half of the
previous entries. Same rule as the main catalogue (pipeline.check_catalog_plausible) and the
external FPO sources (ext_cursos.is_plausible). Without a previous file any non-empty result passes.
"""
import json


class ImplausibleDataError(ValueError):
    """The new snapshot is empty or has lost more than half of the previous entries."""


def is_plausible(prev_count: int, new_count: int) -> bool:
    return new_count > 0 and new_count >= prev_count / 2


def count_entries(path: str) -> int:
    """Entries of the JSON list/dict at `path`; 0 if missing, unreadable or another type."""
    try:
        with open(path, encoding='utf-8') as f:
            data = json.load(f)
    except (OSError, ValueError):
        return 0
    return len(data) if isinstance(data, (list, dict)) else 0


def require_plausible(path: str, new_count: int, name: str) -> None:
    """Raise ImplausibleDataError if `new_count` would not be a plausible replacement for `path`."""
    prev = count_entries(path)
    if not is_plausible(prev, new_count):
        raise ImplausibleDataError(f"{name}: {new_count} entrades (abans {prev}); es conserva l'anterior")
