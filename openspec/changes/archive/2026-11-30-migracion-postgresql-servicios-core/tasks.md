# Tasks

## 1. Baseline y PostgreSQL transitorio

- [x] 1.1 Capturar contratos y resultados de las pruebas actuales; documentar qué SQLite es la fuente y registrar sus hash, tablas, conteos e integridad en un reporte sin valores personales.
- [x] 1.2 Añadir configuración PostgreSQL por entorno y dependencias SQLAlchemy, Alembic y driver; verificar instalación y conexión al PostgreSQL de desarrollo.
- [x] 1.3 Crear modelos SQLAlchemy para el esquema Core transitorio y verificar constraints de usuarios, eventos, asientos, zonas y compras con pruebas sobre PostgreSQL.
- [x] 1.4 Verificar `upgrade head` del Core desde una base PostgreSQL vacía y validar el esquema resultante. Verificada en GitHub Actions, ejecución 46335468926: la revisión `099b7437a406` se aplicó correctamente.
- [x] 1.5 Cambiar los repositorios del monolito a sesiones SQLAlchemy/PostgreSQL sin cambiar rutas públicas; verificar la suite existente y pruebas de contrato HTTP.

## Tareas retiradas del alcance de Etapa I (no ejecutadas)

- 2.1–2.5 Reutilización, validación, aplicación y conciliación de importadores históricos. No se ejecutaron; se retiran porque la procedencia de los datos está mezclada y los conflictos no están resueltos.
- 5.2 Aplicar importadores y conciliar datos históricos. No se ejecutó; queda fuera del alcance por la misma decisión.
- 5.6 Habilitar un cutover de datos condicionado a la conciliación histórica. No se ejecutó ni se requiere para la integración HTTP ya verificada en 5.3.

## 3. Extracción del Gateway

- [x] 3.1 Verificar `upgrade head` de Gateway desde una base PostgreSQL vacía. Verificada en GitHub Actions, ejecución 46335468926: la revisión `0001_gateway_schema` se aplicó correctamente.
- [x] 3.2 Mover JWT, autenticación y autorización al Gateway; probar tokens válidos, inválidos, expirados y acceso según rol.
- [x] 3.3 Mantener rutas, métodos, payloads, respuestas y códigos públicos existentes mediante Gateway; verificar contratos de autenticación, eventos y compras.
- [x] 3.4 Añadir manejo de timeout y servicio upstream no disponible en Gateway; probar respuestas de error explícitas sin éxito falso.

## 4. Extracción de Catálogo y Ventas

- [x] 4.1 Crear Catálogo como aplicación FastAPI con su base, modelos y migraciones Alembic; verificar creación, publicación y listado de eventos mediante pruebas de servicio.
- [x] 4.2 Verificar `upgrade head` de Ventas desde una base PostgreSQL vacía y sus constraints. Verificada en GitHub Actions, ejecución 46335468926: la revisión `0001_ventas_schema` se aplicó correctamente.
- [x] 4.3 Mover el inventario de asientos y zonas a Ventas y hacer idempotente la provisión por event_id; probar registro idéntico repetido y rechazo de contenido conflictivo.
- [x] 4.4 Coordinar desde Gateway la creación del borrador y la provisión de inventario; probar compensación ante fallo de Ventas y que el evento nunca quede publicado sin inventario.
- [x] 4.5 Implementar confirmación de publicación Catálogo→Ventas y conservar ownership de event_owner; probar inventario ausente, upstream caído y publicación válida.
- [x] 4.6 Mover compras a Ventas con verificación de cliente y publicación; probar entradas numeradas/no numeradas, agotamiento, permisos e integración HTTP.
- [x] 4.7 Mantener reserva y compra en una transacción PostgreSQL con restricciones únicas y actualizaciones condicionales; probar dos solicitudes HTTP concurrentes para el mismo asiento y la última unidad de zona.
- [x] 4.8 Aplicar `UNIQUE(cliente_id, operation_id)` y respuesta idempotente; probar replay idéntico, payload conflictivo, mismo ID entre clientes y que no cambie el inventario en replay.
- [x] 4.9 Añadir pruebas de fallos y timeouts entre Gateway, Catálogo y Ventas; verificar que no haya compras confirmadas sin persistencia ni eventos publicados parcialmente.

