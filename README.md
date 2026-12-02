# Sync Dropbox (SQLite) → Google Sheets

Cada 10 min: lee en solo lectura la base SQLite que la app deja en Dropbox y copia sus tablas a Google Sheets.
Si el archivo no cambió (hash de Dropbox), no hace nada.

## Puesta en marcha
1. **Dropbox**: crea una app en dropbox.com/developers (acceso "Full Dropbox", permisos `files.metadata.read` y `files.content.read`). Copia app key y secret al `.env`.
2. `python -m sukpanchi_sync auth-dropbox` → abre la URL con la sesión de Dropbox del cliente, pulsa Permitir, pega el código → obtienes `DROPBOX_REFRESH_TOKEN`.
   Luego `python -m sukpanchi_sync list-dropbox -r` para encontrar el archivo de la BD y ponerlo en `DROPBOX_DB_PATH`.
3. **Google**: proyecto en Google Cloud, activa Google Sheets API, crea una cuenta de servicio y descarga su JSON. Comparte el Sheet con su correo como Editor.
4. Completa `.env` (ver `.env.example`).
5. `python -m sukpanchi_sync list-tables` → revisa tablas y columnas; ajusta `SYNC_TABLES` si no quieres todas.
6. `python -m sukpanchi_sync sync --force` → primera carga.

## Respaldos en .zip
Si la app deja respaldos `.zip` con nombre fechado, apunta `DROPBOX_DB_PATH` a la carpeta: el servicio toma
el `.zip` más reciente y extrae la base SQLite que contenga (o la indicada en `DROPBOX_DB_MEMBER`).
Las fechas de texto (`AAAA-MM-DD hh:mm`) se escriben como fechas reales de Sheets.

## Automatizar
`.github/workflows/sync.yml` corre cada 10 min. Define como secretos del repo: `DROPBOX_APP_KEY`, `DROPBOX_APP_SECRET`, `DROPBOX_REFRESH_TOKEN`, `DROPBOX_DB_PATH`, `GOOGLE_SHEET_ID`, `GOOGLE_SERVICE_ACCOUNT_JSON` (contenido completo del JSON). Opcionales como variables: `SYNC_TABLES`, `SHEET_PREFIX`.

## Pruebas
`uv run --no-project --with-requirements requirements.txt --with pytest pytest`

## Notas
- Cada tabla se reemplaza completa en su hoja; la hoja `_sync_meta` guarda el último hash.
- No edites a mano las hojas sincronizadas: se sobrescriben. Haz fórmulas en otras hojas.
