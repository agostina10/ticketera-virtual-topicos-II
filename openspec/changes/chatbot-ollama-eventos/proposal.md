# Proposal

## Why

La recomendación actual no ofrece una interfaz conversacional y Etapa II dejó explícitamente fuera Ollama y chatbot. Se requiere una capacidad posterior para responder consultas de lenguaje natural sobre eventos usando información real, sin convertir el chat en un canal transaccional.

## What Changes

- Incorporar un chatbot integrado a la arquitectura existente y respaldado por Ollama.
- Resolver consultas sobre categorías, ciudades, fechas, horarios, público destinatario, presupuesto y disponibilidad usando Catálogo, Ventas y, cuando corresponda, el recomendador existente mediante APIs.
- Limitar el chatbot a consulta y orientación: no podrá comprar, solicitar o aprobar devoluciones, modificar usuarios ni eventos, ni ejecutar acciones administrativas.
- Definir límites de seguridad, privacidad, timeouts, degradación ante Ollama no disponible y trazabilidad sin guardar contenido sensible innecesario.
- Mantener Gateway como coordinador y prohibir accesos directos del chatbot a bases de datos de otros servicios.

## Capabilities

### New Capabilities

- **chatbot-eventos:** consultas conversacionales de solo lectura sobre la oferta real de eventos.

### Modified Capabilities

- **api-gateway:** endpoint protegido, límites y composición segura de contexto para el chatbot.
- **catalogo:** consulta estructurada de eventos publicados para responder filtros conversacionales.
- **ventas:** consulta de disponibilidad actual como dato informativo no autorizador.
- **event-recommendations:** reutilización opcional de recomendaciones existentes para clientes autenticados, sin cambiar su ranking.

## Impact

La implementación futura requerirá disponer y configurar Ollama en el entorno autorizado, integrar un endpoint de solo lectura y agregar pruebas de seguridad y degradación. Este change no instala Ollama, no incorpora dependencias ni modifica código o bases de datos.