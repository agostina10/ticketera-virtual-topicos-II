# Design

## Context

Las compras existentes ya son atómicas e idempotentes en Ventas. Para eventos de alta demanda se requiere desacoplar admisión y confirmación sin instalar infraestructura externa. PostgreSQL será el almacenamiento durable y el mecanismo de coordinación de la cola.

## Goals / Non-Goals

**Goals:** cola PostgreSQL durable, FIFO por evento, turnos temporales, consulta de posición, notificación, expiración, límites e idempotencia.

**Non-Goals:** Redis, RabbitMQ, Docker, orden global entre eventos, reserva prolongada de inventario, reemplazo de la validación final de Ventas o cambios de código en esta planificación.

## Decisions

- **Modelo durable:** configuración por evento y solicitudes persistentes con `evento_id`, cliente, `operation_id`, secuencia, estado, creación y vencimiento. La unicidad `(cliente_id, operation_id)` evita admisiones duplicadas.
- **FIFO por evento:** la secuencia se asigna transaccionalmente bajo un advisory lock PostgreSQL por evento. Las promociones respetan el orden y no imponen orden global entre eventos.
- **Estados:** `esperando`, `habilitado`, `comprando`, `comprado`, `cancelado` y `vencido`. Los terminales preservan trazabilidad y sólo el propietario puede consultarlos.
- **Turno y expiración:** no se reserva inventario. La promoción entrega hasta `capacidad_simultanea` turnos que vencen tras `duracion_turno_segundos`; una operación de ingreso, consulta, cancelación o compra vence y promueve solicitudes de forma transaccional y recuperable tras reinicios, sin worker externo.
- **Compra:** Ventas exige un turno habilitado para un evento con cola activa, cambia transitoriamente a `comprando` y lo libera como `comprado` al confirmar. Una repetición idempotente de una compra ya registrada conserva su resultado sin requerir otro turno.
- **Notificación:** se propone Server-Sent Events (SSE) desde Gateway por su modelo unidireccional servidor-cliente y compatibilidad HTTP; polling autenticado es el respaldo. WebSocket se difiere hasta necesitar mensajes bidireccionales.
- **Backpressure:** máximo configurable de pendientes por evento y límite de antigüedad. Al alcanzar el máximo, Gateway responde rechazo explícito, sin descartar solicitudes ya admitidas.
- **Activación:** un administrador activa o desactiva la cola por evento y configura simultaneidad, máximo pendiente y duración. Los valores iniciales son 1 cliente simultáneo, 100 pendientes y 600 segundos. La activación automática por umbral de tráfico se reserva para una change posterior.

## Risks / Trade-offs

- PostgreSQL no reemplaza un broker especializado a escala extrema; cumple el alcance sin dependencias externas y mantiene durabilidad.
- FIFO estricto por evento puede reducir paralelismo; se privilegia equidad y trazabilidad.
- SSE requiere reconexión del navegador; la consulta HTTP hace al estado recuperable.

## Migration Plan

1. Activación manual por administrador con valores iniciales explícitos.
2. Crear y aplicar la migración de cola sólo en `ticketera_ventas_test`.
3. Implementar admisión, promoción transaccional, consulta, polling y SSE sin retirar la compra directa.
4. Someter a expiración, cancelación, saturación, concurrencia e idempotencia antes de habilitar por evento.

## Open Questions

- La compra no se despacha automáticamente: el cliente usa el turno para elegir y confirmar entradas.
- El SSE requiere un cliente que pueda enviar autorización; el mockup utiliza polling autenticado de 3 segundos como respaldo compatible.