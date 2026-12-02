import sqlite3

import pytest

from sukpanchi_sync import db_reader


@pytest.fixture
def db_bytes(tmp_path):
    path = tmp_path / "app.sqlite"
    conn = sqlite3.connect(path)
    conn.executescript(
        """
        CREATE TABLE clientes (id INTEGER PRIMARY KEY, nombre TEXT, telefono TEXT);
        CREATE TABLE "perros raros" (id INTEGER, cliente_id INTEGER, nombre TEXT, foto BLOB, peso REAL);
        INSERT INTO clientes VALUES (1, 'Ana', NULL), (2, 'Luis', '300');
        INSERT INTO "perros raros" VALUES (1, 1, 'Rocky', x'0102', 12.5);
        """
    )
    conn.commit()
    conn.close()
    return path.read_bytes()


def test_list_tables(db_bytes):
    with db_reader.open_snapshot(db_bytes) as conn:
        tables = {t.name: t for t in db_reader.list_tables(conn)}
    assert set(tables) == {"clientes", "perros raros"}
    assert tables["clientes"].row_count == 2
    assert tables["clientes"].columns == ["id", "nombre", "telefono"]


def test_read_table_cleans_values(db_bytes):
    with db_reader.open_snapshot(db_bytes) as conn:
        header, rows = db_reader.read_table(conn, "clientes")
        _, perros = db_reader.read_table(conn, "perros raros")
    assert header == ["id", "nombre", "telefono"]
    assert rows[0] == [1, "Ana", ""]
    assert perros[0][3] == "<binario 2 bytes>"


def test_read_only(db_bytes):
    with db_reader.open_snapshot(db_bytes) as conn:
        with pytest.raises(sqlite3.OperationalError):
            conn.execute("DELETE FROM clientes")


def test_not_sqlite():
    with pytest.raises(db_reader.NotSqliteError):
        with db_reader.open_snapshot(b"esto no es una base de datos" * 50):
            pass
