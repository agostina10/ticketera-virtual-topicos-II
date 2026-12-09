# Tasks

## 1. Decisiones previas

- [ ] 1.1 Aprobar modelo Ollama, endpoint, recursos, despliegue y política de retención de conversaciones.
- [ ] 1.2 Aprobar acceso público limitado y recomendaciones personalizadas solo para clientes autenticados.
- [ ] 1.3 Revisar campos disponibles de categoría, ciudad, fechas, horarios, público y presupuesto.

## 2. Contratos y composición segura

- [ ] 2.1 Definir contrato del chat, respuestas estructuradas, errores y límites de uso.
- [ ] 2.2 Implementar adaptador Ollama con timeout, límites y proveedor simulado para pruebas.
- [ ] 2.3 Implementar consultas HTTP de solo lectura a Catálogo, Ventas y recomendador cuando corresponda.
- [ ] 2.4 Construir contexto mínimo, sanitizado y sin secretos ni historial completo.

## 3. Experiencia y seguridad

- [ ] 3.1 Implementar endpoint y UI conversacional dentro de la arquitectura existente.
- [ ] 3.2 Rechazar compras, devoluciones, modificaciones y toda acción administrativa por chat.
- [ ] 3.3 Mostrar disponibilidad informativa y redirigir acciones al flujo autorizado.
- [ ] 3.4 Implementar límites de frecuencia, tamaño y mensajes de degradación.

## 4. Verificación

- [ ] 4.1 Probar consultas por categoría, ciudad, fecha, horario, público, presupuesto y disponibilidad.
- [ ] 4.2 Probar que no se inventen eventos, precios o cantidades ante datos ausentes.
- [ ] 4.3 Probar autorización, privacidad de contexto, límites e intentos de prompt injection transaccional.
- [ ] 4.4 Probar indisponibilidad de Ollama y de servicios upstream sin respuestas ficticias.
- [ ] 4.5 Ejecutar regresión de catálogo, disponibilidad y recomendaciones en bases `_test`.