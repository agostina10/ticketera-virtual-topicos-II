# Spec Delta

## ADDED Requirements

### Requirement: Revalidación posterior a devolución
Las recomendaciones MUST revalidar o invalidar resultados afectados después de una devolución aprobada.

#### Scenario: Evento vuelve a tener disponibilidad
- **WHEN** una devolución aprobada libera inventario de un evento
- **THEN** una recomposición posterior puede considerar el evento según su disponibilidad vigente y demás criterios de elegibilidad