# Design

## Context

La Etapa I ya dispone de un Gateway autenticado, Catálogo de eventos publicados y Ventas con disponibilidad e historial privado de compras. Cada microservicio conserva su propia base PostgreSQL y se comunica por HTTP. No hay cliente Redis, Redis ni Ollama entre las tecnologías disponibles, y no se los incorporará en esta etapa.

## Goals / Non-Goals

**Goals:**
- Generar recomendaciones personalizadas dentro del Gateway para clientes autenticados.
- Inferir preferencias de categorías, ciudades y características observables a partir del historial de compras, sin formulario manual ni nueva persistencia.
- Consultar Catálogo y Ventas por HTTP y revalidar disponibilidad antes de devolver resultados recompuestos.
- Implementar caché local en memoria, con TTL, capacidad máxima, invalidación y seguridad frente a concurrencia.
- Mostrar «Recomendados para vos» en el frontend conservando la estética y los enlaces actuales.

**Non-Goals:**
- Crear un microservicio, puerto, base de datos o migración exclusivos de recomendaciones.
- Acceder directamente a las bases de Catálogo o Ventas desde Gateway.
- Persistir preferencias manuales, agregar una pantalla de preferencias o pedir criterios al cliente mediante formulario.
- Usar la caché como fuente de verdad para disponibilidad o autorización de compra.
- Instalar Redis, Docker, Ollama, clientes externos o cualquier dependencia nueva.
- Implementar chatbot, Tool Calling, compras conversacionales, devoluciones, colas, búsqueda avanzada o funcionalidades de la Etapa III.

## Decisions

- El Gateway compone `GET /recomendaciones/mias`, protegido para el rol `cliente`; conserva las rutas públicas existentes y traduce fallos de Catálogo o Ventas a 503/504 explícitos.
- Para recomponer, Gateway obtiene por HTTP el catálogo publicado, el historial propio del cliente y la disponibilidad consolidada. Catálogo sigue siendo dueño de eventos y Ventas de compras/disponibilidad.
- El ranking, la inferencia de preferencias y la revalidación de resultados cacheados usan la misma semántica: solo compras con `activa=true` excluyen un evento y aportan preferencias. Una devolución total aprobada deja todas sus entradas inactivas y vuelve elegible el evento; una devolución parcial conserva la exclusión mientras exista alguna entrada activa; devoluciones pendientes o rechazadas mantienen las entradas activas. El historial completo se conserva en Ventas.
- No se modifica PostgreSQL: las preferencias se derivan en memoria a partir de las compras consultadas. Esto evita una migración y conserva todos los datos de Etapa I.
- La caché se implementa como una interfaz interna y una implementación en memoria del proceso Gateway, usando biblioteca estándar, bloqueo de exclusión mutua, reloj monotónico para TTL y límite máximo de entradas con expulsión determinista de la menos recientemente usada o más antigua documentada por la implementación.
- Se cachea el catálogo publicado usado por el recomendador con TTL de 120 segundos y los resultados de recomendaciones por cliente con TTL de 60 segundos. Historial y disponibilidad no se cachean: se consultan al recomponer para minimizar recomendaciones obsoletas.
- Las claves incluyen un prefijo de versión, tipo de dato y parámetros relevantes: la clave de recomendación incluye cliente y límite normalizado. Las entradas no incluyen JWT ni datos sensibles.
- Gateway invalida la caché del cliente después de una compra confirmada gestionada por su ruta y vacía el catálogo/recomendaciones locales cuando publica, edita o elimina eventos mediante sus propias rutas. Como no hay eventos distribuidos entre procesos, TTL y revalidación de disponibilidad cubren cambios originados fuera del Gateway o en otra instancia.
- La caché es una optimización: ante entrada vencida, error, corrupción, capacidad alcanzada o fallo interno, Gateway recompone el resultado sin devolver éxito ficticio. Ventas mantiene la validación atómica definitiva al comprar.
- El frontend solo solicita recomendaciones si existe sesión de cliente; muestra tarjetas compatibles, estado vacío o error no bloqueante y no interfiere con la carga habitual del catálogo.
- La asignación de roles `administrador` y `event_owner` mediante registro público basado solo en dominio de correo queda registrada como pendiente prioritario de seguridad y fuera del alcance de esta corrección.

## Risks / Trade-offs

- Caché por proceso no se comparte entre varias instancias → se documenta esta limitación; una caché distribuida podrá evaluarse en una change futura sin cambiar el contrato del recomendador.
- Un evento puede agotarse luego de ser recomendado → se revalida disponibilidad al recomponer y Ventas conserva la confirmación transaccional definitiva al comprar.
- Cambios externos a Gateway no disparan invalidación inmediata → TTL corto del catálogo y resultados, más revalidación, reducen la ventana de obsolescencia.
- Catálogo o Ventas lentos/no disponibles → se respetan timeouts actuales y se devuelve 503/504 sin inventar recomendaciones.
- El historial no aporta preferencias explícitas de fecha, horario, público destinatario o presupuesto → esos criterios se reservan para una mejora futura, incluido un chatbot que reutilice este motor.
- La elevación pública por dominio de correo puede permitir privilegios no autorizados → debe reemplazarse en una change prioritaria por aprovisionamiento administrativo y/o verificación de identidad; no se modifica aquí.

## Migration Plan

No requiere migración de bases ni cambios de datos. La implementación será aditiva en Gateway y frontend, reutilizando rutas y datos existentes. Las pruebas usarán exclusivamente las bases aisladas configuradas para `ticketera_gateway_test`, `ticketera_catalogo_test` y `ticketera_ventas_test`.

## Open Questions

- Ninguna decisión pendiente bloquea la implementación: el tamaño exacto de la caché y la política concreta de expulsión se definirán como constantes configurables documentadas, manteniendo el requisito de capacidad acotada y comportamiento determinista.
