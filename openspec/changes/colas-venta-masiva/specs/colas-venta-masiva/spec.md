# Spec Delta

## Purpose

Define una cola persistente y consultable para procesar solicitudes de compra masiva por evento sin perder orden ni trazabilidad.

## ADDED Requirements

### Requirement: Encolado persistente por evento
El sistema MUST registrar persistentemente una solicitud de compra encolada cuando la cola esté activa para su evento.

#### Scenario: Evento con cola activa
- **WHEN** un cliente inicia una compra válida para un evento con cola activa
- **THEN** recibe un identificador de solicitud, estado en espera y posición inicial

### Requirement: Orden FIFO por evento
El sistema MUST procesar solicitudes en orden FIFO dentro de cada evento sin imponer orden global entre eventos distintos.

#### Scenario: Dos solicitudes del mismo evento
- **WHEN** dos solicitudes válidas esperan para el mismo evento
- **THEN** la primera admitida se procesa antes que la segunda

### Requirement: Consulta de posición y estado
El sistema MUST permitir al cliente consultar solo el estado y posición de sus propias solicitudes encoladas.

#### Scenario: Consulta propia
- **WHEN** el cliente consulta su solicitud pendiente
- **THEN** recibe estado actual, posición vigente y vencimiento si corresponde

### Requirement: Expiración de solicitudes
El sistema MUST expirar solicitudes no procesadas que excedan el tiempo de espera configurado.

#### Scenario: Solicitud vencida
- **WHEN** una solicitud pendiente supera su vencimiento
- **THEN** pasa a expirada y no se procesa como compra

### Requirement: Idempotencia de admisión
El sistema MUST deduplicar el encolado por cliente y operation_id sin crear posiciones duplicadas.

#### Scenario: Reintento de encolado
- **WHEN** un cliente reintenta la misma solicitud con el mismo operation_id
- **THEN** recibe la solicitud existente y su estado actual