"""Orquesta: Dropbox -> SQLite (copia) -> Google Sheets."""
from __future__ import annotations

import logging

from . import config, db_reader
from .dropbox_source import DropboxSource
from .sheets_target import SheetsTarget
from .transform import convert_dates

log = logging.getLogger("sukpanchi_sync")


def run_sync(force: bool = False) -> bool:
    """Devuelve True si escribió datos, False si no había cambios."""
    general = config.load_general()
    source = DropboxSource(config.load_dropbox())
    target = SheetsTarget(config.load_sheets())

    remote = source.stat()
    if not force and remote.content_hash == target.last_hash():
        log.debug("Sin cambios en %s (modificado %s).", remote.path, remote.modified)
        log.info("Sin cambios. Nada que hacer.")
        return False

    log.debug("Descargando %s (%d bytes)...", remote.path, remote.size)
    with db_reader.open_snapshot(source.download()) as conn:
        available = {t.name for t in db_reader.list_tables(conn)}
        wanted = general.tables or sorted(available)
        missing = [t for t in wanted if t not in available]
        if missing:
            raise RuntimeError(f"Tablas no encontradas en la BD: {missing}. Disponibles: {sorted(available)}")

        for name in wanted:
            header, rows = db_reader.read_table(conn, name)
            rows, date_cols = convert_dates(header, rows)
            target.write_table(general.sheet_prefix + name, header, rows, date_cols)
            log.debug("Tabla %s: %d filas escritas", name, len(rows))

    target.save_meta(remote.content_hash, wanted)
    log.info("Sincronizado OK (%d hojas).", len(wanted))
    return True
