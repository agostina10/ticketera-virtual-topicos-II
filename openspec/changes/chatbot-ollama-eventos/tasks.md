# Tasks

## 1. Decisiones y preparacion

- [x] 1.1 Verificar modelo Ollama instalado, recursos, endpoint y configuracion.
- [ ] 1.2 Confirmar consultas publicas sin autenticacion y recomendaciones personalizadas solo para clientes autenticados.
- [x] 1.3 Verificar los campos disponibles de ciudad, categoria, fecha y disponibilidad.
- [ ] 1.4 Definir limites de uso, timeout y politica de privacidad.

## 2. Datos y contratos

- [x] 2.1 Definir contrato del chatbot, preguntas, respuestas y errores.
- [x] 2.2 Fuera del alcance final: incorporar publico destinatario.
- [x] 2.3 No aplica: no se requiere modificar el formulario por publico destinatario.
- [x] 2.4 No aplica: no se requiere clasificar eventos por publico destinatario.
- [x] 2.5 Obtener ciudades y categorias dinamicamente desde Catalogo.
- [x] 2.6 Consultar disponibilidad mediante API de Ventas.
- [ ] 2.7 Implementar adaptador Ollama y proveedor simulado para pruebas.
- [ ] 2.8 Construir contexto minimo y seguro para el modelo.

## 3. Desarrollo del chatbot

- [x] 3.1 Implementar endpoint conversacional en Gateway.
- [x] 3.2 Implementar preguntas guiadas de ciudad, categoria y fecha.
- [x] 3.3 Presentar opciones dinamicas segun las respuestas anteriores.
- [x] 3.4 Mostrar eventos publicados, futuros y con entradas disponibles.
- [x] 3.5 Mostrar afiche, nombre, ubicacion, fecha y disponibilidad.
- [x] 3.6 Incorporar boton Ver evento.
- [x] 3.7 Permitir consultar detalles sin iniciar sesion.
- [x] 3.8 Redirigir al login si el usuario intenta comprar sin sesion, conservando el evento seleccionado.
- [x] 3.9 Redirigir al proceso de compra si el usuario ya esta autenticado.
- [x] 3.10 Incorporar boton Iniciar una nueva conversacion.
- [ ] 3.11 Rechazar compras, devoluciones y acciones administrativas desde el chat.
- [x] 3.12 Implementar mensajes de error y degradacion ante servicios no disponibles.
- [x] 3.13 Mantener la estetica actual de TKT.

## 4. Verificacion y pruebas

- [x] 4.1 Probar el flujo conversacional completo.
- [x] 4.2 Probar ciudades y categorias dinamicas.
- [x] 4.3 Probar filtros combinados de eventos.
- [x] 4.4 Probar eventos sin disponibilidad y sin coincidencias.
- [x] 4.5 Probar acceso publico sin autenticacion.
- [x] 4.6 Probar redireccion al login y retorno al evento seleccionado.
- [x] 4.7 Probar acceso al proceso de compra con sesion iniciada.
- [ ] 4.8 Probar restricciones transaccionales y seguridad.
- [ ] 4.9 Probar privacidad, limites y prompt injection.
- [ ] 4.10 Probar indisponibilidad de Ollama y servicios.
- [ ] 4.11 Ejecutar pruebas de integracion y regresion en bases _test.
- [x] 4.12 Documentar resultados y evidencias.
- [ ] 4.13 Validar OpenSpec y preparar commit y push.
