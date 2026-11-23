# Proposal

## Why

El Core funciona hoy como una aplicación FastAPI modular con persistencia SQLite, pero no cumple la arquitectura de microservicios requerida para la evolución del proyecto. Se necesita migrar la persistencia a PostgreSQL y separar las responsabilidades en servicios desplegables sin perder los datos existentes ni las garantías actuales de compra.

## What Changes

- Migrar gradualmente la persistencia del Core a PostgreSQL usando SQLAlchemy y Alembic.
- Crear un proceso verificable para copiar los datos SQLite existentes conservando identificadores, roles, hashes de contraseñas, estados y relaciones; mantener los archivos SQLite originales sin alterarlos ni eliminarlos.
- Separar el sistema en Gateway, Catálogo y Ventas, con contratos internos y límites de datos explícitos.
- Mantener en el Gateway los endpoints públicos y la autenticación JWT existentes durante esta migración.
- Mantener la gestión de eventos en Catálogo y asignar a Ventas la propiedad del inventario de asientos y zonas, las compras y la idempotencia para que la reserva y el registro de la compra sigan siendo atómicos.
- Coordinar la creación y publicación de eventos entre servicios con operaciones reintentables y tratamiento explícito de fallos parciales.
- Preservar el comportamiento de compras numeradas/no numeradas, autorización, disponibilidad, prevención de doble venta e idempotencia.
- Agregar pruebas automatizadas de migraciones, importación de datos, contratos HTTP, transacciones, idempotencia, autorización y fallos entre servicios.

No se incluyen devoluciones, colas de venta, recomendaciones, caché, búsqueda avanzada ni pruebas de estrés de las etapas posteriores.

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
- La fuente SQLite debe seleccionarse explícitamente: en la inspección actual `backend/ticketera.db` contiene datos y `ticketera.db` en la raíz está vacío. Ambos archivos deben permanecer intactos durante la migración.
