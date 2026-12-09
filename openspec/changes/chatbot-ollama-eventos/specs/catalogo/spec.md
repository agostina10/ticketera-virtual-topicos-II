# Spec Delta

## ADDED Requirements

### Requirement: Datos estructurados para consultas conversacionales
Catálogo MUST exponer eventos publicados con campos necesarios para filtrar categoría, ciudad, fecha, horario, público destinatario y precio de referencia.

#### Scenario: Evento publicado consultable
- **WHEN** Gateway consulta eventos publicados para una respuesta conversacional
- **THEN** Catálogo devuelve únicamente eventos publicados con los campos disponibles