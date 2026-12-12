# Proposal

## Why

La Etapa II debe incorporar recomendaciones personalizadas y una estrategia de caché sin alterar el Core de la Etapa I. El historial de compras, el catálogo publicado y la disponibilidad ya existentes permiten mejorar el descubrimiento de eventos y los tiempos de respuesta sin introducir infraestructura adicional.

## What Changes

- Implementar el motor de recomendaciones dentro del API Gateway, reutilizando HTTP hacia Catálogo y Ventas y sin acceso directo a sus bases PostgreSQL.
- Generar recomendaciones para clientes autenticados a partir de sus compras activas: categorías, ciudades y características observables de los eventos con entradas vigentes, conservando el historial completo de Ventas.
- Excluir eventos con al menos una compra activa del cliente, no publicados, agotados, eliminados o vencidos; una devolución total aprobada vuelve elegible el evento y una devolución parcial, pendiente o rechazada conserva la exclusión.
- Revalidar disponibilidad contra Ventas cada vez que se recomponga un resultado, sin convertir la caché en una fuente de verdad para compras.
- Incorporar una sección frontend «Recomendados para vos» con las tarjetas y enlaces existentes, sin agregar una pantalla ni un formulario manual de preferencias.
- Incorporar una caché local en memoria, acotada y protegida para concurrencia, construida con la biblioteca estándar de Python.
- Definir claves, capacidad, TTL, invalidación y degradación segura para el catálogo usado por el recomendador y para resultados personalizados.
- Invalidar resultados pertinentes tras compras confirmadas que pasan por Gateway y ante cambios de eventos realizados por Gateway; conservar TTL y revalidación como protección ante cambios originados fuera de ese proceso.
- Registrar de forma segura hit, miss, vencimiento y duración de cálculo.

## Capabilities

### New Capabilities

- `event-recommendations`: recomendaciones personalizadas desde historial de compras, catálogo publicado y disponibilidad vigente.
- `recommendation-cache`: caché local en memoria con TTL, capacidad acotada, invalidación y degradación segura.

### Modified Capabilities

- `api-gateway`: ruta autenticada de recomendaciones, composición con servicios propietarios e invalidación posterior a compras o cambios de eventos canalizados por Gateway.

## Impact

**Requerimientos del profesor cubiertos:** RF08 exige recomendaciones personalizadas según historial y preferencias del cliente; RT04 exige definir qué se cachea, dónde, su TTL y su invalidación. En esta etapa las preferencias se infieren automáticamente del historial, por decisión técnica aprobada, sin persistencia ni formulario adicional.

El Gateway, Catálogo, Ventas, PostgreSQL, HTTPX, FastAPI, HTML/CSS/JavaScript y pytest ya disponibles son suficientes; no se agregan dependencias, servicios, migraciones ni bases de datos. El chatbot y Ollama quedan fuera de esta change para una mejora futura: podrá reutilizar el motor de recomendaciones y consultar criterios de categoría, ciudad, fecha, horario, público destinatario y presupuesto. Se preservan los contratos, datos, concurrencia e idempotencia de la Etapa I.
