# Spec Delta

## ADDED Requirements

### Requirement: Estado de devolución en historial
El historial privado MUST incluir el estado de devolución de cada compra cuando exista una solicitud asociada.

#### Scenario: Compra con solicitud pendiente
- **WHEN** el cliente consulta una compra con devolución pendiente
- **THEN** recibe el estado pendiente y no ve el inventario como liberado

#### Scenario: Compra devuelta
- **WHEN** el cliente consulta una compra con devolución aprobada
- **THEN** recibe el estado aprobado y el reintegro simulado preservando el detalle original de compra