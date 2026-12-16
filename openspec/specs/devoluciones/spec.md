# devoluciones Specification

## Purpose

Permite solicitar y resolver devoluciones con historial auditable, reintegro simulado e inventario restaurado de forma segura.

## Requirements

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

### Requirement: Elegibilidad temporal de devolución
El sistema MUST admitir una solicitud cuando falten 24 horas o más para el inicio del evento. El sistema MUST rechazarla cuando falten menos de 24 horas y MUST normalizar fechas con zona horaria a UTC antes de comparar. No MUST aplicar un límite adicional basado en la fecha de compra.

#### Scenario: Solicitud dentro de plazo
- **WHEN** faltan 24 horas o más para el inicio del evento
- **THEN** la solicitud es elegible sin considerar la antigüedad de la compra

#### Scenario: Solicitud fuera de plazo
- **WHEN** faltan menos de 24 horas para el inicio del evento
- **THEN** el sistema rechaza la solicitud e informa que no es elegible

#### Scenario: Límite exacto de 24 horas
- **WHEN** faltan exactamente 24 horas para el inicio del evento
- **THEN** el sistema admite la solicitud

### Requirement: Devolución total o parcial auditable
El sistema MUST permitir que el cliente seleccione una o varias entradas propias de una compra agrupada. El motivo de solicitud MUST ser obligatorio y el reintegro simulado MUST ser el 100 % de los precios originalmente pagados por las entradas seleccionadas.

#### Scenario: Devolución parcial de compra agrupada
- **WHEN** el cliente selecciona solo algunas entradas elegibles de una operación propia
- **THEN** el sistema conserva todas las compras históricas y crea una devolución pendiente solo para las entradas seleccionadas

#### Scenario: Solicitud duplicada sobre una entrada
- **WHEN** una entrada ya pertenece a una devolución pendiente o aprobada
- **THEN** el sistema rechaza una nueva solicitud sobre esa entrada sin modificar inventario

### Requirement: Historial de devolución
El sistema MUST conservar la compra original y mostrar al cliente el estado y detalle de sus devoluciones asociadas.

#### Scenario: Historial con devolución resuelta
- **WHEN** el cliente consulta su historial después de una decisión
- **THEN** ve la compra original y el estado, motivo y reintegro simulado de la devolución sin alterar el importe histórico
