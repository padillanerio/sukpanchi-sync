"""Escritura en Google Sheets con una cuenta de servicio."""
from __future__ import annotations

from datetime import datetime, timezone

import gspread
from gspread.utils import rowcol_to_a1

from .config import SheetsConfig

META_SHEET = "_sync_meta"
CHUNK_ROWS = 5_000


def _sheet_title(name: str) -> str:
    # Sheets no admite estos caracteres y limita el título a 100.
    bad = set("[]*?:/\\")
    return "".join("_" if c in bad else c for c in name)[:100]


class SheetsTarget:
    def __init__(self, cfg: SheetsConfig):
        # BackOffHTTPClient reintenta con espera cuando Google responde 429 (límite por minuto).
        client = gspread.service_account_from_dict(
            cfg.service_account_info, http_client=gspread.BackOffHTTPClient
        )
        self._sh = client.open_by_key(cfg.sheet_id)

    def _worksheet(self, title: str, rows: int, cols: int) -> gspread.Worksheet:
        try:
            return self._sh.worksheet(title)
        except gspread.WorksheetNotFound:
            return self._sh.add_worksheet(title=title, rows=rows, cols=cols)

    def write_table(
        self,
        name: str,
        header: list[str],
        rows: list[list],
        date_cols: dict[int, str] | None = None,
    ) -> None:
        values = [header] + rows
        n_rows, n_cols = max(len(values), 2), max(len(header), 1)
        ws = self._worksheet(_sheet_title(name), n_rows, n_cols)
        ws.clear()
        ws.resize(rows=n_rows, cols=n_cols)
        for start in range(0, len(values), CHUNK_ROWS):
            chunk = values[start : start + CHUNK_ROWS]
            ws.update(
                values=chunk,
                range_name=rowcol_to_a1(start + 1, 1),
                value_input_option="RAW",
            )
        if date_cols and rows:
            # Un solo request para dar formato de fecha a todas las columnas de fecha.
            ws.batch_format(
                [
                    {
                        "range": f"{rowcol_to_a1(2, c + 1)}:{rowcol_to_a1(len(values), c + 1)}",
                        "format": {"numberFormat": {"type": "DATE_TIME", "pattern": pattern}},
                    }
                    for c, pattern in date_cols.items()
                ]
            )

    def last_hash(self) -> str:
        try:
            return self._sh.worksheet(META_SHEET).acell("B1").value or ""
        except gspread.WorksheetNotFound:
            return ""

    def save_meta(self, content_hash: str, tables: list[str]) -> None:
        ws = self._worksheet(META_SHEET, 4, 2)
        ws.update(
            values=[
                ["content_hash", content_hash],
                ["last_sync_utc", datetime.now(timezone.utc).isoformat(timespec="seconds")],
                ["tables", ", ".join(tables)],
            ],
            range_name="A1",
            value_input_option="RAW",
        )
