# Baseline de migración

Fecha de captura: 2026-11-23.

## Pruebas existentes

Comando: `.venv\Scripts\python.exe -m pytest -q`, ejecutado desde `backend`.

Resultado: 15 pruebas aprobadas. La suite cubre autenticación y roles, creación/publicación de eventos, compras numeradas y no numeradas, concurrencia HTTP e idempotencia.

Advertencia existente: `StarletteDeprecationWarning` indica que el uso de `httpx` con `starlette.testclient` está obsoleto y recomienda instalar `httpx2`.

## Base SQLite de origen

- Ruta verificada: `backend/ticketera.db`.
- Tamaño: 49.152 bytes.
- SHA-256 antes de la copia: `6a5afefef53e3f547452232a10c2811051456797ce332a62ed42d06f42dd2228`.
- Apertura de inspección: solo lectura.
- `PRAGMA integrity_check`: `ok`.
- `PRAGMA foreign_key_check`: cero problemas.
- Conteos: usuarios 9, eventos 2, asientos 0, zonas 0, compras 0.

## Copia de seguridad

- Ruta: `C:\Users\Win10 1909\Documents\TicketeraBackups\ticketera-20261123-025538.sqlite3`.
- Tamaño: 49.152 bytes.
- SHA-256 de la copia: `8147c4e4d5b555225af16559a3a5c9288224faac172dbedc3f7eab90871eab97`.
- Verificación de la copia: integridad `ok`, cero problemas de claves foráneas y conteos iguales a la fuente.
- El SHA-256 de la fuente permaneció igual después de crear y validar la copia.

## PostgreSQL

No se detectó `psql`, `pg_isready`, `postgres` ni Docker en PATH; la conexión TCP a `127.0.0.1:5432` no está disponible. La prueba `alembic current` cargó el driver y la URL `postgresql+psycopg`, pero terminó con timeout al intentar conectar. Por lo tanto, la conexión a un PostgreSQL de desarrollo queda pendiente.
