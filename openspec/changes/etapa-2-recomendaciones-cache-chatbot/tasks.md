# Tasks

## 1. Microservicio de recomendaciones

- [ ] 1.1 Crear estructura FastAPI independiente y verificar arranque en un puerto dedicado.
- [ ] 1.2 Implementar clientes HTTP hacia Catálogo y Ventas; verificar que no accedan directamente a sus bases.
- [ ] 1.3 Implementar filtros por ciudad, categoría, presupuesto, fecha y preferencias.
- [ ] 1.4 Consultar disponibilidad real al evaluar recomendaciones; verificar exclusión de agotados.
- [ ] 1.5 Exponer rutas mediante Gateway; verificar autenticación y errores de upstream.
- [ ] 1.6 Añadir pruebas unitarias e integración del ranking; verificar orden y coincidencias.

## 2. Caché Redis

- [ ] 2.1 Añadir cliente Redis detrás de una interfaz opcional; verificar que el servicio arranque sin Redis.
- [ ] 2.2 Normalizar parámetros y generar claves versionadas; verificar parámetros equivalentes reutilizan clave.
- [ ] 2.3 Implementar TTL y expiración; verificar cache hit, miss y reemplazo vencido.
- [ ] 2.4 Implementar invalidación ante publicación, actualización o cambio de inventario.
- [ ] 2.5 Medir duración hit y miss; verificar métricas comparables.
- [ ] 2.6 Probar Redis caído o lento; verificar continuidad sin caché y sin fallos falsos.
- [ ] 2.7 Documentar Redis como requisito manual; no instalar ni iniciar servicios en esta etapa.

## 3. Chatbot Ollama

- [ ] 3.1 Crear interfaz conversacional integrada visualmente; verificar interacción y contexto.
- [ ] 3.2 Definir herramientas para catálogo, categoría, ciudad, presupuesto y disponibilidad.
- [ ] 3.3 Implementar Tool Calling y validar resultados; verificar que no se inventen eventos.
- [ ] 3.4 Mantener contexto corto de conversación; verificar referencia a criterios anteriores.
- [ ] 3.5 Agregar enlaces a detalles reales; verificar que apuntan a eventos existentes.
- [ ] 3.6 Agregar fallback convencional ante ausencia de Ollama; verificar continuidad.
- [ ] 3.7 Impedir compras y modificaciones por lenguaje natural; verificar respuesta informativa sin escritura.
- [ ] 3.8 Documentar modelo compatible, Ollama y comandos manuales; no instalarlos ni descargarlos.

## 4. Integración y pruebas

- [ ] 4.1 Añadir pruebas de recomendaciones por ciudad, categoría y presupuesto.
- [ ] 4.2 Añadir pruebas de fechas, preferencias y disponibilidad.
- [ ] 4.3 Añadir pruebas de cache hit, miss, TTL e invalidación.
- [ ] 4.4 Añadir pruebas de Redis caído y continuidad.
- [ ] 4.5 Añadir pruebas de chatbot con Tool Calling real o doble HTTP.
- [ ] 4.6 Añadir pruebas de fallo de Ollama y ausencia de resultados.
- [ ] 4.7 Ejecutar pruebas aisladas y documentar resultados sin modificar bases existentes.

## Workflow follow-up

- No instalar Docker, Redis ni Ollama sin autorización posterior específica.
- No archivar hasta verificar las pruebas y documentar requisitos manuales.
- Mantener fuera del alcance devoluciones, colas y Etapa III.
