# Spec Delta

## ADDED Requirements

### Requirement: Inicio de sesión de cuenta activa
El sistema MUST emitir una sesión únicamente para una cuenta activa con credenciales válidas.

#### Scenario: Cuenta inactiva
- **WHEN** una cuenta inactiva presenta credenciales correctas
- **THEN** el sistema rechaza el inicio de sesión sin emitir un JWT utilizable

### Requirement: Revocación operativa por inactividad
El sistema MUST rechazar operaciones autenticadas de una cuenta inactiva aunque presente un JWT emitido antes de su desactivación.

#### Scenario: Token previo a desactivación
- **WHEN** una cuenta desactivada usa un JWT aún no vencido en una ruta protegida
- **THEN** el sistema rechaza la operación y no la reenvía a servicios internos