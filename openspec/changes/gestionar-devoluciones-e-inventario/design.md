# Design

## Context

Ventas es propietario de compras e inventario PostgreSQL; Gateway aplica autorización y compone historial y recomendaciones por HTTP. La restricción histórica de unicidad de asiento debe evolucionar para permitir múltiples ventas históricas del mismo asiento, pero solo una asignación activa a la vez.

## Goals / Non-Goals

**Goals:** solicitud propia, resolución administrativa, reintegro simulado, restauración exactamente una vez, historial preservado, disponibilidad y recomendaciones actualizadas.

**Non-Goals:** pasarela de pago real, devolución automática, cancelación de eventos, eliminación de compras, cambios retroactivos de precios o modificación de código durante esta planificación.

## Decisions

- **Estados auditables:** una devolución pasa por `pendiente`, `aprobada` o `rechazada`; las terminales no cambian. Se persisten solicitante, decisor, fechas, motivo y monto simulado.
- **Granularidad:** una solicitud referencia una compra/operación y valida que todas sus entradas sigan elegibles; si se requiere devolución parcial, deberá aprobarse como extensión posterior.
- **Idempotencia:** la solicitud usa una clave de operación del cliente; la aplicación de la devolución usa el ID único de devolución. Restricciones y transición condicional protegen contra duplicados y doble decisión.
- **Inventario e historial:** no se borra la compra ni se reasigna su asiento. Se agrega una relación de asignación activa o una unicidad parcial sobre asiento para las entradas no devueltas, sustituyendo `UNIQUE(asiento_id)` global. La nueva venta crea otra entrada histórica.
- **Transacción:** Ventas bloquea los registros relevantes, verifica estado y capacidad, registra aplicación/reintegro simulado y libera asiento o incrementa zona en una sola transacción.
- **Integración:** después de confirmar, Gateway invalida las recomendaciones del cliente afectado; disponibilidad dinámica se actualiza por su lectura normal desde Ventas, sin lógica duplicada.
- **Política propuesta, pendiente:** 72 horas desde compra y al menos 24 horas antes del evento. Se parametriza para no codificar una decisión no aprobada.

## Risks / Trade-offs

- Una operación con varias entradas complica devoluciones parciales; se difiere hasta contar con regla funcional explícita.
- La migración de unicidad debe conservar entradas existentes y determinar cuáles permanecen activas antes de crear la restricción parcial.
- Un evento muy próximo puede generar disputas; la política temporal queda pendiente de aprobación.

## Migration Plan

1. Respaldar y revisar compras, asientos, zonas y restricciones existentes en bases de prueba.
2. Crear migraciones nuevas para devoluciones y la regla de asignación activa; nunca alterar migraciones aplicadas.
3. Migrar y verificar primero en bases `_test`.
4. Implementar contratos, transacciones, historial e invalidación.
5. Ejecutar pruebas de concurrencia, idempotencia y regresión antes de cualquier despliegue autorizado.

## Open Questions

- Aprobar o ajustar la ventana propuesta: 72 horas desde compra y 24 horas antes del evento.
- Confirmar si una solicitud puede devolver parcialmente una compra agrupada.
- Confirmar si el reintegro simulado es siempre total o puede incluir retención/cargo configurable.