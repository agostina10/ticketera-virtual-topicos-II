# Tasks

## 1. Baseline y PostgreSQL transitorio

- [x] 1.1 Capturar contratos y resultados de las pruebas actuales; documentar qué SQLite es la fuente y registrar sus hash, tablas, conteos e integridad en un reporte sin valores personales.
- [x] 1.2 Añadir configuración PostgreSQL por entorno y dependencias SQLAlchemy, Alembic y driver; verificar instalación y conexión al PostgreSQL de desarrollo.
- [ ] 1.3 Crear modelos SQLAlchemy para el esquema Core transitorio y verificar constraints de usuarios, eventos, asientos, zonas y compras con pruebas sobre PostgreSQL.
- [ ] 1.4 Crear la migración Alembic inicial del Core transitorio; verificar `upgrade head` sobre una base vacía y el esquema resultante.
- [ ] 1.5 Cambiar los repositorios del monolito a sesiones SQLAlchemy/PostgreSQL sin cambiar rutas públicas; verificar la suite existente y pruebas de contrato HTTP.

## 2. Importación y verificación de datos

- [ ] 2.1 Crear el importador SQLite de solo lectura con ruta de origen obligatoria y respaldo verificable; probar rechazo de rutas ausentes y conservación del archivo fuente.
- [ ] 2.2 Prevalidar esquemas, claves, relaciones y conflictos antes de insertar; probar que los datos inválidos detengan la importación sin escrituras parciales en el destino.
- [ ] 2.3 Importar usuarios, eventos, inventario y compras preservando IDs, roles, hashes bcrypt, estados y operation_id; verificarlo con una fixture SQLite representativa.
- [ ] 2.4 Hacer la importación repetible y sincronizar las secuencias PostgreSQL; verificar segunda ejecución sin duplicados y siguiente ID válido.
- [ ] 2.5 Comparar conteos, claves, relaciones, estados y hashes entre origen y destino; ejecutar la migración de prueba contra una copia y documentar el resultado.

## 3. Extracción del Gateway

- [ ] 3.1 Crear la aplicación Gateway y su base/migraciones SQLAlchemy-Alembic para usuarios y roles; probar `upgrade head`, registro y login.
- [ ] 3.2 Mover JWT, autenticación y autorización al Gateway; probar tokens válidos, inválidos, expirados y acceso según rol.
- [ ] 3.3 Mantener rutas, métodos, payloads, respuestas y códigos públicos existentes mediante Gateway; verificar contratos de autenticación, eventos y compras.
- [ ] 3.4 Añadir manejo de timeout y servicio upstream no disponible en Gateway; probar respuestas de error explícitas sin éxito falso.

## 4. Extracción de Catálogo y Ventas

- [ ] 4.1 Crear Catálogo como aplicación FastAPI con su base, modelos y migraciones Alembic; verificar creación, publicación y listado de eventos mediante pruebas de servicio.
- [ ] 4.2 Crear Ventas como aplicación FastAPI con su base, modelos y migraciones Alembic para inventario y compras; verificar constraints y migración limpia.
- [ ] 4.3 Mover el inventario de asientos y zonas a Ventas y hacer idempotente la provisión por event_id; probar registro idéntico repetido y rechazo de contenido conflictivo.
- [ ] 4.4 Coordinar desde Gateway la creación del borrador y la provisión de inventario; probar compensación ante fallo de Ventas y que el evento nunca quede publicado sin inventario.
- [ ] 4.5 Implementar confirmación de publicación Catálogo→Ventas y conservar ownership de event_owner; probar inventario ausente, upstream caído y publicación válida.
- [ ] 4.6 Mover compras a Ventas con verificación de cliente y publicación; probar entradas numeradas/no numeradas, agotamiento, permisos e integración HTTP.
- [ ] 4.7 Mantener reserva y compra en una transacción PostgreSQL con restricciones únicas y actualizaciones condicionales; probar dos solicitudes HTTP concurrentes para el mismo asiento y la última unidad de zona.
- [ ] 4.8 Aplicar `UNIQUE(cliente_id, operation_id)` y respuesta idempotente; probar replay idéntico, payload conflictivo, mismo ID entre clientes y que no cambie el inventario en replay.
- [ ] 4.9 Añadir pruebas de fallos y timeouts entre Gateway, Catálogo y Ventas; verificar que no haya compras confirmadas sin persistencia ni eventos publicados parcialmente.

## 5. Distribución final, corte y documentación

- [ ] 5.1 Crear migraciones Alembic independientes para las bases Gateway, Catálogo y Ventas; verificar que cada una se pueda crear desde cero.
- [ ] 5.2 Distribuir los datos PostgreSQL transitorios a las bases destino con importación re-ejecutable; comparar conteos, IDs, hashes y relaciones antes de habilitar tráfico.
- [ ] 5.3 Levantar Gateway, Catálogo, Ventas y PostgreSQL en el entorno local reproducible; verificar pruebas de integración y compatibilidad de rutas públicas.
- [ ] 5.4 Ejecutar suite completa sobre PostgreSQL, validaciones de Alembic y pruebas de regresión de compras/autenticación/eventos; registrar resultados aprobados.
- [ ] 5.5 Documentar configuración, migración, respaldo, cutover y rollback sin eliminar SQLite; comprobar que los pasos documentados puedan ejecutarse en una instalación limpia.
- [ ] 5.6 Habilitar el Gateway distribuido solo tras conciliación y smoke tests; verificar errores explícitos de upstream y que SQLite y el PostgreSQL transitorio sigan preservados.