## 5. Operación integrada y documentación

- [x] 5.1 Verificar `upgrade head` desde bases PostgreSQL vacías para Gateway, Catálogo y Ventas. Verificada en GitHub Actions, ejecución 46335468926: las revisiones `0001_gateway_schema`, `0001_catalogo_schema` y `0001_ventas_schema` se aplicaron correctamente.
- [x] 5.3 Levantar Gateway, Catálogo, Ventas y PostgreSQL con la configuración documentada; verificar integración y contratos públicos en el entorno local reproducible.
- [x] 5.4 Ejecutar y registrar la suite completa: 129 aprobadas, 0 fallidas y 0 omitidas. La ejecución incluyó pruebas PostgreSQL, SQLite en memoria y dobles, sin subtotal exacto por backend; pudo dejar filas sintéticas en las bases configuradas. No equivale a verificar migraciones desde bases vacías.
- [x] 5.5 Actualizar README y CONTRIBUTE con la configuración, ejecución de servicios, pruebas aisladas, CI y exclusión de importación histórica; revisar su coherencia con el alcance definitivo de Etapa I. No se afirma una instalación limpia, que no se ejecutó.

## Bloqueos de verificación desde bases vacías

- En la prevalidación del `2026-11-29` se comprobó que los nombres temporales `ticketera_core_verify_20261129_2000`, `ticketera_gateway_verify_20261129_2000`, `ticketera_catalogo_verify_20261129_2000` y `ticketera_ventas_verify_20261129_2000` no existían y que el rol no tenía `CREATEDB`; no se crearon bases ni se ejecutaron migraciones.
- Las bases actuales `ticketera_db`, `ticketera_gateway`, `ticketera_catalogo` y `ticketera_ventas` sí existen, permiten conexión y creación en `public`, y sus revisiones Alembic actuales están registradas más abajo. Esto no sustituye la verificación `upgrade head` desde bases vacías; no se reutilizarán ni limpiarán para ese fin.
- El workflow prepara bases vacías dentro de su servicio PostgreSQL efímero, sin requerir `CREATEDB` en las bases locales. Las tareas de migración no se marcarán completas hasta que el job se ejecute exitosamente en GitHub Actions.

## Verificación integral previa a URLs propietarias (2026-11-29, histórica)

> Este registro corresponde a la ejecución anterior, cuando el `.env` no tenía URLs propietarias. La verificación posterior con bases independientes está documentada al final de este archivo.

- La suite completa aprobó 124 pruebas (0 fallidas, 0 omitidas) al cargar `backend/.env`; el resultado y su alcance están detallados en `baseline.md`. Las pruebas PostgreSQL agregaron filas sintéticas únicas y no se eliminaron datos.
- El smoke test HTTP confirmó salud de los tres servicios, lectura Gateway→Catálogo y replay idempotente Gateway→Ventas→Catálogo sin cambios de inventario. Se usó `ticketera_db` temporalmente para las tres URLs porque no hay URLs de bases propietarias configuradas; no equivale a una instalación distribuida reproducible, por lo que 5.3 permanece pendiente.
- 5.4 permanece pendiente: aunque la suite se ejecutó, no se verificaron migraciones `upgrade head` desde bases vacías, bloqueadas por falta de `CREATEDB`.
- Uvicorn registró las solicitudes de prueba, pero no se encontró instrumentación de duración de respuesta en la aplicación. Tampoco hay configuración de CI en el repositorio; ambas observaciones se detallan en `baseline.md`.

## Verificación final con bases independientes (2026-11-29)

