# Design

## Context

Las compras existentes ya son atómicas e idempotentes en Ventas. Para eventos de alta demanda se requiere desacoplar admisión y confirmación sin instalar infraestructura externa. PostgreSQL será el almacenamiento durable y el mecanismo de coordinación de la cola.

## Goals / Non-Goals

**Goals:** cola PostgreSQL durable, FIFO por evento, worker recuperable, consulta de posición, notificación, expiración, límites e idempotencia.

**Non-Goals:** Redis, RabbitMQ, Docker, orden global entre eventos, reserva prolongada de inventario, reemplazo de la validación final de Ventas o cambios de código en esta planificación.

## Decisions

- **Modelo durable:** una tabla de solicitudes conserva evento, cliente, operation_id, payload canónico, secuencia por evento, estado, vencimiento, intentos y resultado. Un índice único `(cliente_id, operation_id)` evita admisiones duplicadas.
- **FIFO por evento:** la secuencia se asigna transaccionalmente al admitir. El worker reclama solo la solicitud pendiente más antigua elegible de cada evento con bloqueo que evite doble procesamiento.
- **Estados:** `pendiente`, `procesando`, `confirmada`, `rechazada`, `expirada` y `fallida_reintentable`; los estados terminales preservan resultado y son consultables.
- **Worker:** un proceso asíncrono interno o comando separado consulta PostgreSQL, recupera reclamos vencidos y reintenta fallos transitorios. Al despachar, reutiliza `operation_id` y la API de compra existente.
- **Notificación:** se propone Server-Sent Events (SSE) desde Gateway por su modelo unidireccional servidor-cliente y compatibilidad HTTP; polling autenticado es el respaldo. WebSocket se difiere hasta necesitar mensajes bidireccionales.
- **Backpressure:** máximo configurable de pendientes por evento y límite de antigüedad. Al alcanzar el máximo, Gateway responde rechazo explícito, sin descartar solicitudes ya admitidas.
- **Activación propuesta, pendiente:** activación manual por administrador por evento antes del inicio de una venta masiva. La activación automática por umbral de tráfico se reserva para una change posterior con métricas aprobadas.

## Risks / Trade-offs

- PostgreSQL no reemplaza un broker especializado a escala extrema; cumple el alcance sin dependencias externas y mantiene durabilidad.
- FIFO estricto por evento puede reducir paralelismo; se privilegia equidad y trazabilidad.
- SSE requiere reconexión del navegador; la consulta HTTP hace al estado recuperable.

## Migration Plan

1. Aprobar política de activación, TTL, tamaño máximo e intentos.
2. Crear migraciones de cola y configuración por evento en bases `_test`.
3. Implementar admisión, worker, consulta y notificación sin retirar la compra directa.
4. Someter a fallos simulados, reintentos, saturación y concurrencia antes de habilitar por evento.

## Open Questions

- Aprobar activación manual por administrador como primera versión.
- Definir valores iniciales de TTL, capacidad por evento, reintentos y tiempo de reclamación del worker.
- Confirmar si el cliente puede cancelar una solicitud pendiente; se propone excluirlo inicialmente.