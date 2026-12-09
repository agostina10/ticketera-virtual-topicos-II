# Proposal

## Why

El requisito obligatorio RF05 exige devoluciones controladas. Hoy una compra confirmada consume inventario de Ventas y se conserva en el historial, pero no existe un flujo auditable para que el cliente solicite una devolución, un administrador la resuelva y el inventario se restaure de forma segura.

## What Changes

- Incorporar una solicitud de devolución iniciada únicamente por el cliente desde su historial de compras.
- Incorporar revisión administrativa con decisiones de aprobación o rechazo y motivo registrado.
- Al aprobar, simular el reintegro económico y liberar de forma atómica el asiento o las unidades de zona afectadas.
- Conservar inmutables la compra y el historial, agregando el historial de devoluciones y sus estados.
- Evitar solicitudes duplicadas, decisiones administrativas repetidas y liberaciones duplicadas mediante estados, restricciones, transacciones e idempotencia.
- Reemplazar la restricción que impide reutilizar permanentemente un asiento vendido por una regla que preserve la venta histórica y permita revenderlo solamente después de una devolución aprobada.
- Integrar la restauración con las consultas de disponibilidad dinámica y con la invalidación/revalidación de recomendaciones.
- Proponer una política temporal de elegibilidad, pendiente de aprobación funcional.

## Capabilities

### New Capabilities

- **devoluciones:** solicitud, decisión administrativa, reintegro simulado y trazabilidad de devoluciones.

### Modified Capabilities

- **purchase-history:** exposición privada del estado y detalle de devoluciones relacionadas con compras del cliente.
- **ventas:** restauración transaccional y revendido seguro de inventario devuelto sin perder historial.
- **api-gateway:** contratos, autorización y coordinación de solicitudes y decisiones de devolución.
- **event-recommendations:** invalidación o recomposición de recomendaciones después de una devolución aprobada.

## Impact

La implementación futura afectará Gateway, Ventas, historial y recomendaciones; requerirá migraciones nuevas y pruebas de concurrencia, pero este change no modifica código, bases de datos ni migraciones. La política temporal propuesta debe aprobarse antes de implementar para evitar reglas de devolución inesperadas.