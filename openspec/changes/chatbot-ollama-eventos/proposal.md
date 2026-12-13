# Proposal

## Why

Incorporar un asistente virtual sencillo que permita a los usuarios encontrar eventos mediante una conversación guiada, utilizando información real del sistema y opciones seleccionables.

## What Changes

- Incorporar un chatbot conversacional guiado integrado con Ollama.
- Obtener dinámicamente las ciudades y categorías de los eventos publicados.
- Realizar preguntas según las respuestas anteriores del usuario.
- Incorporar el público destinatario al modelo de eventos y al formulario del organizador.
- Permitir seleccionar ciudad, categoría, público destinatario y fecha.
- No solicitar presupuesto ni filtrar por precio.
- Incorporar el botón Ver eventos coincidentes.
- Mostrar únicamente eventos publicados, futuros y con entradas disponibles.
- Mostrar afiche, nombre, ubicación, fecha, disponibilidad y acceso al detalle del evento.
- Incorporar el botón Iniciar una nueva conversación.
- Informar cuando no existan eventos coincidentes.
- Limitar el chatbot a operaciones de consulta y orientación.
- Prohibir compras, devoluciones y modificaciones administrativas desde el chatbot.
- Mantener límites de seguridad, privacidad, timeouts y manejo de errores.
- Mantener Gateway como coordinador, utilizando las APIs existentes.

## Capabilities

### New Capabilities

- **chatbot-eventos:** asistente conversacional guiado de solo lectura.

### Modified Capabilities

- **api-gateway:** coordinación del chatbot, seguridad y comunicación con Ollama.
- **catalogo:** filtros dinámicos e incorporación del público destinatario.
- **ventas:** consulta de disponibilidad actual de entradas.
- **event-recommendations:** reutilización opcional de recomendaciones existentes, sin modificar su ranking.

## Impact

Se incorporará una migración incremental en Catálogo para registrar el público destinatario, preservando los eventos existentes.

Se actualizarán el formulario del organizador y la interfaz del chatbot, respetando la estética actual de TKT.

Ollama ya se encuentra instalado en el entorno local. Se verificará el modelo disponible antes de implementar la integración.

Se realizarán pruebas funcionales, de integración, seguridad y regresión utilizando bases de datos aisladas de prueba.

No se instalarán componentes adicionales ni se modificarán bases de datos reales sin autorización previa.
