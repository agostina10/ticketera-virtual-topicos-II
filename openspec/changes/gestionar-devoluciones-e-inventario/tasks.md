# Tasks

## 1. Decisiones y contratos

- [x] 1.1 Aprobar política temporal, alcance de devolución parcial y regla de reintegro simulado.
- [x] 1.2 Definir contratos de solicitud, decisión, historial y errores en Gateway y Ventas.
- [x] 1.3 Definir estados terminales, auditoría e idempotencia de solicitud y aplicación.

## 2. Persistencia e inventario

- [x] 2.1 Diseñar y crear migración nueva para devoluciones, auditoría e identificadores idempotentes.
- [x] 2.2 Reemplazar de forma compatible `UNIQUE(asiento_id)` por una garantía de una sola asignación activa por asiento.
- [x] 2.3 Migrar y verificar datos históricos exclusivamente en bases `_test`.
- [x] 2.4 Implementar restauración transaccional de asientos y zonas con límites de capacidad.

## 3. Flujo e integración

- [x] 3.1 Implementar solicitud propia desde historial y decisión exclusiva de administrador.
- [x] 3.2 Implementar reintegro económico simulado y respuesta confirmada solo tras restaurar inventario.
- [x] 3.3 Exponer estado de devolución en historial privado.
- [x] 3.4 Invalidar o recomponer recomendaciones tras devolución aprobada.
- [x] 3.5 Verificar que el indicador dinámico refleje el inventario restaurado mediante Ventas.

## 4. Verificación

- [x] 4.1 Probar autorización, elegibilidad, solicitudes duplicadas y decisiones repetidas.
- [x] 4.2 Probar concurrencia de aprobación, doble liberación y reintentos idempotentes.
- [x] 4.3 Probar reventa de asiento devuelto preservando ambas entradas históricas.
- [x] 4.4 Ejecutar regresión de compras, disponibilidad, historial y recomendaciones en bases `_test`.
- [x] 4.5 Actualizar documentación y validar OpenSpec en modo estricto antes de cierre.

## 5. Interfaz de devoluciones

- [x] 5.1 Integrar solicitud, selección parcial, reintegro simulado y estado de devolución en Mis compras.
- [x] 5.2 Integrar consulta y decisión de devoluciones pendientes en la administración.
