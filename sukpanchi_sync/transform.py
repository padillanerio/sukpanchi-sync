"""Convierte fechas de texto de la app ("2025-11-05 21:18") en fechas reales de Google Sheets.

Sheets guarda las fechas como número de días desde 1899-12-30 (con decimales para la hora).
Una columna se trata como fecha solo si TODOS sus valores no vacíos tienen forma de fecha,
para no tocar columnas de texto libre que por casualidad contengan una.
"""
from __future__ import annotations

import re
from datetime import datetime

_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}( \d{2}:\d{2}(:\d{2})?)?$")
_FORMATS = ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d")
_EPOCH = datetime(1899, 12, 30)

DATE_PATTERN = "dd/mm/yyyy"
DATETIME_PATTERN = "dd/mm/yyyy hh:mm"


def _parse(value: str) -> datetime | None:
    for fmt in _FORMATS:
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            pass
    return None


def to_serial(dt: datetime) -> float:
    delta = dt - _EPOCH
    return delta.days + delta.seconds / 86400


def convert_dates(header: list[str], rows: list[list]) -> tuple[list[list], dict[int, str]]:
    """Devuelve (filas con fechas convertidas, {índice de columna: patrón de formato})."""
    date_cols: dict[int, str] = {}
    for c in range(len(header)):
        values = [r[c] for r in rows if r[c] not in ("", None)]
        if not values or not all(isinstance(v, str) and _DATE_RE.match(v) for v in values):
            continue
        parsed = [_parse(v) for v in values]
        if any(p is None for p in parsed):  # p. ej. 2025-13-45
            continue
        has_time = any(" " in v for v in values)
        date_cols[c] = DATETIME_PATTERN if has_time else DATE_PATTERN

    if not date_cols:
        return rows, date_cols
    out = []
    for r in rows:
        r = list(r)
        for c in date_cols:
            if r[c] not in ("", None):
                r[c] = to_serial(_parse(r[c]))
        out.append(r)
    return out, date_cols
