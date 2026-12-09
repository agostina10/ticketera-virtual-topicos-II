# Spec Delta

## ADDED Requirements

### Requirement: Notificación de cambios de cola
El Gateway MUST notificar al cliente autenticado los cambios de estado de su solicitud mediante un canal de servidor a cliente y mantener consulta HTTP como respaldo.

#### Scenario: Cliente conectado
- **WHEN** cambia el estado o posición de una solicitud del cliente
- **THEN** el cliente recibe una notificación sin exponer solicitudes ajenas

#### Scenario: Cliente desconectado
- **WHEN** el cliente no tiene un canal activo
- **THEN** puede recuperar el estado vigente mediante la consulta autenticada

### Requirement: Backpressure explícito
El Gateway MUST rechazar nuevas solicitudes cuando la cola del evento alcance el límite configurado.

#### Scenario: Capacidad de cola agotada
- **WHEN** una cola activa alcanza su máximo pendiente
- **THEN** el Gateway devuelve un rechazo explícito sin registrar una solicitud adicional