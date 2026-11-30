# Proposal

## Why

La Etapa I del trabajo práctico requiere el backend y sus APIs, autenticación, gestión y publicación de eventos, compra de entradas numeradas y no numeradas, prevención de doble venta y mockups. El change conserva la arquitectura implementada de microservicios con bases PostgreSQL independientes y sus garantías de compra. La Etapa I no requiere importar el historial de SQLite ni distribuir los datos de la base transitoria.

## What Changes

- Migrar gradualmente la persistencia del Core a PostgreSQL usando SQLAlchemy y Alembic.
- Separar el sistema en Gateway, Catálogo y Ventas, con contratos internos y límites de datos explícitos.
- Mantener en el Gateway los endpoints públicos y la autenticación JWT existentes durante esta migración.
- Mantener la gestión de eventos en Catálogo y asignar a Ventas la propiedad del inventario de asientos y zonas, las compras y la idempotencia para que la reserva y el registro de la compra sigan siendo atómicos.
- Coordinar la creación y publicación de eventos entre servicios con operaciones reintentables y tratamiento explícito de fallos parciales.
- Preservar el comportamiento de compras numeradas/no numeradas, autorización, disponibilidad, prevención de doble venta e idempotencia.
- Agregar pruebas automatizadas de contratos HTTP, transacciones, idempotencia, autorización y fallos entre servicios.
- Mantener intactos los respaldos y las bases existentes; la importación histórica queda fuera del alcance de esta etapa.

No se incluyen devoluciones, colas de venta, recomendaciones, caché, búsqueda avanzada ni pruebas de estrés de las etapas posteriores.

## Decisión previa sobre distribución histórica (supersedida para Etapa I)

La propuesta original contemplaba importar la historia de SQLite y distribuir los datos de `ticketera_db` con los importadores existentes. Esa estrategia se conserva como antecedente: no hay evidencia de una aplicación real de los importadores ni de una conciliación satisfactoria, y no se desarrollará ni repetirá un importador SQLite.

## Decisión de alcance vigente (2026-11-29)

No se realizará importación histórica en la Etapa I. La suite PostgreSQL ejecutada sobre la configuración existente aprobó 129 pruebas, pero algunos casos dejan filas sintéticas persistentes; además, la conciliación encontró diferencias y dos conflictos cuyo origen no está completamente acreditado. El respaldo verificado contiene 9 usuarios y 2 eventos; en las bases actuales no se acreditó la conservación íntegra de esos registros. Esta evidencia impide distinguir de manera segura todos los datos legítimos de los datos de prueba.

La decisión es no sobrescribir, borrar ni importar registros: se conservan intactos el respaldo, `ticketera_db` y las tres bases propietarias. Las APIs de Etapa I operan sobre la arquitectura y las bases PostgreSQL independientes existentes; cualquier futura migración histórica requerirá un alcance separado y una procedencia de datos resuelta.

## Capabilities

### New Capabilities

- `api-gateway`: conservar la interfaz HTTP pública, autenticación JWT y enrutamiento hacia Catálogo y Ventas.
- `catalogo`: crear, publicar y consultar eventos, coordinando el requisito de inventario antes de publicar.
- `ventas`: gestionar inventario de tickets y compras con disponibilidad atómica e idempotencia por cliente.

### Modified Capabilities

Ninguna. No hay capacidades durables publicadas en `openspec/specs`; el change `etapa-1-core` existente no se modifica.

## Impact

- Afecta al backend Python/FastAPI, actualmente concentrado en `backend/main.py` y `backend/app/database.py`, y a sus pruebas.
- Incorpora PostgreSQL, SQLAlchemy y Alembic, más configuración y ejecución para los tres servicios.
- Cambia la persistencia interna y la comunicación entre componentes; los endpoints públicos actuales deben conservar su contrato durante la migración.
- El respaldo SQLite y las bases actuales se conservan como evidencia y recuperación; no son destinos ni fuentes de una importación requerida para esta etapa.
