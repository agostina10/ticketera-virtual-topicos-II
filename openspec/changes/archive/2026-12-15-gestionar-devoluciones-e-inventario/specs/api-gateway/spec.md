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

### Requirement: Contratos públicos de devolución
El Gateway MUST exponer contratos para solicitar una devolución propia, consultar su historial y decidir solicitudes pendientes. La solicitud MUST incluir una clave de idempotencia, el motivo obligatorio y las entradas seleccionadas; la decisión MUST incluir el motivo administrativo.

#### Scenario: Solicitud con contrato incompleto
- **WHEN** falta el motivo, la clave de operación o una entrada seleccionada
- **THEN** el Gateway rechaza la solicitud antes de contactar a Ventas

### Requirement: Administración visible de devoluciones
El Gateway MUST permitir que la interfaz administrativa consulte solicitudes pendientes y resuelva únicamente las pendientes, mostrando los datos auditables devueltos por Ventas.

#### Scenario: Administrador consulta solicitudes pendientes
- **WHEN** un administrador abre la sección de devoluciones
- **THEN** recibe identificador, cliente, evento, entradas, motivo, reintegro simulado y estado de cada solicitud pendiente