# Proposal

## Why

La Etapa I debe quedar integrada con datos reales antes de agregar personalización. Esta change prepara e implementará recomendaciones, caché Redis y chatbot local sin mezclar responsabilidades ni permitir que una caché decida una compra.

## What Changes

- Incorporar un microservicio independiente de recomendaciones basado en Python y FastAPI.
- Consultar Catálogo y Ventas únicamente mediante sus APIs públicas o internas autorizadas.
- Recomendar eventos considerando ciudad, categoría, preferencias, presupuesto, fecha y disponibilidad.
- Incorporar Redis opcional para caché temporal de recomendaciones con TTL, claves deterministas e invalidación.
- Mantener continuidad del servicio ante fallos de Redis.
- Medir respuestas con hit y miss de caché.
- Incorporar chatbot con Ollama y Tool Calling para búsquedas conversacionales.
- Mantener el modo convencional de recomendaciones si Ollama no está disponible.
- Impedir que el chatbot invente datos o confirme compras sin autorización.

## Capabilities

### New Capabilities

- `event-recommendations`: generación de recomendaciones integradas con el catálogo real.
- `recommendation-cache`: caché Redis con TTL, claves deterministas, invalidación y degradación segura.
- `ticketera-chatbot`: chatbot local con contexto y Tool Calling sobre las APIs existentes.

### Modified Capabilities

- `api-gateway`: rutas de recomendaciones y conversación hacia el microservicio sin exponer bases externas.
- `catalogo`: datos consultables necesarios para recomendar eventos publicados.
- `ventas`: disponibilidad consultable sin que la caché sea fuente definitiva de compra.

## Impact

Se incorporará un servicio FastAPI separado y dependencias nuevas solo al implementarlo. Redis y Ollama quedarán documentados para instalación manual y no se instalarán en esta fase. El Gateway delegará recomendaciones y chatbot sin compartir conexiones directas a Catálogo o Ventas.
