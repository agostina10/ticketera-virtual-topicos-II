# Spec Delta

## ADDED Requirements

### Requirement: Compra condicionada por política de cola
El sistema MUST exigir un turno habilitado antes de confirmar una compra cuando la política active la cola para el evento.

#### Scenario: Cola no activa
- **WHEN** un cliente compra para un evento sin cola activa
- **THEN** el sistema conserva el flujo directo de compra existente

#### Scenario: Cola activa
- **WHEN** un cliente compra para un evento con cola activa sin turno vigente
- **THEN** Ventas rechaza la compra sin tocar inventario

#### Scenario: Turno habilitado
- **WHEN** el cliente con turno vigente confirma una compra
- **THEN** Ventas ejecuta la compra idempotente existente y libera el turno al terminar