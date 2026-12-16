# colas-venta-masiva Specification

## Purpose

Define una cola persistente y consultable que entrega turnos de compra por evento sin perder orden ni trazabilidad.

## Requirements

### Requirement: Encolado persistente por evento
El sistema MUST registrar persistentemente una solicitud y entregar turnos cuando la cola esté activa para su evento.

#### Scenario: Evento con cola activa
- **WHEN** un cliente inicia una compra válida para un evento con cola activa
- **THEN** recibe un identificador de solicitud y, según el cupo simultáneo, estado habilitado o estado en espera con posición inicial

### Requirement: Orden FIFO por evento
El sistema MUST habilitar turnos en orden FIFO dentro de cada evento sin imponer orden global entre eventos distintos.

#### Scenario: Dos solicitudes del mismo evento
- **WHEN** dos solicitudes válidas esperan para el mismo evento
- **THEN** la primera admitida se procesa antes que la segunda

### Requirement: Consulta de posición y estado
El sistema MUST permitir al cliente consultar solo el estado y posición de sus propias solicitudes encoladas.

#### Scenario: Consulta propia
- **WHEN** el cliente consulta su solicitud pendiente
- **THEN** recibe estado actual, posición vigente y vencimiento si corresponde

### Requirement: Expiración y liberación de turnos
El sistema MUST expirar un turno no utilizado que exceda el plazo configurado y promover la siguiente solicitud elegible.

#### Scenario: Solicitud vencida
- **WHEN** un turno habilitado supera su vencimiento
- **THEN** pasa a vencido, no puede comprar y libera el cupo para la siguiente solicitud

### Requirement: Idempotencia de admisión
El sistema MUST deduplicar el encolado por cliente y operation_id sin crear posiciones duplicadas.

#### Scenario: Reintento de encolado
- **WHEN** un cliente reintenta la misma solicitud con el mismo operation_id
- **THEN** recibe la solicitud existente y su estado actual
