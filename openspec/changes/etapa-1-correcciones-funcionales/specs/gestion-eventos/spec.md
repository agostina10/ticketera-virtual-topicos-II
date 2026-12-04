# Spec Delta

## MODIFIED Requirements

### Requirement: Creación de eventos
El sistema MUST permitir que organizadores creen y gestionen sus propios eventos y que administradores gestionen eventos de toda la plataforma.

#### Scenario: Crear un evento
- **GIVEN** el usuario tiene rol event_owner
- **WHEN** solicita crear un evento válido
- **THEN** el sistema registra un borrador

#### Scenario: Imagen del evento
- **GIVEN** el organizador prepara una imagen original con licencia
- **WHEN** crea o actualiza el evento
- **THEN** puede asociar la imagen al evento y el frontend la muestra completa sin deformarla

#### Scenario: Organizador actualiza su evento
- **GIVEN** el evento pertenece al organizador autenticado
- **WHEN** actualiza sus metadatos o inventario permitido
- **THEN** el sistema guarda el cambio y conserva la propiedad del evento

#### Scenario: Organizador intenta gestionar evento ajeno
- **GIVEN** el evento pertenece a otro organizador
- **WHEN** intenta editarlo o publicarlo
- **THEN** el sistema rechaza la operación y no altera el evento

### Requirement: Publicación de eventos
El sistema MUST permitir que el propietario o un administrador autorizado publique eventos solo cuando Ventas confirme inventario disponible.

#### Scenario: Publicar un evento
- **GIVEN** el evento pertenece al organizador
- **WHEN** solicita publicar
- **THEN** publica el evento si mantiene inventario disponible

#### Scenario: Publicar un evento con inventario disponible
- **GIVEN** el evento pertenece al solicitante o el solicitante es administrador y existe inventario disponible
- **WHEN** solicita publicar
- **THEN** publica el evento

#### Scenario: Intentar publicar un evento sin inventario disponible
- **GIVEN** no quedan asientos ni zonas disponibles
- **WHEN** el propietario o un administrador autorizado solicita publicar
- **THEN** mantiene el evento como borrador

#### Scenario: Administrador gestiona eventos de cualquier propietario
- **GIVEN** el solicitante tiene rol administrador
- **WHEN** gestiona o publica un evento de la plataforma
- **THEN** el sistema permite la operación si se cumplen las validaciones de inventario

## ADDED Requirements

### Requirement: Acciones de gestión de eventos
El sistema MUST ofrecer Ver evento, Continuar edición, Publicar y Eliminar borrador con autorización por propiedad o rol administrativo.

#### Scenario: Administrador crea
- **GIVEN** el usuario es administrador
- **WHEN** crea un evento válido
- **THEN** se registra un borrador

#### Scenario: Continuar edición
- **GIVEN** existe un borrador autorizado
- **WHEN** se abre la edición
- **THEN** se recuperan metadatos e inventario persistidos y se guardan cambios válidos

#### Scenario: Editar publicado
- **GIVEN** existe un evento publicado
- **WHEN** se solicita una edición permitida
- **THEN** se actualizan solo datos que no comprometan entradas vendidas ni su precio histórico

#### Scenario: Eliminar borrador
- **GIVEN** el gestor confirma eliminar un borrador sin compras
- **WHEN** se coordina la eliminación
- **THEN** se retiran evento e inventario sin dejar referencias inconsistentes

#### Scenario: Acceso ajeno
- **GIVEN** el organizador no es propietario
- **WHEN** intenta consultar un borrador, editarlo o eliminarlo
- **THEN** se rechaza sin cambios
