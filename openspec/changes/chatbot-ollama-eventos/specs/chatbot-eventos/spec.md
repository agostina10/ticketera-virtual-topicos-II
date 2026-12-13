# Spec Delta

## Purpose

Permitir que los usuarios encuentren eventos reales de TKT mediante una conversacion guiada, sencilla y de solo lectura.

## ADDED Requirements

### Requirement: Conversacion guiada
El chatbot MUST realizar preguntas progresivas para conocer las preferencias del usuario.

Las preguntas MUST contemplar ciudad, categoria, publico destinatario y fecha.

#### Scenario: Inicio de conversacion
- **WHEN** el usuario inicia una conversacion
- **THEN** el chatbot pregunta en que ciudad desea buscar eventos y presenta las ciudades disponibles.

#### Scenario: Seleccion de categoria
- **WHEN** el usuario selecciona una ciudad
- **THEN** el chatbot presenta las categorias existentes en los eventos publicados de esa ciudad.

#### Scenario: Seleccion de publico y fecha
- **WHEN** el usuario selecciona una categoria
- **THEN** el chatbot consulta el publico destinatario y la fecha de preferencia.

### Requirement: Opciones dinamicas
El chatbot MUST obtener las opciones de ciudades y categorias mediante el Catalogo y MUST NOT presentar opciones inexistentes en los eventos publicados.

#### Scenario: Opciones disponibles
- **WHEN** el usuario debe seleccionar una ciudad o categoria
- **THEN** el chatbot presenta opciones obtenidas de los datos actuales del Catalogo.

### Requirement: Resultados reales y disponibles
El chatbot MUST mostrar exclusivamente eventos publicados, futuros y con entradas disponibles que coincidan con los criterios seleccionados.

#### Scenario: Mostrar eventos coincidentes
- **WHEN** el usuario selecciona Ver eventos coincidentes
- **THEN** el chatbot muestra los eventos que cumplen los criterios y tienen disponibilidad positiva.

#### Scenario: Sin eventos coincidentes
- **WHEN** no existen eventos que cumplan los criterios y tengan entradas disponibles
- **THEN** el chatbot informa que no se encontraron eventos y permite iniciar una nueva conversacion.

#### Scenario: Nueva conversacion
- **WHEN** el usuario selecciona Iniciar una nueva conversacion
- **THEN** el chatbot limpia los criterios anteriores y comienza nuevamente.

### Requirement: Informacion verificable y chatbot no transaccional
El chatbot MUST utilizar informacion obtenida de los servicios propietarios y MUST NOT inventar eventos, precios ni disponibilidad.

El chatbot MUST rechazar compras, devoluciones, modificaciones de eventos y acciones administrativas.

#### Scenario: Solicitud de compra
- **WHEN** el usuario solicita comprar entradas mediante el chat
- **THEN** el chatbot informa que debe utilizar el flujo autorizado de compra.

#### Scenario: Disponibilidad informativa
- **WHEN** el chatbot muestra la disponibilidad de un evento
- **THEN** aclara que la cantidad es informativa y puede cambiar antes de realizar la compra.

### Requirement: Degradacion explicita
El sistema MUST informar cuando Ollama o algun servicio necesario no este disponible.

#### Scenario: Ollama no disponible
- **WHEN** Ollama no responde dentro del tiempo configurado
- **THEN** el chatbot informa que el asistente no esta disponible sin inventar respuestas ni resultados.

#### Scenario: Servicio de consulta no disponible
- **WHEN** Catalogo o Ventas no responden
- **THEN** el chatbot informa que no puede completar la busqueda.
