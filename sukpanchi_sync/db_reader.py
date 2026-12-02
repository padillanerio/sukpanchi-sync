"""Lectura de una copia SQLite en modo solo lectura."""
from __future__ import annotations

import sqlite3
import tempfile
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

MAX_CELL_CHARS = 45_000  # Google Sheets admite 50.000 por celda


@dataclass(frozen=True)
class TableInfo:
    name: str
    columns: list[str]
    row_count: int


class NotSqliteError(RuntimeError):
    pass


def _quote(identifier: str) -> str:
    return '"' + identifier.replace('"', '""') + '"'


def _open_ro(path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)
    try:
        conn.execute("SELECT name FROM sqlite_master LIMIT 1").fetchall()
    except sqlite3.DatabaseError as exc:
        conn.close()
        raise NotSqliteError(f"El archivo no es una base SQLite válida: {exc}") from exc
    return conn


@contextmanager
def open_file(path: str | Path) -> Iterator[sqlite3.Connection]:
    conn = _open_ro(Path(path))
    try:
        yield conn
    finally:
        conn.close()


@contextmanager
def open_snapshot(data: bytes) -> Iterator[sqlite3.Connection]:
    """Escribe los bytes descargados en un temporal y los abre en solo lectura."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        db_file = Path(tmp) / "snapshot.sqlite"
        db_file.write_bytes(data)
        with open_file(db_file) as conn:
            yield conn


def list_tables(conn: sqlite3.Connection) -> list[TableInfo]:
    names = [
        r[0]
        for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' "
            "AND name NOT LIKE 'sqlite_%' ORDER BY name"
        )
    ]
    tables = []
    for name in names:
        cols = [r[1] for r in conn.execute(f"PRAGMA table_info({_quote(name)})")]
        count = conn.execute(f"SELECT COUNT(*) FROM {_quote(name)}").fetchone()[0]
        tables.append(TableInfo(name=name, columns=cols, row_count=count))
    return tables


def _clean(value):
    if value is None:
        return ""
    if isinstance(value, bytes):
        return f"<binario {len(value)} bytes>"
    if isinstance(value, str) and len(value) > MAX_CELL_CHARS:
        return value[:MAX_CELL_CHARS]
    return value


def read_table(conn: sqlite3.Connection, name: str) -> tuple[list[str], list[list]]:
    cur = conn.execute(f"SELECT * FROM {_quote(name)}")
    header = [d[0] for d in cur.description]
    rows = [[_clean(v) for v in row] for row in cur]
    return header, rows
