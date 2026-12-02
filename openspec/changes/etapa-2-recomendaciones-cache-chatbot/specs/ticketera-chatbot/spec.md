# Spec Delta

## Purpose

Proporcionar una conversación local sobre eventos sin inventar datos ni ejecutar cambios por sí sola.

## ADDED Requirements

### Requirement: Comprensión y respuestas reales
El chatbot MUST comprender consultas de ciudad, categoría, presupuesto, precio, fecha y disponibilidad.

#### Scenario: Consulta con resultados
- **GIVEN** existen eventos que coinciden
- **WHEN** el usuario formula una consulta válida
- **THEN** informa datos reales y enlaza al detalle correspondiente

#### Scenario: Consulta sin resultados
- **GIVEN** no existen coincidencias
- **WHEN** el usuario consulta
- **THEN** informa claramente que no encontró eventos

### Requirement: Tool Calling obligatorio
El modelo local MUST consultar herramientas para obtener catálogo y disponibilidad y MUST NOT inferir datos no observados.

#### Scenario: Herramientas disponibles
- **GIVEN** Ollama ofrece Tool Calling compatible
- **WHEN** el usuario pide recomendaciones
- **THEN** el modelo invoca herramientas y responde solo con sus resultados

#### Scenario: Ollama no disponible
- **GIVEN** Ollama no responde
- **WHEN** el usuario usa el chatbot
- **THEN** el sistema continúa con el recomendador convencional o informa la indisponibilidad

### Requirement: Contexto de conversación
El chatbot MUST conservar el contexto necesario dentro de la conversación.

#### Scenario: Referencia posterior
- **GIVEN** el usuario pidió eventos de una ciudad
- **WHEN** luego pregunta por presupuesto sin repetirla
- **THEN** conserva ciudad y aplica el nuevo criterio

### Requirement: Restricción de acciones
El chatbot MUST NOT realizar compras ni modificar catálogo, inventario o usuario sin autorización explícita.

#### Scenario: Solicitud de compra
- **GIVEN** el usuario pide comprar mediante lenguaje natural
- **WHEN** el chatbot recibe la solicitud
- **THEN** explica que debe continuar por el flujo confirmado de compra y no ejecuta cambios
