## ADDED Requirements

### Requirement: Saldo a favor del cliente
El sistema MUST mantener un saldo individual, interno y simulado para cada cliente, inicialmente igual a cero.

#### Scenario: Cliente sin movimientos
- **WHEN** un cliente consulta su saldo por primera vez
- **THEN** el sistema informa un saldo igual a cero

### Requirement: Acreditacion de reintegros
El sistema MUST acreditar el importe correspondiente a las devoluciones aprobadas y a las entradas activas de eventos cancelados.

#### Scenario: Devolucion aprobada
- **WHEN** el administrador aprueba una devolucion
- **THEN** el sistema acredita el importe correspondiente una sola vez

#### Scenario: Evento cancelado
- **WHEN** se confirma la cancelacion de un evento
- **THEN** cada cliente recibe el importe de sus entradas activas segun los precios historicos registrados

#### Scenario: Entrada previamente devuelta
- **WHEN** se cancela un evento que contiene entradas previamente devueltas
- **THEN** el sistema no acredita nuevamente esas entradas

### Requirement: Historial privado de movimientos
El sistema MUST registrar las acreditaciones y consumos con importe, fecha, concepto y referencia de origen.

#### Scenario: Consulta de saldo
- **WHEN** el cliente consulta su perfil
- **THEN** visualiza su saldo disponible y sus movimientos

#### Scenario: Consulta de saldo ajeno
- **WHEN** un cliente intenta consultar el saldo de otro usuario
- **THEN** el sistema rechaza la solicitud

### Requirement: Utilizacion del saldo
El sistema MUST permitir al cliente utilizar opcionalmente su saldo en nuevas compras, sin permitir saldos negativos ni retiros de dinero.

#### Scenario: Saldo suficiente
- **WHEN** el cliente decide utilizar su saldo y este cubre el total
- **THEN** el sistema descuenta el importe total de la compra

#### Scenario: Saldo insuficiente
- **WHEN** el cliente decide utilizar su saldo y este es inferior al total
- **THEN** el sistema aplica el saldo disponible e informa el importe restante del pago simulado

#### Scenario: Cliente decide no utilizar su saldo
- **WHEN** el cliente confirma una compra sin utilizar su saldo
- **THEN** el saldo permanece sin cambios

### Requirement: Notificacion de reintegros
El sistema MUST informar al cliente mediante la interfaz cuando se acredite un reintegro.

#### Scenario: Reintegro por cancelacion
- **WHEN** el cliente consulta sus compras despues de una cancelacion
- **THEN** visualiza el evento cancelado y el importe acreditado
