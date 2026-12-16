# Proposal

## Why

RF06 y RT05 requieren atender eventos masivos sin perder orden, trazabilidad ni protección contra sobreventa. El flujo actual procesa compras sincrónicas e idempotentes, pero no posee una cola persistente, posiciones consultables ni notificaciones de avance.

## What Changes

- Incorporar una cola persistente en PostgreSQL, sin Redis, RabbitMQ, Docker ni una dependencia de mensajería adicional.
- Encolar solicitudes de compra por evento y procesarlas de manera FIFO dentro de cada evento mediante un worker asíncrono recuperable.
- Permitir consultar posición y estado, y notificar transiciones relevantes al cliente.
- Reutilizar el mecanismo de compra atómica e idempotente existente; la cola no sustituye la validación de Ventas.
- Definir límites de espera, expiración, reintentos, recuperación ante fallos, backpressure y observabilidad.
- Proponer una política explícita de activación de la cola, pendiente de aprobación.

## Capabilities

### New Capabilities

- **colas-venta-masiva:** admisión, ordenamiento, procesamiento, consulta y notificación de solicitudes de compra masiva.

### Modified Capabilities

- **compra tickets:** creación y consulta de solicitudes de compra encoladas cuando la política del evento lo requiera.
- **ventas:** ejecución idempotente de compras despachadas por la cola y preservación de la validación transaccional de inventario.
- **api-gateway:** coordinación de contratos, autenticación, consulta de estado y canal de notificación en tiempo real.

## Impact

La implementación futura requerirá tablas y migraciones de PostgreSQL, un worker y pruebas de concurrencia/fallos. Este change solo define el plan y conserva el flujo directo actual hasta que la política de activación sea aprobada e implementada.