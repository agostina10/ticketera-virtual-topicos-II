# purchase-history Specification

## Purpose
Permitir al cliente consultar su historial de compras, entradas, pagos y devoluciones, preservando la informacion historica.

## Requirements

### Requirement: Estado de devolución en historial
El historial privado MUST incluir el estado de devolución de cada compra cuando exista una solicitud asociada.

#### Scenario: Compra con solicitud pendiente
- **WHEN** el cliente consulta una compra con devolución pendiente
- **THEN** recibe el estado pendiente y no ve el inventario como liberado

#### Scenario: Compra devuelta
- **WHEN** el cliente consulta una compra con devolución aprobada
- **THEN** recibe el estado aprobado y el reintegro simulado preservando el detalle original de compra

#### Scenario: Compra incluida en devolución parcial
- **WHEN** una operación agrupada tiene solo algunas entradas devueltas
- **THEN** el historial identifica individualmente las entradas devueltas y conserva las restantes como compras activas

### Requirement: Acciones de devolución en historial
El historial privado MUST permitir seleccionar únicamente entradas vigentes sin devolución pendiente o aprobada, mostrar el reintegro simulado calculado con sus precios históricos y requerir un motivo antes de enviar la solicitud.

#### Scenario: Cliente intenta seleccionar una entrada ya solicitada
- **WHEN** una entrada tiene una devolución pendiente o aprobada
- **THEN** la interfaz la muestra con su estado y no permite incluirla en una nueva solicitud
