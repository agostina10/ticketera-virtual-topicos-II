# Spec Delta

## ADDED Requirements

### Requirement: Verificación vigente de estado de cuenta
El Gateway MUST verificar el estado vigente de la cuenta antes de autorizar una operación protegida.

#### Scenario: Cuenta desactivada entre solicitudes
- **WHEN** una cuenta se desactiva después de haber iniciado sesión
- **THEN** el Gateway rechaza sus solicitudes posteriores protegidas

### Requirement: Coordinación de baja sin referencias
El Gateway MUST confirmar la ausencia de referencias con los servicios propietarios antes de informar una baja física exitosa.

#### Scenario: Verificación distribuida fallida
- **WHEN** un servicio requerido no puede confirmar referencias
- **THEN** el Gateway no elimina la cuenta y devuelve un error explícito