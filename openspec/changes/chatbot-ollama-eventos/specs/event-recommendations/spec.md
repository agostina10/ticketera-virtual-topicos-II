# Spec Delta

## ADDED Requirements

### Requirement: Uso opcional de recomendaciones existentes
El chatbot MUST reutilizar recomendaciones existentes sin modificar su ranking ni su contrato cuando presente sugerencias a un cliente autorizado.

#### Scenario: Cliente con recomendaciones
- **WHEN** un cliente autenticado pide sugerencias en el chat
- **THEN** el chatbot puede presentar resultados vigentes del recomendador y sus motivos disponibles