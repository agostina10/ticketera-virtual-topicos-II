# Proposal

## Why

Las verificaciones manuales identificaron fallas de registro, permisos y filtros, además de necesidades de compra múltiple y precios por ubicación. La Etapa I debe completar esos flujos sin reemplazar los microservicios, alterar compras existentes ni modificar las bases actuales sin autorización.

## What Changes

- Corregir el registro y sus errores visibles, conservar el rechazo de credenciales incorrectas y aplicar autorización real por rol en frontend y backend.
- Completar la gestión de eventos por organizadores y administradores, con límites de propiedad y controles de permisos.
- Unificar el filtrado de categorías equivalentes sin cambiar las etiquetas originales de los afiches.
- Conservar los 15 eventos de demostración existentes e incorporar 20 eventos nuevos con los datos exactos de sus afiches, imágenes completas, precios y modalidades solicitadas.
- Implementar selección numerada por filas y compra de múltiples entradas o cantidades de acceso general, con precios autoritativos, disponibilidad persistida, transacciones atómicas e idempotencia.
- Completar confirmación e historial privado con importes y detalles de cada compra.
- Preparar un único comando PowerShell para iniciar y verificar Gateway, Catálogo, Ventas y frontend usando únicamente `.env.test`.
- Actualizar documentación y pruebas, incluidas instrucciones seguras para las pruebas heredadas del monolito.
- Preparar migraciones y seed idempotente; no ejecutarlos en bases actuales sin autorización expresa.
- No iniciar la Etapa II ni instalar Docker, Redis u Ollama.

## Capabilities

### New Capabilities

- `password-recovery`: solicitud segura y restablecimiento con tokens temporales y de un solo uso.
- `dynamic-event-catalog`: catálogo público con datos reales, filtros, detalle y contador dinámico.
- `purchase-history`: consulta de compras realizadas por el usuario autenticado.
- `test-event-seed`: carga reproducible e idempotente de los 35 eventos de demostración y su inventario.

### Modified Capabilities

- `autenticacion`: registro y errores legibles, validaciones, sesión y comportamiento de navegación según rol.
- `api-gateway`: autorización efectiva, respuestas de error utilizables y coordinación de eventos y compras.
- `catalogo`: metadatos de eventos, filtros coherentes y gestión delimitada por propiedad/rol.
- `gestion-eventos`: creación, administración y publicación propia para organizadores y global para administradores.
- `compra tickets`: selección de múltiples entradas, resumen de importes y acceso general por cantidad.
- `ventas`: precios persistidos, inventario por fila/zona, compra atómica multi-entrada e idempotencia por operación.

## Impact

Se modificarán las APIs y modelos de Gateway, Catálogo y Ventas, las migraciones, el seed, los mockups, las pruebas y la documentación. Se reutilizarán PostgreSQL, JWT, las transacciones y la idempotencia existentes. Las pruebas nuevas utilizarán exclusivamente bases aisladas; las migraciones y el seed sobre bases actuales quedan sujetos a autorización.
