# Tasks

## 1. Contratos y base del recomendador

- [x] 1.1 Actualizar contratos OpenSpec de Etapa II para recomendaciones basadas en historial y caché local; verificar que no incluyan Redis, Ollama, formularios de preferencias ni un microservicio adicional.
- [x] 1.2 Definir modelos y funciones puras de normalización, inferencia de categorías y ciudades, elegibilidad y ranking; verificar pruebas unitarias deterministas sin HTTP ni PostgreSQL.
- [x] 1.3 Implementar clientes HTTP del Gateway para catálogo, historial propio y disponibilidad consolidada, sin accesos directos a bases ajenas; verificar solicitudes, JWT cuando corresponda y traducción de 503/504 con dobles HTTP.
- [x] 1.4 Implementar la recomposición de recomendaciones que excluye eventos ya comprados, no publicados, agotados, eliminados o vencidos; verificar la exclusión mediante pruebas unitarias e integración.
- [x] 1.5 Implementar el fallback para clientes sin historial con eventos próximos y disponibles; verificar orden estable por fecha e identificador y respuesta vacía solo si no existen elegibles.

## 2. Caché local en memoria

- [x] 2.1 Implementar una interfaz de caché y una implementación en memoria con biblioteca estándar, bloqueo de concurrencia, TTL por reloj monotónico y capacidad máxima; verificar lecturas/escrituras concurrentes y ausencia de errores de carrera.
- [x] 2.2 Implementar claves versionadas y normalizadas para catálogo y recomendaciones por cliente/límite, sin JWT ni datos sensibles; verificar igualdad para parámetros equivalentes y aislamiento entre clientes.
- [x] 2.3 Cachear el catálogo usado por el recomendador con TTL de 120 segundos y una política de expulsión documentada; verificar hit, miss, vencimiento y límite de capacidad.
- [x] 2.4 Cachear recomendaciones personalizadas durante 60 segundos y consultar historial/disponibilidad al recomponer; verificar que no se reutilicen como fuente de verdad para compras.
- [x] 2.5 Implementar degradación segura ante entrada vencida, contenido inválido o error de caché; verificar que se recompone o devuelve error explícito sin eventos inventados.
- [x] 2.6 Invalidar recomendaciones del cliente después de una compra confirmada por Gateway y el catálogo/recomendaciones locales después de publicar, editar o eliminar eventos por Gateway; verificar cada disparador y conservar TTL/revalidación para cambios externos.
- [x] 2.7 Registrar hit, miss, vencimiento, invalidación y duración sin tokens ni historial completo; verificar los campos de observabilidad con pruebas.

## 3. API e integración con el frontend

- [x] 3.1 Exponer y documentar en Swagger/OpenSpec `GET /recomendaciones/mias` para el rol cliente, con límite validado, respuesta, motivos de recomendación, límites de caché local y errores explícitos de upstream; verificar 200, 401, 403, 503 y 504 según corresponda.
- [x] 3.2 Mantener la revalidación de disponibilidad antes de responder una recomposición y preservar que Ventas confirme atómicamente toda compra; verificar que una recomendación no modifica inventario ni altera idempotencia.
- [x] 3.3 Incorporar la sección «Recomendados para vos» en la página de eventos para clientes autenticados, reutilizando tarjetas, imágenes y enlaces existentes; verificar visualmente que el catálogo normal continúa funcionando.
- [x] 3.4 Mostrar estados no bloqueantes para sesión ausente, cliente sin historial, falta de resultados o fallos temporales; verificar que ninguna de esas condiciones oculte ni rompa el catálogo existente.
## 4. Verificación y preservación de Etapa I

- [x] 4.1 Añadir pruebas unitarias del ranking para categorías/ciudades inferidas, exclusiones, fechas, empates y fallback; verificar resultados deterministas.
- [x] 4.2 Añadir pruebas de integración del Gateway con Catálogo y Ventas para historial, disponibilidad, errores de upstream, caché e invalidaciones; verificar contratos HTTP sin bases de producción.
- [x] 4.3 Ejecutar y registrar pruebas de regresión de catálogo, inventario, compras, concurrencia, idempotencia e historial sobre las bases `_test`; verificar que datos y contratos de Etapa I se preservan.
- [x] 4.4 Actualizar README y bitácora con alcance obligatorio del profesor, decisiones técnicas, política de caché, límites de proceso único, pruebas y mejora futura de chatbot; verificar que no se indiquen instalaciones o servicios no utilizados.
- [x] 4.5 Ajustar recomendaciones para usar exclusivamente compras activas en inferencia, ranking y revalidación cacheada; verificar devolución total, parcial, pendiente y rechazada sin alterar el historial completo de Ventas.

## Workflow follow-up

- No instalar Redis, Docker, Ollama ni dependencias adicionales sin una autorización posterior específica.
- No ejecutar migraciones ni modificar bases de datos para esta Etapa II: las preferencias se infieren del historial existente.
- No archivar el change hasta completar y verificar las 20 tareas, revisar documentación y preservar las regresiones de Etapa I.
- Mantener fuera del alcance chatbot, devoluciones, colas, búsqueda avanzada y Etapa III.
- Mantener como pendiente prioritario de seguridad la asignación de roles privilegiados por registro público basado en dominio de correo; no resolverla en esta change.
