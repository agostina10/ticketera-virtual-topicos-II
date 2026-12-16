# Design

## Context

Ventas es propietario de compras e inventario PostgreSQL; Gateway aplica autorización y compone historial y recomendaciones por HTTP. La restricción histórica de unicidad de asiento debe evolucionar para permitir múltiples ventas históricas del mismo asiento, pero solo una asignación activa a la vez.

## Goals / Non-Goals

**Goals:** solicitud propia, resolución administrativa, reintegro simulado, restauración exactamente una vez, historial preservado, disponibilidad y recomendaciones actualizadas.

**Non-Goals:** pasarela de pago real, devolución automática, cancelación de eventos, eliminación de compras, cambios retroactivos de precios, colas de venta, gestión de usuarios o chatbot.

## Decisions

- **Estados auditables:** una devolución pasa por `pendiente`, `aprobada` o `rechazada`; las terminales no cambian. Se persisten solicitante, decisor, fechas, motivo y monto simulado.
- **Granularidad:** una solicitud contiene una o más líneas que referencian entradas `compras` de una misma operación del cliente. Esto permite devoluciones completas o parciales de compras agrupadas, preservando cada entrada y su precio original.
- **Elegibilidad temporal:** se admite la solicitud si faltan 24 horas o más para el inicio del evento; se rechaza solo si faltan menos de 24 horas. Las fechas se normalizan a UTC antes de comparar. No se impone límite desde la fecha de compra.
- **Idempotencia y duplicados:** la solicitud usa una clave de operación del cliente; la aplicación usa el ID único de devolución. Una línea de devolución replica el estado de su cabecera y un índice parcial sobre `compra_id` bloquea solicitudes pendientes o aprobadas concurrentes sobre la misma entrada. Las rechazadas se conservan y no bloquean una solicitud posterior.
- **Inventario e historial:** no se borra ni se reasigna la compra histórica. `compras.activa` representa su asignación vigente; un índice único parcial sobre `asiento_id WHERE activa` reemplaza `UNIQUE(asiento_id)`. Al aprobar, la entrada deja de estar activa y la nueva venta crea otra fila histórica activa.
- **Transacción:** Ventas bloquea los registros relevantes, verifica estado y capacidad, registra aplicación/reintegro simulado y libera asiento o incrementa zona en una sola transacción.
- **Integración:** después de confirmar, Gateway invalida las recomendaciones del cliente afectado; disponibilidad dinámica se actualiza por su lectura normal desde Ventas, sin lógica duplicada.

## Risks / Trade-offs

- La migración de unicidad debe conservar entradas existentes y determinar cuáles permanecen activas antes de crear la restricción parcial.
- Un evento muy próximo puede generar disputas; la regla aprobada requiere rechazar solicitudes desde las 24 horas previas a su inicio.

## Migration Plan

1. Revisar compras, asientos, zonas y restricciones existentes exclusivamente en bases `_test`.
2. Crear una migración nueva con `compras.activa`, devoluciones, líneas auditables e índices parciales; nunca alterar migraciones aplicadas.
3. Migrar y verificar primero en bases `_test`; no ejecutar la migración en bases reales sin autorización explícita.
4. Implementar contratos, transacciones, historial e invalidación.
5. Ejecutar pruebas de concurrencia, idempotencia y regresión antes de cualquier despliegue autorizado.

## Open Questions

No hay preguntas abiertas para este bloque: se aprobó una ventana exclusiva de 24 horas antes del evento, devoluciones parciales y reintegro simulado del 100 % del precio original de las entradas seleccionadas.
## Evolución posterior

El cambio cancelacion-eventos-saldo-cliente incorpora el reintegro mediante saldo a favor del cliente, por el 100 % del importe efectivamente abonado, excluyendo los importes pendientes de pago en boletería.
