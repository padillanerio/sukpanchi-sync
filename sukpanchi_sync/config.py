"""Configuración leída desde variables de entorno (.env en local, secretos en CI)."""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field

from dotenv import load_dotenv


class ConfigError(RuntimeError):
    pass


def _get(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


def _require(name: str) -> str:
    value = _get(name)
    if not value:
        raise ConfigError(f"Falta la variable de entorno {name} (ver .env.example)")
    return value


@dataclass(frozen=True)
class DropboxConfig:
    app_key: str
    app_secret: str
    refresh_token: str
    db_path: str
    db_member: str = ""  # vacío = detectar la base SQLite dentro del zip


@dataclass(frozen=True)
class SheetsConfig:
    sheet_id: str
    service_account_info: dict


@dataclass(frozen=True)
class Config:
    tables: list[str] = field(default_factory=list)
    sheet_prefix: str = ""


def load_env() -> None:
    load_dotenv()


def load_general() -> Config:
    tables = [t.strip() for t in _get("SYNC_TABLES").split(",") if t.strip()]
    return Config(tables=tables, sheet_prefix=_get("SHEET_PREFIX"))


def load_dropbox(need_token: bool = True, need_path: bool = True) -> DropboxConfig:
    need_path = need_path and need_token
    return DropboxConfig(
        app_key=_require("DROPBOX_APP_KEY"),
        app_secret=_require("DROPBOX_APP_SECRET"),
        refresh_token=_require("DROPBOX_REFRESH_TOKEN") if need_token else _get("DROPBOX_REFRESH_TOKEN"),
        db_path=_require("DROPBOX_DB_PATH") if need_path else _get("DROPBOX_DB_PATH"),
        db_member=_get("DROPBOX_DB_MEMBER"),
    )


def load_sheets() -> SheetsConfig:
    raw = _get("GOOGLE_SERVICE_ACCOUNT_JSON")
    if raw:
        info = json.loads(raw)
    else:
        path = _require("GOOGLE_SERVICE_ACCOUNT_FILE")
        try:
            with open(path, encoding="utf-8") as fh:
                info = json.load(fh)
        except FileNotFoundError as exc:
            raise ConfigError(f"No existe el archivo de cuenta de servicio: {path}") from exc
    return SheetsConfig(sheet_id=_require("GOOGLE_SHEET_ID"), service_account_info=info)
