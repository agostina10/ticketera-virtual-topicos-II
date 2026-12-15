# Proposal

## Why

Incorporar un sistema de recomendaciones personalizadas
y una caché en memoria para mejorar la búsqueda de
eventos y los tiempos de respuesta del sistema, sin
modificar las funcionalidades de la Etapa I.

## What Changes

- Implementar el sistema de recomendaciones dentro
  del API Gateway.

- Consultar Catálogo y Ventas mediante HTTP, sin
  acceder directamente a sus bases de datos.

- Obtener las preferencias del cliente a partir
  de su historial de compras activas.

- Tener en cuenta las categorías y ciudades de los
  eventos comprados anteriormente.

- Recomendar solamente eventos de las categorías
  que el cliente compró anteriormente.

- No generar recomendaciones para clientes que
  no tengan compras activas que permitan conocer
  sus preferencias.

- No recomendar eventos agotados, eliminados,
  no publicados o cuya fecha ya pasó.

- No recomendar eventos que el cliente ya compró
  y conserva con entradas activas.

- Permitir que un evento vuelva a actualizarse 
  después de una devolución total aprobada,
  siempre que cumpla con los demás requisitos.

- Verificar la disponibilidad de entradas antes
  de mostrar las recomendaciones.

- Mostrar la sección Recomendados para vos
  solamente cuando existan recomendaciones.

- Mantener las tarjetas, los enlaces y la estética
  actual del catálogo.

- Implementar una caché en memoria utilizando Python.

- Establecer una duración de 120 segundos para
  la caché del catálogo y de 60 segundos para
  la caché de recomendaciones.

- Establecer una capacidad máxima de almacenamiento
  y controlar el acceso concurrente a la caché.

- Invalidar la caché del cliente después de una
  compra confirmada o una devolución aprobada.

- Invalidar la caché del catálogo y las recomendaciones
  cuando se publica, modifica o elimina un evento
  mediante el Gateway.

- Registrar los accesos, vencimientos y tiempos
  de cálculo de la caché.

## Capabilities

### New Capabilities

- `event-recommendations`: recomendaciones
  personalizadas según el historial de compras
  y la disponibilidad de entradas.

- `recommendation-cache`: caché en memoria con
  tiempo de duración, capacidad máxima e invalidación.

### Modified Capabilities

- `api-gateway`: incorporar la consulta de
  recomendaciones para clientes autenticados
  y la invalidación de la caché.

## Impact

Se contemplan los siguientes requisitos:

- recomendaciones personalizadas según
  el historial y las preferencias del cliente.

- definir qué información se guarda en caché,
  dónde se almacena, cuánto tiempo permanece
  y cuándo se invalida.

Se utilizan los microservicios y las bases de datos
existentes, sin necesidad de crear nuevas tablas,
migraciones o servicios para esta funcionalidad.

Se mantienen las funcionalidades de la Etapa I,
incluyendo la concurrencia y la idempotencia
en las compras.

El chatbot se documenta en otro change de OpenSpec.