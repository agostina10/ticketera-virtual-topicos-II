## ADDED Requirements

### Requirement: Reintegros por cancelacion
Ventas MUST procesar los reintegros de las entradas activas de un evento cancelado sin eliminar las compras historicas.

#### Scenario: Cancelacion con compras activas
- **WHEN** se procesa una cancelacion administrativa autorizada
- **THEN** Ventas desactiva las entradas activas y acredita sus importes historicos

#### Scenario: Cancelacion con devolucion pendiente
- **WHEN** una entrada activa tiene una devolucion pendiente y se cancela su evento
- **THEN** el sistema resuelve la solicitud mediante el reintegro por cancelacion sin duplicar acreditaciones

#### Scenario: Reintento de cancelacion
- **WHEN** se repite una cancelacion previamente procesada
- **THEN** Ventas conserva los reintegros originales sin generar nuevas acreditaciones

#### Scenario: Compra sin precio historico
- **WHEN** una entrada que debe reintegrarse no tiene precio historico registrado
- **THEN** el sistema informa el conflicto sin inventar importes ni confirmar un reintegro incorrecto

### Requirement: Atomicidad del saldo
Ventas MUST registrar los cambios de saldo, movimientos, compras y devoluciones relacionadas dentro de transacciones consistentes.

#### Scenario: Error durante una compra o reintegro
- **WHEN** ocurre un error antes de confirmar la transaccion
- **THEN** el sistema revierte los cambios correspondientes

#### Scenario: Consumo simultaneo del saldo
- **WHEN** un cliente realiza compras concurrentes utilizando su saldo
- **THEN** Ventas impide consumir un importe superior al saldo disponible

### Requirement: Idempotencia del saldo
Ventas MUST impedir acreditaciones y consumos duplicados.

#### Scenario: Reintento de compra
- **WHEN** se repite una compra identica con el mismo operation_id
- **THEN** el sistema devuelve el resultado original sin volver a descontar saldo

#### Scenario: Reutilizacion conflictiva
- **WHEN** se reutiliza un operation_id cambiando los datos de compra o la opcion de utilizar saldo
- **THEN** el sistema rechaza la solicitud

### Requirement: Bloqueo de ventas y colas por cancelacion
Ventas MUST impedir nuevas compras y nuevos turnos para eventos cuya cancelacion se encuentra en procesamiento o confirmada.

#### Scenario: Evento cancelado con cola activa
- **WHEN** se procesa la cancelacion del evento
- **THEN** las solicitudes de cola no completadas pasan a cancelado y se conserva su historial

#### Scenario: Compra concurrente con cancelacion
- **WHEN** una compra y una cancelacion compiten por el mismo evento
- **THEN** el sistema garantiza que la compra sea rechazada o incluida en los reintegros correspondientes
