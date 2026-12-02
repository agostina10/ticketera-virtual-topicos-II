# Spec Delta

## MODIFIED Requirements

### Requirement: Catálogo de eventos publicados
Catálogo MUST exponer datos suficientes para que el recomendador calcule coincidencias.

#### Scenario: El cliente consulta los eventos
- **GIVEN** existe un evento publicado
- **WHEN** el microservicio consulta el catálogo
- **THEN** recibe ciudad, categoría, fecha, precio e identificador
