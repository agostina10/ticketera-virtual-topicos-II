# event-recommendations Specification

## Purpose
Ofrecer recomendaciones personalizadas de eventos disponibles a partir de las compras activas y preferencias del cliente.

## Requirements

### Requirement: Revalidación posterior a devolución
Las recomendaciones MUST revalidar o invalidar resultados afectados después de una devolución aprobada.

#### Scenario: Evento vuelve a tener disponibilidad
- **WHEN** una devolución aprobada libera inventario de un evento
- **THEN** una recomposición posterior puede considerar el evento según su disponibilidad vigente y demás criterios de elegibilidad

### Requirement: Recomendaciones según el historial

El Gateway MUST generar recomendaciones según las
categorías y ciudades de los eventos comprados
anteriormente por el cliente, sin solicitar un
formulario de preferencias.

#### Scenario: Cliente con compras activas
- **GIVEN** el cliente tiene compras activas
- **WHEN** solicita sus recomendaciones
- **THEN** recibe eventos disponibles de las categorías
  que compró anteriormente.

#### Scenario: Cliente con distintas categorías
- **GIVEN** el cliente compró eventos de distintas
  categorías y conserva compras activas
- **WHEN** solicita sus recomendaciones
- **THEN** recibe recomendaciones de esas categorías.

#### Scenario: Cliente sin historial
- **GIVEN** el cliente no tiene compras activas
  que permitan conocer sus preferencias
- **WHEN** solicita sus recomendaciones
- **THEN** no recibe recomendaciones.

### Requirement: Eventos que se pueden recomendar

El Gateway MUST excluir los eventos agotados,
eliminados, no publicados, cuya fecha ya pasó
o que el cliente ya compró y conserva con
entradas activas.

#### Scenario: Evento agotado o comprado
- **WHEN** se generan las recomendaciones
- **THEN** no se muestran eventos agotados ni eventos
  que el cliente conserva con entradas activas.

#### Scenario: Evento cuya fecha ya pasó
- **WHEN** se generan las recomendaciones
- **THEN** no se muestran eventos cuya fecha ya pasó.

#### Scenario: Recomendaciones guardadas en caché
- **GIVEN** existen recomendaciones guardadas en caché
- **WHEN** el cliente solicita sus recomendaciones
- **THEN** se verifican las compras activas, la fecha
  del evento y la disponibilidad de entradas.

#### Scenario: Devolución total aprobada
- **GIVEN** todas las entradas compradas por el cliente
  para un evento fueron devueltas
- **WHEN** se generan las recomendaciones
- **THEN** el evento puede volver a recomendarse
  si cumple con los demás requisitos.
  Las compras devueltas no se utilizan para
  obtener las preferencias del cliente.

#### Scenario: Devolución parcial, pendiente o rechazada
- **GIVEN** el cliente conserva al menos una entrada
  activa para un evento
- **WHEN** se generan las recomendaciones
- **THEN** ese evento no se recomienda.

### Requirement: Visualización de recomendaciones

El catálogo MUST mostrar la sección Recomendados
para vos solamente cuando existan recomendaciones.

#### Scenario: Cliente con recomendaciones
- **WHEN** existen eventos para recomendar
- **THEN** se muestra la sección Recomendados para vos.

#### Scenario: Cliente sin recomendaciones
- **WHEN** no existen eventos para recomendar
- **THEN** se oculta la sección de recomendaciones
  y el catálogo continúa funcionando normalmente.

### Requirement: Comunicación entre microservicios

El Gateway MUST consultar Catálogo y Ventas mediante
HTTP y MUST NOT acceder directamente a sus bases
de datos.

#### Scenario: Servicios disponibles
- **WHEN** se generan las recomendaciones
- **THEN** se consultan los eventos publicados,
  el historial de compras del cliente y la
  disponibilidad de entradas.

#### Scenario: Servicio no disponible
- **WHEN** Catálogo o Ventas no responden
- **THEN** se informa el error sin generar
  recomendaciones incorrectas.
