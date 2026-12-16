# Proposal

## Why

El catálogo y las recomendaciones hoy solo conocen si un evento está disponible, por lo que no pueden comunicar la urgencia real de la compra ni distinguir el agotamiento reciente. Ventas ya es la fuente de verdad del inventario; exponer cantidades consolidadas permite mostrar un indicador fiable sin cambiar el esquema de datos.

## What Changes

- Extender la respuesta batch de disponibilidad de Ventas con la cantidad vendible consolidada por evento, sin eliminar el mapa booleano existente.
- Propagar cantidades actualizadas desde Ventas hacia el catálogo y las recomendaciones compuestas por Gateway.
- Revalidar las cantidades en cada respuesta de recomendaciones, incluso en aciertos de caché, y excluir eventos agotados.
- Mostrar en la tarjeta compartida del frontend un badge de disponibilidad según umbrales definidos, sin mostrar números si la cantidad es desconocida o inválida.

## Capabilities

### New Capabilities
- `indicadores-disponibilidad`: Presentación consistente de disponibilidad cuantitativa y de estados de agotamiento en las tarjetas de eventos.

### Modified Capabilities
- `ventas`: La consulta batch de disponibilidad debe informar cantidades vendibles consolidadas y conservar compatibilidad booleana.
- `api-gateway`: Las respuestas compuestas de eventos y recomendaciones deben propagar cantidades actuales de disponibilidad sin ocultar fallos de Ventas.

## Impact

- Servicios afectados: `backend/ventas`, `backend/gateway` y la caché local de recomendaciones.
- Contrato interno ampliado: `GET /eventos/disponibilidad?ids=...` agrega `entradas_disponibles` al mapa `disponibilidad` ya existente.
- Frontend afectado: renderer compartido de tarjetas y estilos de badges en `mockups/`.
- No hay migraciones PostgreSQL, dependencias nuevas, commits ni cambios incompatibles del campo booleano actual.