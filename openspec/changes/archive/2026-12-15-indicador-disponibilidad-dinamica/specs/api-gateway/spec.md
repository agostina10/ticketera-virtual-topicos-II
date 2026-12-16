# Spec Delta

## ADDED Requirements

### Requirement: Cantidades de disponibilidad en respuestas compuestas
El Gateway MUST propagar la cantidad de entradas disponibles provista por Ventas en las respuestas de catálogo y de recomendaciones, sin eliminar los campos de disponibilidad existentes.

#### Scenario: Catálogo con cantidades actuales
- **WHEN** el Gateway compone una respuesta pública de eventos y Ventas responde cantidades válidas
- **THEN** cada evento incluye su cantidad actual de entradas disponibles junto con el estado de disponibilidad compatible

#### Scenario: Recomendaciones con cantidades actuales
- **WHEN** el Gateway devuelve recomendaciones elegibles y Ventas responde cantidades válidas
- **THEN** cada recomendación incluye la cantidad actual de entradas disponibles junto con el estado de disponibilidad compatible

#### Scenario: Fallo de Ventas al componer datos de disponibilidad
- **WHEN** Ventas no responde o entrega una respuesta que no permite determinar la disponibilidad requerida
- **THEN** el Gateway devuelve el error de servicio explícito aplicable y no inventa cantidades ni disponibilidad

### Requirement: Revalidación cuantitativa de recomendaciones en caché
El Gateway MUST consultar Ventas al servir una recomendación desde caché, actualizar las cantidades devueltas y excluir los eventos cuya cantidad actual sea cero.

#### Scenario: Acierto de caché con inventario reducido
- **WHEN** una entrada de recomendaciones aún vigente contiene un evento cuya cantidad cambió después de ser cacheada
- **THEN** el Gateway devuelve la cantidad actual consultada en Ventas en lugar del valor almacenado

#### Scenario: Acierto de caché con evento agotado
- **WHEN** una entrada de recomendaciones aún vigente contiene un evento cuya cantidad actual en Ventas es cero
- **THEN** el Gateway no devuelve ese evento en la respuesta de recomendaciones