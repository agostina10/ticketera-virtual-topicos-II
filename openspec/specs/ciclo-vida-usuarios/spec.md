# ciclo-vida-usuarios Specification

## Purpose

Define la administración segura del estado de cuentas, su reactivación y la baja física condicionada por referencias históricas.

## Requirements

### Requirement: Cambio administrativo de estado
El sistema MUST permitir que solamente un administrador active o desactive una cuenta.

#### Scenario: Administrador desactiva una cuenta
- **WHEN** un administrador desactiva una cuenta permitida
- **THEN** la cuenta queda inactiva y se conserva su identidad e historial

#### Scenario: Usuario no administrador cambia estado
- **WHEN** un usuario sin rol administrador intenta cambiar el estado de una cuenta
- **THEN** el sistema rechaza la operación

### Requirement: Reactivación de cuenta
El sistema MUST permitir que un administrador reactive una cuenta inactiva sin modificar su rol ni sus referencias históricas.

#### Scenario: Reactivación autorizada
- **WHEN** un administrador reactiva una cuenta inactiva
- **THEN** la cuenta vuelve a poder autenticarse conforme a sus permisos existentes

### Requirement: Baja física condicionada
El sistema MUST permitir eliminar físicamente una cuenta solo cuando no tenga compras, eventos ni otras referencias asociadas.

#### Scenario: Cuenta sin referencias
- **WHEN** un administrador elimina una cuenta sin referencias asociadas
- **THEN** el sistema elimina la cuenta y confirma la operación

#### Scenario: Cuenta con referencias
- **WHEN** un administrador solicita eliminar una cuenta con compras, eventos u otras referencias
- **THEN** el sistema rechaza la baja física e indica que solo puede desactivarse

### Requirement: Protección del último administrador activo
El sistema MUST impedir desactivar o eliminar la última cuenta administrativa activa.

#### Scenario: Último administrador
- **WHEN** se intenta desactivar o eliminar al único administrador activo
- **THEN** el sistema rechaza la operación y conserva una cuenta administrativa activa

### Requirement: Protección de la propia cuenta administrativa
El sistema MUST impedir que un administrador cambie el estado o elimine su propia cuenta.

#### Scenario: Administrador intenta autodesactivarse
- **WHEN** un administrador solicita desactivar, reactivar o eliminar su propia cuenta
- **THEN** el sistema rechaza la operación y conserva la cuenta sin cambios
