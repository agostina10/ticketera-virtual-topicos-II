# Spec Delta

## ADDED Requirements

### Requirement: Disponibilidad informativa para chatbot
Ventas MUST proporcionar disponibilidad actual al chatbot solo como información y sin reservar ni consumir inventario.

#### Scenario: Consulta de disponibilidad
- **WHEN** el chatbot consulta disponibilidad de un evento
- **THEN** Ventas responde el estado vigente sin modificar el inventario ni confirmar una compra
#### Scenario: Evento sin disponibilidad
- **WHEN** el chatbot consulta un evento sin entradas disponibles
- **THEN** Ventas informa disponibilidad cero sin modificar el inventario y Gateway excluye el evento de los resultados.
