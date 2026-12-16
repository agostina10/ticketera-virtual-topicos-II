# Spec Delta

## MODIFIED Requirements

### Requirement: Compatibilidad de la API pública
El Gateway MUST mantener las rutas de registro y administración de usuarios, conservando la respuesta exitosa de alta de cliente y aplicando las restricciones de dominios institucionales para los roles privilegiados.

#### Scenario: El cliente usa una ruta pública existente
- **WHEN** un cliente envía una solicitud válida a una ruta existente de autenticación, eventos o compras
- **THEN** el Gateway la enruta al servicio responsable y devuelve la respuesta pública establecida

#### Scenario: Registro público no institucional
- **WHEN** se envía `POST /usuarios` con datos válidos y un correo no institucional
- **THEN** responde `201` con una cuenta `cliente`

#### Scenario: Registro público institucional rechazado
- **WHEN** se envía `POST /usuarios` con un correo institucional
- **THEN** responde `403` con un mensaje claro y no persiste un usuario

#### Scenario: Alta administrativa compatible
- **GIVEN** la solicitud contiene un JWT de administrador válido
- **WHEN** se envía `POST /administrador/usuarios` con una combinación correo–rol permitida
- **THEN** responde `201` y persiste la cuenta con el rol solicitado

#### Scenario: Alta o promoción administrativa incompatible
- **GIVEN** la solicitud contiene un JWT de administrador válido
- **WHEN** se intenta crear o promover un rol privilegiado con un dominio incompatible
- **THEN** `POST /administrador/usuarios` o `PATCH /administrador/usuarios/{id}/rol` responde `422` y no persiste el cambio

### Requirement: Autenticación y cumplimiento de roles
El Gateway MUST conservar la autenticación JWT y rechazar solicitudes sin credenciales válidas o sin el rol requerido para la operación solicitada. Sólo los administradores autenticados pueden crear cuentas administrativas o cambiar roles; las protecciones existentes contra el auto-cambio de rol y la eliminación del último administrador se mantienen.

#### Scenario: Solicitud no autenticada
- **WHEN** un solicitante no autenticado pide una operación protegida
- **THEN** el Gateway rechaza la solicitud sin reenviarla como una operación autenticada

#### Scenario: El solicitante no tiene el rol suficiente
- **WHEN** un solicitante autenticado pide una operación no permitida para su rol
- **THEN** el Gateway rechaza la solicitud y ningún servicio ejecuta la operación

#### Scenario: Gestión administrativa no autorizada
- **WHEN** una persona sin JWT válido o sin rol administrador solicita una alta o cambio administrativo de rol
- **THEN** el Gateway responde `401` o `403` según corresponda y no modifica datos