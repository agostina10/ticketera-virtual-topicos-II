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

## Resultados posteriores registrados (2026-11-29)

Estos resultados provienen de ejecuciones anteriores de la sesión; no se repitieron para esta actualización documental.

| Ejecución | Backend y alcance | Resultado |
|---|---|---|
| Suite completa: `.venv\Scripts\python.exe -m pytest -q` desde `backend` | Suite mixta ejecutada con `DATABASE_URL` PostgreSQL configurada. Los casos PostgreSQL incluyen `test_modelos_postgresql.py`, `test_compras.py` y los cinco casos `test_ventas_postgresql_*` de `test_ventas_service.py`. La suite también contiene pruebas de servicio con SQLite en memoria y pruebas con dobles. | 118 aprobadas, 0 fallidas, 0 omitidas. Una advertencia de deprecación de Starlette/httpx. |
| Regresión focalizada de Gateway: `pytest -q tests\test_gateway_persistence.py tests\test_gateway_compras_proxy.py tests\test_gateway_eventos_proxy.py` | Las pruebas de persistencia del Gateway usan SQLite en memoria; los proxies HTTP usan respuestas simuladas. No usa PostgreSQL. | 36 aprobadas, 0 fallidas, 0 omitidas. Una advertencia de deprecación de Starlette/httpx. |

El resultado guardado de la suite completa no desglosa cuántas pruebas correspondieron a cada backend, por lo que no se atribuye un subtotal no registrado. Las pruebas PostgreSQL de `test_compras.py` y `test_ventas_service.py` crean datos sintéticos con identificadores únicos y no los eliminan automáticamente; deben ejecutarse solamente contra bases de prueba aisladas. Los casos de `test_importar_*.py` prueban la planificación y validaciones con dobles; no demuestran una importación real entre bases.

No consta una ejecución real de `--apply`, una conciliación posterior de las tres bases propietarias ni un `upgrade head` desde bases vacías. La prevalidación de bases temporales del 2026-11-29 encontró libres los nombres documentados en `tasks.md`, pero el rol PostgreSQL configurado no tiene permiso `CREATEDB`; no se creó ni modificó ninguna base.

## Verificación integral posterior (2026-11-29)

La suite se ejecutó desde `backend` después de cargar las variables de `backend/.env` en el proceso:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Resultado final: **124 aprobadas, 0 fallidas, 0 omitidas**, en 42,16 s, con una advertencia de deprecación de Starlette/httpx. La suite combina pruebas contra PostgreSQL —incluidas `test_compras.py`, `test_modelos_postgresql.py` y los cinco casos `test_ventas_postgresql_*` de `test_ventas_service.py`— con pruebas de servicios que usan SQLite en memoria o dobles HTTP. No se generó un subtotal exacto por backend. Las pruebas PostgreSQL dejan filas sintéticas con identificadores únicos; no se eliminaron datos.

La primera invocación, sin exportar las variables de `.env` al proceso de pytest, terminó con 115 aprobadas, 4 omitidas y 5 errores de setup por autenticación rechazada al usar las credenciales de prueba de `VENTAS_DATABASE_URL`. Al cargar `DATABASE_URL` desde `backend/.env`, la suite completa pasó como se indica arriba. Ambas invocaciones pudieron dejar filas sintéticas únicas; ninguna eliminó datos.

Se realizó además un smoke test HTTP de solo lectura con Gateway, Catálogo y Ventas levantados en puertos locales temporales. Las comprobaciones de salud respondieron correctamente; `GET /eventos` a través del Gateway devolvió `200` desde Catálogo; la consulta de inventario de Ventas devolvió `200`; y el replay de una compra sintética ya existente pasó por Gateway→Ventas→Catálogo con `200`, idempotencia confirmada e inventario sin cambios. No se crearon ni eliminaron registros durante este smoke test. Para realizarlo, se asignó temporalmente `DATABASE_URL` también a las tres URLs de servicio, porque el `.env` disponible no define `GATEWAY_DATABASE_URL`, `CATALOGO_DATABASE_URL` ni `VENTAS_DATABASE_URL`. Por tanto, esto no verifica bases propietarias independientes ni sustituye la instalación reproducible requerida por la tarea 5.3.

Uvicorn emitió access logs de las solicitudes HTTP del smoke test. La aplicación no tiene middleware ni logger propio que mida o registre duración de respuesta; los tiempos observados en el smoke test fueron medidos por el cliente y no constituyen una métrica del servicio. Tampoco se encontró configuración de CI en el repositorio (`.github`/workflows ausente); `CONTRIBUTE.md` describe GitHub Actions como una práctica prevista, no configurada.

Las tareas 5.3 y 5.4 siguen pendientes: faltan URLs y bases propietarias independientes, y las validaciones Alembic desde bases vacías continúan bloqueadas por `CREATEDB`. La suite aprobada no resuelve esos bloqueos.