- Las URLs configuradas en `backend/.env` apuntan a cuatro bases distintas: Core `ticketera_db`, Gateway `ticketera_gateway`, Catálogo `ticketera_catalogo` y Ventas `ticketera_ventas`. El rol `ticketera_user` pudo conectarse a las cuatro y tiene `USAGE` y `CREATE` en `public`; `CREATEDB` permanece desactivado, pero no impide usar las bases existentes. Las tablas actuales pertenecen al rol de servicio.
- Consultas de solo lectura confirmaron las revisiones Alembic `099b7437a406`, `0001_gateway_schema`, `0001_catalogo_schema` y `0001_ventas_schema`, coincidentes con las revisiones locales. No se ejecutó Alembic.
- La conciliación posterior a la suite encontró faltantes y conflictos; no se ejecutaron importadores. Los conteos de origen/destino y campos con diferencias, sin IDs ni datos personales, están en `baseline.md`. `TICKETERA_SOURCE_DATABASE_URL` falta en `.env`; además, los conflictos existentes deben resolverse antes de aplicar importaciones.
- La integración local usó las cuatro bases independientes: login inexistente consultó Gateway y respondió `401`; `GET /eventos` por Gateway consultó Catálogo y respondió `200`; un replay de compra pasó por Gateway→Ventas→Catálogo y respondió `200` idempotente, con 31 compras antes y después. No se crearon registros durante estas solicitudes.
- Suite completa ejecutada con `.env`: 129 aprobadas, 0 fallidas, 0 omitidas y una advertencia de deprecación Starlette/httpx. Las pruebas PostgreSQL pueden dejar filas sintéticas en `ticketera_db`; no se eliminó ningún dato.
- El middleware reutilizable de logs HTTP y el workflow GitHub Actions con PostgreSQL efímero están implementados; sus pruebas focalizadas y la validación local del YAML pasaron en la ejecución previa. No consta una ejecución alojada del workflow.
- En esta instantánea histórica, 5.3 queda verificada, mientras la importación y las verificaciones desde bases vacías permanecían pendientes.

## Evidencia de GitHub Actions (2026-11-30)

- Workflow: [Backend CI, ejecución 1](https://github.com/agostina10/ticketera-virtual-topicos-II/actions/runs/46335468926), commit `f0f586d13cc9d0a3f989f147e91603d74e2f8807`, rama `feature/etapa-1-core`; job `backend-tests` finalizó con `success`.
- PostgreSQL 16 fue efímero para el job. Core partió de la base vacía `ticketera_core_test`; el paso de CI creó `ticketera_gateway_test`, `ticketera_catalogo_test` y `ticketera_ventas_test` vacías.
- Los cuatro pasos de Alembic finalizaron correctamente: Core `099b7437a406`, Gateway `0001_gateway_schema`, Catálogo `0001_catalogo_schema` y Ventas `0001_ventas_schema`.
- La suite del backend reportó `129 passed, 1 warning in 17.54s`; no hubo fallos ni pruebas omitidas. La advertencia fue deprecación de Starlette/httpx.
- Esta evidencia actualiza el registro histórico anterior que indicaba que el workflow aún no tenía una ejecución alojada. No se repitieron pruebas localmente ni se accedió a las bases de desarrollo.

## Estado tras ajustar el alcance (2026-11-29)

- Las tareas 2.1–2.5, 5.2 y 5.6 se retiraron del checklist activo por decisión de alcance; ninguna se marca como realizada.
- La suite existente de 129 pruebas y la integración HTTP están documentadas como evidencia; no se repitieron.
- README y CONTRIBUTE se alinearon con la exclusión de importación histórica y la ejecución aislada; 5.5 queda verificada por revisión documental. No se afirma una instalación limpia.
- Permanecen pendientes 1.4, 3.1, 4.2 y 5.1 (migraciones desde bases vacías), preparadas en CI pero sin evidencia de ejecución del job.
- Se conservan las bases PostgreSQL actuales y los respaldos sin cambios. No se ejecutaron importadores ni cutover histórico.