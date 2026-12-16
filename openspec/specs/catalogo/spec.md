# Catálogo Specification

## Purpose

Define la propiedad, consulta pública y publicación de eventos condicionada a la disponibilidad confirmada del inventario.

## Requirements

### Requirement: Propiedad de los eventos
Catálogo MUST conservar la autorización del propietario y la propiedad del evento al crearlo y publicarlo.

#### Scenario: El propietario crea un evento
- **WHEN** un propietario de eventos autenticado crea un evento
- **THEN** Catálogo lo guarda como borrador perteneciente a ese propietario

#### Scenario: El solicitante no puede administrar el evento
- **WHEN** un solicitante sin el rol requerido o sin la propiedad del evento intenta crearlo o publicarlo
- **THEN** Catálogo rechaza la operación y deja el estado del evento sin cambios

### Requirement: Catálogo de eventos publicados
Catálogo MUST exponer los eventos publicados a los clientes y mantener los borradores fuera del catálogo público.

#### Scenario: El cliente consulta los eventos
- **WHEN** un cliente solicita el catálogo de eventos
- **THEN** Catálogo devuelve únicamente eventos publicados

### Requirement: Consulta interna del estado de publicación
Catálogo MUST ofrecer a los servicios internos una consulta autenticada del estado de publicación de un evento, sin exponerla como ruta pública del Gateway.

#### Scenario: Un cliente autenticado consulta el estado de un evento existente
- **WHEN** un cliente con un JWT válido consulta `GET /interno/eventos/{evento_id}/publicacion`
- **THEN** Catálogo devuelve el identificador del evento y si está publicado

#### Scenario: Se consulta un evento inexistente
- **WHEN** un cliente autenticado consulta el estado de un evento que no existe
- **THEN** Catálogo responde `404` sin consultar otra base de datos

#### Scenario: El solicitante no está autorizado
- **WHEN** la consulta no incluye un JWT válido o el rol no es `cliente`
- **THEN** Catálogo responde `401` o `403` y no devuelve el estado del evento

### Requirement: Publicación confirmada por inventario
Catálogo MUST publicar un borrador únicamente después de que Ventas confirme que el evento tiene inventario de tickets válido y disponible.

#### Scenario: Hay inventario disponible
- **WHEN** el propietario solicita la publicación y Ventas confirma asientos disponibles o capacidad disponible en una zona
- **THEN** Catálogo cambia el estado del evento a publicado

#### Scenario: No hay inventario o Ventas no puede confirmarlo
- **WHEN** el propietario solicita la publicación y Ventas informa que no hay inventario disponible o no responde
- **THEN** Catálogo mantiene el evento como borrador y no lo expone en el catálogo público

### Requirement: Conservar el estado de publicación ante fallos
Catálogo MUST NOT cambiar un evento a publicado cuando falla una confirmación de inventario requerida.

#### Scenario: Falla la confirmación del inventario
- **WHEN** Ventas devuelve un error o agota el tiempo de espera al confirmar el inventario
- **THEN** Catálogo informa el fallo y conserva el evento como borrador

### Requirement: Compensación de borradores de eventos
Catálogo MUST permitir al Gateway eliminar un borrador recién creado que no pudo completar su provisión de inventario, sin afectar eventos publicados.

#### Scenario: Se compensa la creación fallida de un evento
- **WHEN** el Gateway solicita compensar un borrador que no se pudo completar
- **THEN** Catálogo elimina únicamente el borrador y confirma el resultado; si la compensación falla, el evento permanece sin publicar y fuera del catálogo público

### Requirement: Estado de eventos cancelados
Catalogo MUST conservar los eventos cancelados y excluirlos de las consultas publicas, busquedas, recomendaciones y nuevas ventas.

#### Scenario: Consulta del catalogo
- **WHEN** un cliente consulta los eventos disponibles
- **THEN** los eventos cancelados no aparecen en los resultados

#### Scenario: Consulta administrativa
- **WHEN** un administrador consulta los eventos registrados
- **THEN** puede identificar los eventos cancelados

#### Scenario: Publicacion de evento cancelado
- **WHEN** se intenta publicar nuevamente un evento cancelado
- **THEN** el sistema rechaza la operacion

### Requirement: Coordinacion de cancelacion
Catalogo MUST mantener un estado intermedio que impida nuevas ventas mientras se procesa la cancelacion.

#### Scenario: Cancelacion incompleta
- **WHEN** no se confirma el procesamiento de los reintegros
- **THEN** el sistema no informa una cancelacion exitosa y permite recuperar la operacion de forma segura
