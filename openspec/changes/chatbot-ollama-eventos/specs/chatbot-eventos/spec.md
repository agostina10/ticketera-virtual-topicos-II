# Spec Delta

## Purpose

Permite consultas conversacionales de solo lectura sobre eventos reales usando Ollama y datos obtenidos de los servicios propietarios.

## ADDED Requirements

### Requirement: Consulta conversacional de eventos
El sistema MUST responder consultas en lenguaje natural sobre eventos publicados usando datos actuales y verificables del sistema.

#### Scenario: Consulta por ciudad y categoría
- **WHEN** una persona pregunta por una categoría en una ciudad
- **THEN** recibe eventos publicados coincidentes o una respuesta explícita de ausencia de resultados

### Requirement: Criterios de consulta soportados
El sistema MUST interpretar categorías, ciudades, fechas, horarios, público destinatario, presupuesto y disponibilidad como criterios de búsqueda u orientación.

#### Scenario: Consulta con presupuesto y disponibilidad
- **WHEN** una persona consulta eventos disponibles dentro de un presupuesto
- **THEN** la respuesta identifica los eventos compatibles y aclara que la disponibilidad es informativa

### Requirement: Respuestas ancladas en información real
El sistema MUST distinguir datos obtenidos de los servicios de cualquier orientación generada y no inventar eventos, precios ni disponibilidad.

#### Scenario: Dato no disponible
- **WHEN** los servicios no proveen un dato solicitado
- **THEN** el chatbot informa la limitación sin inventar un valor

### Requirement: Chatbot no transaccional
El chatbot MUST rechazar compras, devoluciones, modificaciones de eventos, cambios de usuarios y acciones administrativas.

#### Scenario: Solicitud de compra
- **WHEN** una persona pide comprar una entrada mediante el chat
- **THEN** el chatbot informa que no puede ejecutar compras y orienta hacia el flujo autorizado

### Requirement: Degradación explícita
El sistema MUST informar una indisponibilidad explícita cuando Ollama o una dependencia de consulta no estén disponibles.

#### Scenario: Ollama no disponible
- **WHEN** el componente de lenguaje natural no responde dentro del límite configurado
- **THEN** el sistema devuelve un error o mensaje temporal sin afirmar una respuesta generada