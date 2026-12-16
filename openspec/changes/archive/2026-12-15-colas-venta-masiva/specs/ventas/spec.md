# Spec Delta

## ADDED Requirements

### Requirement: Compra despachada conserva garantías existentes
Ventas MUST procesar una solicitud despachada con la misma validación atómica e idempotente aplicada a una compra directa.

#### Scenario: Inventario ya no disponible
- **WHEN** una solicitud llega a procesamiento y su inventario ya no está disponible
- **THEN** Ventas rechaza la compra sin sobreventa y la solicitud queda resuelta como no confirmada

### Requirement: Recuperación de procesamiento interrumpido
Ventas MUST permitir reintentar una solicitud reclamada tras un fallo sin duplicar la compra ni el consumo de inventario.

#### Scenario: Worker interrumpido después del despacho
- **WHEN** un worker falla y otro recupera una solicitud no finalizada
- **THEN** el reintento devuelve o produce un único resultado de compra idempotente