## ADDED Requirements

### Requirement: Eliminacion segura de eventos
El sistema MUST permitir al organizador eliminar solamente sus propios eventos sin compras historicas asociadas. El administrador MUST poder eliminar cualquier evento sin compras asociadas.

#### Scenario: Organizador elimina un evento propio
- **WHEN** el organizador solicita eliminar un evento propio sin compras
- **THEN** el sistema elimina el evento y su inventario de forma segura

#### Scenario: Organizador intenta eliminar un evento ajeno
- **WHEN** el organizador solicita eliminar un evento de otro organizador
- **THEN** el sistema rechaza la operacion sin realizar cambios

#### Scenario: Evento con compras historicas
- **WHEN** se solicita eliminar un evento con compras activas o devueltas
- **THEN** el sistema impide su eliminacion definitiva

### Requirement: Cancelacion administrativa de eventos
El sistema MUST permitir solamente al administrador cancelar eventos con compras asociadas, conservando el historial y realizando los reintegros correspondientes.

#### Scenario: Administrador cancela un evento
- **WHEN** el administrador confirma la cancelacion
- **THEN** el sistema bloquea nuevas ventas, reintegra las entradas activas y conserva el evento cancelado

#### Scenario: Organizador intenta cancelar un evento con compras
- **WHEN** un organizador solicita cancelar un evento con compras
- **THEN** el sistema rechaza la operacion
