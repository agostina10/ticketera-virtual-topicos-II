# Spec Delta

## MODIFIED Requirements

### Requirement: Compra autorizada para un evento publicado
Ventas MUST mantener disponibilidad real independiente de cualquier caché.

#### Scenario: Un cliente compra para un evento publicado
- **GIVEN** el recomendador recibe datos potencialmente cacheados
- **WHEN** considera un evento disponible
- **THEN** Ventas o el endpoint autorizado confirma disponibilidad vigencia

#### Scenario: El solicitante no es cliente
- **GIVEN** el usuario selecciona una recomendación
- **WHEN** confirma la compra
- **THEN** Ventas aplica las reglas reales y no usa Redis como fuente definitiva

#### Scenario: El evento no está publicado o Catálogo no confirma su estado
- **GIVEN** el evento no está publicado o no puede confirmarse
- **WHEN** se solicita una compra
- **THEN** Ventas rechaza sin cambiar disponibilidad
