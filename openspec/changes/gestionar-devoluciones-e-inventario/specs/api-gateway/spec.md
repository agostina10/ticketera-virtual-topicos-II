# Spec Delta

## ADDED Requirements

### Requirement: Coordinación autorizada de devoluciones
El Gateway MUST autorizar solicitudes de devolución para clientes y decisiones para administradores antes de coordinarlas con el servicio propietario.

#### Scenario: Rol no autorizado
- **WHEN** un rol distinto intenta solicitar o decidir una devolución fuera de sus permisos
- **THEN** el Gateway rechaza la operación antes de modificar datos

### Requirement: Resultado confirmado de devolución
El Gateway MUST informar una devolución aprobada solo después de confirmar el reintegro simulado y la restauración de inventario.

#### Scenario: Falla de restauración
- **WHEN** falla una dependencia requerida antes de confirmar la devolución
- **THEN** el Gateway devuelve un error explícito y no informa una aprobación exitosa