## Verificación final de PostgreSQL independiente (2026-11-29)

Se actualizaron las URLs locales de Gateway, Catálogo y Ventas en `backend/.env`, derivándolas de la conexión existente y cambiando únicamente el nombre de base. Consultas de solo lectura confirmaron que los destinos son distintos de `ticketera_db` y accesibles con el rol `ticketera_user`. `CONNECT`, `public.USAGE` y `public.CREATE` son verdaderos en las bases verificadas; `CREATEDB` es falso, pero no se necesita para las bases ya creadas. No se mostró ni registró ninguna credencial.

### Revisiones actuales

| Base | Revisión leída de `alembic_version` |
|---|---|
| `ticketera_db` | `099b7437a406` |
| `ticketera_gateway` | `0001_gateway_schema` |
| `ticketera_catalogo` | `0001_catalogo_schema` |
| `ticketera_ventas` | `0001_ventas_schema` |

Las cuatro revisiones coinciden con los archivos de migración existentes. Esta verificación fue una consulta; no se ejecutó `alembic upgrade` ni se validó una migración desde una base vacía.

### Conciliación de solo lectura

Se compararon por identificador los registros de Core con los de la base propietaria. Los valores personales y los hashes se compararon en memoria, pero no se imprimieron:

| Dominio | Origen | Destino | Faltan en destino | Solo en destino | IDs con campos distintos |
|---|---:|---:|---:|---:|---:|
| Usuarios | 534 | 176 | 358 | 0 | 0 |
| Eventos | 177 | 54 | 123 | 0 | 0 |
| Asientos | 157 | 44 | 113 | 0 | 1 (`estado`) |
| Zonas | 59 | 19 | 40 | 0 | 0 |
| Compras | 121 | 31 | 90 | 0 | 1 (`asiento_id`, `cliente_id`, `evento_id`, `operation_id`) |

No se ejecutaron `--apply` ni escrituras de importadores. Las diferencias impiden declarar conciliados los destinos; antes de una importación deben resolverse los conflictos y aprobarse el plan. `TICKETERA_SOURCE_DATABASE_URL` no está configurada en `.env`, aunque `DATABASE_URL` identifica el origen `ticketera_db`.

### Suite completa e integración con las bases independientes

Comando: `.venv\Scripts\python.exe -m pytest -q`, desde `backend`, cargando las variables de `backend/.env`. Resultado: **129 aprobadas, 0 fallidas, 0 omitidas**, con una advertencia `StarletteDeprecationWarning` sobre `httpx` y `TestClient`. Como en ejecuciones anteriores, la suite puede dejar filas sintéticas en `ticketera_db`; no se eliminó ningún dato.

Se levantaron temporalmente los tres servicios con sus URLs propietarias. `POST /login` con un usuario inexistente consultó Gateway y devolvió `401`; `GET /eventos` a través del Gateway consultó Catálogo y devolvió `200` (44 eventos publicados); un replay de compra ya existente recorrió Gateway→Ventas→Catálogo y devolvió `200` idempotente. El conteo de compras de Ventas permaneció en 31 antes y después del replay. Las solicitudes HTTP de verificación no crearon registros y los procesos temporales se detuvieron al finalizar.

La integración entre servicios con bases independientes queda comprobada para esas lecturas y el replay. La suite no reemplaza la distribución real de datos, la conciliación satisfactoria ni la verificación `upgrade head` desde bases vacías.

### Logging HTTP y CI

El middleware HTTP compartido está aplicado a Gateway, Catálogo y Ventas; sus cinco pruebas focalizadas pasaron en la validación previa. El workflow `.github/workflows/backend.yml` define PostgreSQL efímero, migración Core existente y suite backend; el YAML y la estructura esperada se validaron localmente. No se ha ejecutado el job en GitHub Actions, por lo que su resultado alojado sigue pendiente.

### Evidencia posterior de GitHub Actions (2026-11-30)

La ejecución [Backend CI #1](https://github.com/agostina10/ticketera-virtual-topicos-II/actions/runs/46335468926), disparada por el push del commit `f0f586d13cc9d0a3f989f147e91603d74e2f8807` en `feature/etapa-1-core`, terminó con éxito. El job creó tres bases de servicio vacías dentro de PostgreSQL 16 efímero; la base Core también inició vacía. Los logs confirman `alembic upgrade head` correcto para Core (`099b7437a406`), Gateway (`0001_gateway_schema`), Catálogo (`0001_catalogo_schema`) y Ventas (`0001_ventas_schema`). Después, `pytest -q` finalizó con **129 aprobadas, 0 fallidas, 0 omitidas y 1 advertencia** en 17.54 segundos. La advertencia corresponde a deprecación de Starlette/httpx. Esta ejecución reemplaza la afirmación histórica inmediatamente anterior de que no constaba una ejecución alojada; no se repitieron pruebas locales ni se tocaron las bases actuales.
