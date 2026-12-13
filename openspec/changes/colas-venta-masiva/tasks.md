# Tasks

## 1. Política y contratos

- [x] 1.1 Aprobar la activación manual por evento o definir el criterio alternativo.
- [x] 1.2 Definir TTL, capacidad, reintentos, reclamo máximo y política de cancelación.
- [x] 1.3 Documentar contratos de admisión, consulta, SSE y errores de saturación.

## 2. Persistencia y worker

- [x] 2.1 Crear migraciones nuevas de solicitudes, secuencia por evento, estados y configuración.
- [x] 2.2 Implementar admisión idempotente y asignación FIFO transaccional por evento.
- [x] 2.3 Implementar worker recuperable, reclamación segura, expiración y reintentos.
- [x] 2.4 Reutilizar la compra idempotente existente al despachar solicitudes.

## 3. Gateway y experiencia

- [x] 3.1 Implementar selección de flujo directo o encolado según política del evento.
- [x] 3.2 Exponer consulta autenticada de posición y resultado propio.
- [x] 3.3 Implementar SSE y polling de respaldo sin exponer datos de otros clientes.
- [x] 3.4 Implementar límites de admisión y observabilidad de profundidad, edad y fallos.

## 4. Verificación

- [x] 4.1 Probar FIFO por evento, independencia entre eventos e idempotencia de admisión.
- [x] 4.2 Probar expiración, recuperación de worker, reintentos y resultados terminales.
- [x] 4.3 Probar concurrencia, backpressure y que Ventas evita toda sobreventa.
- [x ] 4.4 Probar SSE, reconexión y consulta de respaldo con autorización.
- [ X] 4.5 Ejecutar regresión de compra directa e indicador de disponibilidad en bases `_test`.