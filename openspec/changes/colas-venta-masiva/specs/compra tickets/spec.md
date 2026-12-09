# Spec Delta

## ADDED Requirements

### Requirement: Compra condicionada por política de cola
El sistema MUST encolar la compra en lugar de confirmarla sincrónicamente cuando la política aprobada active la cola para el evento.

#### Scenario: Cola no activa
- **WHEN** un cliente compra para un evento sin cola activa
- **THEN** el sistema conserva el flujo directo de compra existente

#### Scenario: Cola activa
- **WHEN** un cliente compra para un evento con cola activa
- **THEN** el sistema no promete una compra confirmada hasta que la solicitud sea procesada