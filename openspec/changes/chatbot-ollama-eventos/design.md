# Design

## Context

Gateway integra Catalogo, Ventas y recomendaciones mediante HTTP.
Ollama ya se encuentra instalado en el entorno local.
Se verificara el modelo disponible antes de implementar el chatbot.

## Goals / Non-Goals

**Goals:** chatbot sencillo, conversacion guiada, opciones dinamicas,
datos reales, disponibilidad actual, seguridad y manejo de errores.

**Non-Goals:** compras, reservas, devoluciones, administracion,
filtros por precio, entrenamiento de modelos, bases vectoriales
o nuevos microservicios.

## Decisions

- Gateway coordinara el chatbot mediante las APIs existentes.
- Python controlara el flujo conversacional y los filtros.
- Ollama interpretara consultas escritas en lenguaje natural.
- El modelo no tendra acceso directo a PostgreSQL ni credenciales.
- Las ciudades y categorias se obtendran dinamicamente del Catalogo.
- Cada pregunta dependera de las respuestas anteriores.
- Se incorporara el campo publico_destinatario en Catalogo.
- Los valores permitidos seran familia, ninos, adolescentes,
  adultos y sin_especificar.
- Los eventos existentes conservaran sus datos y tendran inicialmente
  el valor sin_especificar hasta su clasificacion verificada.
- El organizador podra seleccionar el publico destinatario.
- No se inferira el publico de un evento sin informacion suficiente.
- La conversacion se mantendra temporalmente durante la sesion.
- No se guardaran conversaciones completas de forma permanente.

## Conversation Flow

1. En que ciudad estas buscando eventos?
2. Que tipo de evento te gustaria disfrutar?
3. Para que publico estas buscando el evento?
4. Cuando te gustaria asistir?
5. Ver eventos coincidentes.

Las opciones se obtendran de los eventos reales y se ajustaran
a los filtros seleccionados anteriormente.

Se permitira seleccionar cualquier ciudad, categoria, publico
o fecha para ampliar la busqueda.

## Results

- Mostrar exclusivamente eventos publicados, futuros y disponibles.
- Consultar la disponibilidad actual mediante Ventas.
- Mostrar afiche, nombre, ciudad, lugar, fecha y disponibilidad.
- Incorporar el boton Ver evento.
- Incorporar el boton Iniciar una nueva conversacion.
- Informar cuando no existan coincidencias.
- Reiniciar la conversacion sin recargar la pagina.
- Mantener los colores y tipografias actuales de TKT.

## Security

- El chatbot sera exclusivamente de consulta.
- No permitira compras, devoluciones ni acciones administrativas.
- La disponibilidad mostrada sera informativa.
- Ventas validara nuevamente la disponibilidad al comprar.
- Aplicar limites de frecuencia, longitud y timeout.
- Sanitizar entradas y contexto enviado a Ollama.
- No exponer credenciales, tokens ni informacion privada.
- Las recomendaciones personalizadas requeriran autenticacion.
- Informar claramente cuando Ollama no este disponible.
- El flujo guiado podra continuar sin Ollama mediante filtros
  estructurados, si esta alternativa se implementa y verifica.

## Risks / Trade-offs

- Evitar respuestas inventadas mediante resultados reales.
- No inferir el publico destinatario cuando no este registrado.
- Utilizar un modelo liviano compatible con el equipo local.
- No garantizar entradas hasta completar la compra.

## Migration Plan

1. Actualizar y validar OpenSpec.
2. Verificar el modelo disponible en Ollama.
3. Realizar respaldo de PostgreSQL.
4. Crear migracion incremental de Catalogo.
5. Actualizar modelos, contratos y formulario del organizador.
6. Clasificar eventos existentes con informacion verificada.
7. Implementar la logica conversacional en Gateway.
8. Integrar Ollama y la interfaz del chatbot.
9. Realizar pruebas funcionales, integracion y seguridad.
10. Ejecutar regresion utilizando bases aisladas de prueba.
11. Documentar los resultados y guardar los cambios en Git.

## Open Questions

- Modelo Ollama disponible y recursos necesarios.
- URL y configuracion del proveedor local.
- Confirmar acceso publico limitado o autenticado al chatbot.
- Verificar la clasificacion de los eventos existentes.
- Confirmar limites operativos y politica de telemetria.
