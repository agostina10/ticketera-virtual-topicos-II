# Tasks

## 1. Política y contratos

- [ ] 1.1 Aprobar la activación manual por evento o definir el criterio alternativo.
- [ ] 1.2 Definir TTL, capacidad, reintentos, reclamo máximo y política de cancelación.
- [ ] 1.3 Documentar contratos de admisión, consulta, SSE y errores de saturación.

## 2. Persistencia y worker

- [ ] 2.1 Crear migraciones nuevas de solicitudes, secuencia por evento, estados y configuración.
- [ ] 2.2 Implementar admisión idempotente y asignación FIFO transaccional por evento.
- [ ] 2.3 Implementar worker recuperable, reclamación segura, expiración y reintentos.
- [ ] 2.4 Reutilizar la compra idempotente existente al despachar solicitudes.

## 3. Gateway y experiencia

- [ ] 3.1 Implementar selección de flujo directo o encolado según política del evento.
- [ ] 3.2 Exponer consulta autenticada de posición y resultado propio.
- [ ] 3.3 Implementar SSE y polling de respaldo sin exponer datos de otros clientes.
- [ ] 3.4 Implementar límites de admisión y observabilidad de profundidad, edad y fallos.

## 4. Verificación

- [ ] 4.1 Probar FIFO por evento, independencia entre eventos e idempotencia de admisión.
- [ ] 4.2 Probar expiración, recuperación de worker, reintentos y resultados terminales.
- [ ] 4.3 Probar concurrencia, backpressure y que Ventas evita toda sobreventa.
- [ ] 4.4 Probar SSE, reconexión y consulta de respaldo con autorización.
- [ ] 4.5 Ejecutar regresión de compra directa e indicador de disponibilidad en bases `_test`.