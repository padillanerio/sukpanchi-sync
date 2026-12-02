import io
import zipfile

import pytest

from sukpanchi_sync.dropbox_source import SQLITE_HEADER, extract_db

DB = SQLITE_HEADER + b"abc"


def _zip(files: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, data in files.items():
            z.writestr(name, data)
    return buf.getvalue()


def test_detects_sqlite_member_without_name():
    data = _zip({"preference.json": b"{}", "settings.plist": b"bplist00", "base.db": DB})
    assert extract_db(data) == DB


def test_extracts_named_member():
    data = _zip({"otra.db": SQLITE_HEADER + b"x", "base.db": DB})
    assert extract_db(data, "base.db") == DB


def test_non_zip_passes_through():
    assert extract_db(DB) == DB


def test_missing_named_member_raises():
    with pytest.raises(ValueError, match="base.db"):
        extract_db(_zip({"otra.db": DB}), "base.db")


def test_zip_without_sqlite_raises():
    with pytest.raises(ValueError, match="SQLite"):
        extract_db(_zip({"preference.json": b"{}"}))
