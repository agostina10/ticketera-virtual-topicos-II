# Design

## Context

La Etapa I cuenta con tres microservicios: Gateway,
Catálogo y Ventas. Cada microservicio tiene su propia
base de datos PostgreSQL y se comunica mediante HTTP.

Para esta etapa se incorpora un sistema de recomendaciones
personalizadas y una caché en memoria utilizando Python.
Se utiliza FakeRedis como proveedor principal de cache,
sin instalar un servidor Redis independiente.
InMemoryCache se conserva como alternativa cuando
FakeRedis no se encuentra instalado.

## Goals / Non-Goals

**Objetivos:**

- Generar recomendaciones para clientes autenticados.
- Tener en cuenta las categorías y ciudades de los
  eventos comprados anteriormente.
- Recomendar solamente eventos de las categorías que
  el cliente compró anteriormente.
- Recomendar eventos con entradas disponibles.
- No recomendar eventos que el cliente ya compró
  y conserva con entradas activas.
- No recomendar eventos cuya fecha ya pasó.
- Implementar una caché en memoria para mejorar
  los tiempos de respuesta.
- Mantener la estética actual del sistema.
- Ocultar la sección de recomendaciones cuando no
  haya eventos para recomendar.

**Fuera del alcance:**

- Crear un microservicio exclusivo para recomendaciones.
- Crear una nueva base de datos para las preferencias.
- Solicitar al cliente que complete un formulario
  con sus preferencias.
- Acceder directamente a las bases de datos de otros
  microservicios.
- Realizar compras mediante el sistema de recomendaciones.

## Decisions

- El sistema de recomendaciones se encuentra en el
  Gateway y utiliza la ruta GET /recomendaciones/mias.
  Solamente pueden acceder los clientes autenticados.

- El Gateway consulta mediante HTTP los eventos
  publicados, el historial de compras del cliente
  y la disponibilidad de entradas.

- Las preferencias se obtienen a partir de las compras
  activas del cliente, teniendo en cuenta las categorías
  y ciudades de los eventos.

- Si el cliente compró eventos de distintas categorías,
  se pueden recomendar eventos de esas categorías.

- Si el cliente no tiene compras activas que permitan
  conocer sus preferencias, no recibe recomendaciones.

- No se recomiendan eventos agotados, eventos cuya fecha
  ya pasó ni eventos que el cliente ya compró y conserva
  con entradas activas.

- Si se aprueba una devolución total, el evento puede
  volver a recomendarse siempre que cumpla con los
  demás requisitos.

- Si la devolución es parcial y el cliente todavía
  conserva entradas activas, el evento no se recomienda.

- Las devoluciones pendientes o rechazadas no modifican
  las preferencias ni la exclusión del evento comprado.

- Las preferencias se calculan en memoria, sin necesidad
  de crear nuevas tablas en PostgreSQL.

- La caché se implementa en Python dentro del Gateway,
  con un tiempo de duración, una capacidad máxima y
  mecanismos para controlar el acceso concurrente.

- La caché del catálogo tiene una duración de 120 segundos
  y la caché de recomendaciones de cada cliente tiene
  una duración de 60 segundos.

- No se guarda en caché el historial de compras ni la
  disponibilidad de entradas.

- Las claves de la caché permiten identificar las
  recomendaciones de cada cliente y el límite solicitado.
  No se guardan contraseñas ni tokens JWT.

- Cuando un cliente realiza una compra o se aprueba
  una devolución, se invalida su caché de recomendaciones.

- Cuando se publica, modifica o elimina un evento,
  se invalida la caché del catálogo y de las recomendaciones.

- Antes de mostrar las recomendaciones guardadas en
  caché, se vuelve a verificar la disponibilidad,
  la fecha del evento y las compras activas del cliente.

- Ventas sigue siendo el microservicio encargado de
  verificar la disponibilidad definitiva al realizar
  una compra.

- La sección Recomendados para vos se muestra solamente
  cuando el cliente tiene recomendaciones disponibles.

- Si no hay recomendaciones o el cliente no inició
  sesión, el catálogo sigue funcionando normalmente.

- El chatbot, las devoluciones, la búsqueda avanzada,
  las colas y la seguridad del registro de usuarios
  se documentan en sus respectivos changes de OpenSpec.

- FakeRedis utiliza la interfaz compatible con Redis,
  con almacenamiento local en memoria, vencimiento TTL,
  invalidacion y una capacidad maxima de 200 entradas
  mediante una politica LRU.

- Se mantiene el registro de operaciones de cache
  y la proteccion del acceso concurrente.

## Risks / Trade-offs

- FakeRedis no reemplaza un servidor Redis distribuido
  en un entorno de produccion.

- La caché en memoria no se comparte entre distintas
  instancias del Gateway.

- Si se reinicia el Gateway, se pierde el contenido
  de la caché y se vuelve a generar cuando sea necesario.

- Un evento puede agotarse después de ser recomendado.
  Por eso se vuelve a consultar su disponibilidad y
  Ventas realiza la validación definitiva al comprar.

- Si Catálogo o Ventas no responden, el sistema informa
  el error sin generar recomendaciones incorrectas.

- Los clientes nuevos no reciben recomendaciones hasta
  contar con compras activas que permitan conocer sus
  preferencias.


## Migration Plan

No se necesitan nuevas tablas ni migraciones de
PostgreSQL para el sistema de recomendaciones y caché.

Se utilizan los datos existentes de Catálogo y Ventas.

Las pruebas automatizadas se realizarán en entornos
aislados, sin modificar los datos de las bases reales.

## Open Questions

No hay decisiones pendientes para esta funcionalidad.
Queda pendiente realizar las pruebas finales para
verificar el funcionamiento de las modificaciones.