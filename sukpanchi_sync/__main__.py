"""CLI: python -m sukpanchi_sync <comando>"""
from __future__ import annotations

import argparse
import logging
import sys

from . import config, db_reader
from .dropbox_source import DropboxSource, authorize_interactively

DB_EXTENSIONS = (".sqlite", ".sqlite3", ".db", ".sql", ".sdb", ".realm")


def _print_tables(conn) -> None:
    tables = db_reader.list_tables(conn)
    if not tables:
        print("La base no tiene tablas.")
    for t in tables:
        print(f"\n{t.name}  ({t.row_count} filas)")
        print("  columnas: " + ", ".join(t.columns))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="sukpanchi_sync")
    parser.add_argument(
        "-v", "--verbose", action="store_true",
        help="Detalle por tabla y rutas (no usar en logs públicos)",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("auth-dropbox", help="Obtiene el refresh token de Dropbox (solo lectura)")
    ld = sub.add_parser("list-dropbox", help="Explora carpetas de Dropbox para encontrar la BD")
    ld.add_argument("path", nargs="?", default="", help="Carpeta (vacío = raíz)")
    ld.add_argument("-r", "--recursive", action="store_true", help="Incluir subcarpetas")
    lt = sub.add_parser("list-tables", help="Lista tablas y columnas de la BD")
    lt.add_argument("--file", help="Usar un archivo local en vez de Dropbox")
    sy = sub.add_parser("sync", help="Copia la BD de Dropbox a Google Sheets")
    sy.add_argument("--force", action="store_true", help="Sincronizar aunque no haya cambios")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.WARNING, format="%(asctime)s %(levelname)s %(message)s")
    # Solo los mensajes propios; las librerías (dropbox, http) quedan en WARNING.
    logging.getLogger("sukpanchi_sync").setLevel(logging.DEBUG if args.verbose else logging.INFO)
    config.load_env()

    try:
        if args.cmd == "auth-dropbox":
            cfg = config.load_dropbox(need_token=False)
            token = authorize_interactively(cfg.app_key, cfg.app_secret)
            print(f"\nDROPBOX_REFRESH_TOKEN={token}\n(guárdalo como secreto, no lo subas al repo)")
        elif args.cmd == "list-dropbox":
            source = DropboxSource(config.load_dropbox(need_path=False))
            for path, size in source.list_folder(args.path, args.recursive):
                hint = ""
                if size is not None and path.lower().endswith(DB_EXTENSIONS):
                    hint = "   <-- posible base de datos"
                print(f"{'[carpeta]' if size is None else f'{size:>12,} B'}  {path}{hint}")
        elif args.cmd == "list-tables":
            if args.file:
                with db_reader.open_file(args.file) as conn:
                    _print_tables(conn)
            else:
                data = DropboxSource(config.load_dropbox()).download()
                with db_reader.open_snapshot(data) as conn:
                    _print_tables(conn)
        elif args.cmd == "sync":
            from .sync import run_sync

            run_sync(force=args.force)
    except (config.ConfigError, db_reader.NotSqliteError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
