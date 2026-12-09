# Spec Delta

## Purpose

Permite solicitar y resolver devoluciones con historial auditable, reintegro simulado e inventario restaurado de forma segura.

## ADDED Requirements

### Requirement: Solicitud de devolución propia
El sistema MUST permitir que un cliente solicite devolución únicamente para una compra propia confirmada y elegible.

#### Scenario: Cliente solicita una devolución válida
- **WHEN** un cliente solicita devolver una compra propia elegible desde su historial
- **THEN** el sistema registra una solicitud pendiente sin alterar la compra ni el inventario

#### Scenario: Cliente solicita una compra ajena
- **WHEN** un cliente intenta solicitar devolución para una compra de otro usuario
- **THEN** el sistema rechaza la solicitud sin revelar datos de la compra ajena

### Requirement: Decisión administrativa única
El sistema MUST permitir que solo un administrador apruebe o rechace una solicitud pendiente una única vez y registre el motivo.

#### Scenario: Administrador aprueba una solicitud pendiente
- **WHEN** un administrador aprueba una solicitud pendiente con motivo
- **THEN** el sistema conserva el administrador, la fecha, el motivo y el estado aprobado

#### Scenario: Decisión repetida
- **WHEN** un administrador intenta decidir una solicitud ya resuelta
- **THEN** el sistema rechaza la operación y conserva la decisión original

### Requirement: Elegibilidad temporal propuesta
El sistema MUST aplicar una política de elegibilidad configurable; la propuesta inicial es admitir solicitudes hasta 72 horas desde la compra y hasta 24 horas antes del inicio del evento.

#### Scenario: Solicitud dentro de la ventana propuesta
- **WHEN** la compra tiene menos de 72 horas y el evento inicia dentro de más de 24 horas
- **THEN** la solicitud es elegible según la política propuesta

#### Scenario: Solicitud fuera de la ventana propuesta
- **WHEN** vence cualquiera de los límites temporales configurados
- **THEN** el sistema rechaza la solicitud e informa que no es elegible

### Requirement: Historial de devolución
El sistema MUST conservar la compra original y mostrar al cliente el estado y detalle de sus devoluciones asociadas.

#### Scenario: Historial con devolución resuelta
- **WHEN** el cliente consulta su historial después de una decisión
- **THEN** ve la compra original y el estado, motivo y reintegro simulado de la devolución sin alterar el importe histórico