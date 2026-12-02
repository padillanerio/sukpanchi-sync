"""Acceso de solo lectura a Dropbox: metadatos y descarga del archivo de la BD.

DROPBOX_DB_PATH puede ser:
- un archivo (.sqlite/.db o .zip), o
- una carpeta: se usa el .zip más reciente que haya dentro (útil cuando la app
  guarda respaldos con nombre fechado).
Si el archivo es .zip, se extrae la base: la indicada en DROPBOX_DB_MEMBER o, si
está vacía, el primer archivo del zip que sea SQLite.
"""
from __future__ import annotations

import io
import zipfile
from dataclasses import dataclass

import dropbox
from dropbox.files import FileMetadata, FolderMetadata

from .config import DropboxConfig

READ_SCOPES = ["files.metadata.read", "files.content.read"]


@dataclass(frozen=True)
class RemoteFile:
    path: str
    content_hash: str
    size: int
    modified: str


class DropboxSource:
    def __init__(self, cfg: DropboxConfig):
        self._cfg = cfg
        self._dbx = dropbox.Dropbox(
            oauth2_refresh_token=cfg.refresh_token,
            app_key=cfg.app_key,
            app_secret=cfg.app_secret,
        )
        self._resolved: FileMetadata | None = None

    def _resolve(self) -> FileMetadata:
        if self._resolved is not None:
            return self._resolved
        md = self._dbx.files_get_metadata(self._cfg.db_path)
        if isinstance(md, FolderMetadata):
            zips = [
                e
                for e in self._list_entries(md.path_lower or self._cfg.db_path)
                if isinstance(e, FileMetadata) and e.name.lower().endswith(".zip")
            ]
            if not zips:
                raise ValueError(f"No hay archivos .zip en la carpeta {self._cfg.db_path}")
            md = max(zips, key=lambda e: e.server_modified)
        if not isinstance(md, FileMetadata):
            raise ValueError(f"{self._cfg.db_path} no es un archivo ni una carpeta")
        self._resolved = md
        return md

    def stat(self) -> RemoteFile:
        md = self._resolve()
        return RemoteFile(
            path=md.path_display or md.path_lower,
            content_hash=md.content_hash or md.rev,
            size=md.size,
            modified=md.server_modified.isoformat(),
        )

    def _list_entries(self, path: str, recursive: bool = False) -> list:
        res = self._dbx.files_list_folder(path, recursive=recursive)
        entries = list(res.entries)
        while res.has_more:
            res = self._dbx.files_list_folder_continue(res.cursor)
            entries.extend(res.entries)
        return entries

    def list_folder(self, path: str = "", recursive: bool = False) -> list[tuple[str, int | None]]:
        """Devuelve (ruta, tamaño) de cada entrada; tamaño None para carpetas."""
        out = [
            (e.path_display, e.size if isinstance(e, FileMetadata) else None)
            for e in self._list_entries(path, recursive)
        ]
        return sorted(out, key=lambda x: x[0].lower())

    def download(self) -> bytes:
        """Bytes de la base SQLite (ya extraída si venía en .zip)."""
        md = self._resolve()
        _, response = self._dbx.files_download(md.path_lower)
        return extract_db(response.content, self._cfg.db_member)


SQLITE_HEADER = b"SQLite format 3\x00"


def extract_db(data: bytes, member: str = "") -> bytes:
    """Si `data` es un .zip, devuelve la base que contiene; si no, `data` tal cual.

    Con `member` busca ese nombre; sin él, el primer archivo con cabecera SQLite.
    """
    if not zipfile.is_zipfile(io.BytesIO(data)):
        return data
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for info in z.infolist():
            if info.is_dir():
                continue
            if member:
                if info.filename.rsplit("/", 1)[-1] == member:
                    return z.read(info)
            else:
                with z.open(info) as fh:
                    if fh.read(len(SQLITE_HEADER)) == SQLITE_HEADER:
                        return z.read(info)
        names = [i.filename for i in z.infolist()]
    wanted = member or "ninguna base SQLite"
    raise ValueError(f"El zip no contiene {wanted}. Contiene: {names}")


def authorize_interactively(app_key: str, app_secret: str) -> str:
    """Flujo OAuth sin redirección: el cliente abre la URL, pulsa Permitir y copia el código."""
    flow = dropbox.DropboxOAuth2FlowNoRedirect(
        app_key,
        consumer_secret=app_secret,
        token_access_type="offline",
        scope=READ_SCOPES,
    )
    print("1. Abre esta URL con la sesión de Dropbox del cliente:\n")
    print(flow.start())
    print("\n2. Pulsa 'Permitir' y copia el código que aparece.")
    code = input("3. Pega el código aquí: ").strip()
    result = flow.finish(code)
    return result.refresh_token
