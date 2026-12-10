# Spec Delta

## ADDED Requirements

### Requirement: Restauración atómica de inventario devuelto
Ventas MUST restaurar el inventario de una devolución aprobada dentro de la misma transacción que registra su aplicación.

#### Scenario: Devolución de asiento numerado
- **WHEN** se aprueba una devolución válida de una entrada con asiento
- **THEN** el asiento vuelve a estar disponible una sola vez y la devolución queda aplicada

#### Scenario: Devolución de entrada general
- **WHEN** se aprueba una devolución válida de una entrada de zona
- **THEN** la disponibilidad de la zona aumenta una sola unidad y no supera su capacidad

### Requirement: Reventa segura de asiento devuelto
Ventas MUST permitir una nueva compra de un asiento devuelto aprobado sin eliminar ni reasignar la compra histórica anterior.

#### Scenario: Asiento devuelto vuelve a venderse
- **WHEN** un asiento liberado por devolución aprobada es comprado por otro cliente
- **THEN** Ventas registra una nueva entrada y conserva ambas relaciones históricas diferenciadas

### Requirement: Aplicación idempotente de devolución
Ventas MUST deduplicar la aplicación de una devolución aprobada por su identificador único.

#### Scenario: Reintento de aplicación
- **WHEN** se reintenta aplicar una devolución ya aplicada
- **THEN** Ventas devuelve el resultado existente sin liberar inventario por segunda vez

### Requirement: Asignación activa única e historial preservado
Ventas MUST conservar cada compra histórica y garantizar que un asiento numerado tenga como máximo una compra activa. Una devolución aprobada MUST desactivar solo la asignación devuelta antes de permitir la reventa.

#### Scenario: Historial y asiento revendido
- **WHEN** se aprueba una devolución y posteriormente se vende el mismo asiento
- **THEN** existen dos compras históricas para el asiento y solo la venta más reciente permanece activa