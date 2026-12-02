# Spec Delta

## MODIFIED Requirements

### Requirement: Compatibilidad de la API pública
El Gateway MUST conservar las rutas públicas existentes, delegar a los servicios responsables y devolver contratos compatibles para los clientes actuales.

#### Scenario: El cliente usa una ruta pública existente
- **GIVEN** la ruta corresponde a autenticación, catálogo o compras
- **WHEN** el cliente envía una solicitud válida
- **THEN** el Gateway conserva el contrato público y responde según el servicio

### Requirement: Autenticación y cumplimiento de roles
El Gateway MUST validar JWT y autorización en el backend para toda operación protegida, considerando el rol y la propiedad del recurso.

#### Scenario: Solicitud no autenticada
- **GIVEN** falta un JWT válido
- **WHEN** se solicita una operación protegida
- **THEN** devuelve 401 y no realiza delegación

#### Scenario: El solicitante no tiene el rol suficiente
- **GIVEN** el JWT identifica un rol no autorizado
- **WHEN** solicita una operación
- **THEN** devuelve 403 y ningún servicio ejecuta la operación

#### Scenario: Organizador administra un evento ajeno
- **GIVEN** un organizador autenticado no es propietario del evento
- **WHEN** intenta editarlo, publicarlo o administrarlo
- **THEN** devuelve 403 y el evento permanece sin cambios

#### Scenario: Administrador administra la plataforma
- **GIVEN** un administrador autenticado solicita gestionar usuarios o eventos
- **WHEN** la operación está permitida para administración
- **THEN** el Gateway autoriza la operación y la delega al servicio responsable

#### Scenario: Cliente intenta acceder a secciones de gestión
- **GIVEN** un cliente autenticado solicita una operación de organización o administración
- **WHEN** el Gateway valida el rol
- **THEN** devuelve 403 y no ejecuta la operación

### Requirement: Coordinación de creación de eventos
El Gateway MUST confirmar los metadatos de Catálogo y el inventario con precios antes de informar éxito o permitir publicar el evento.

#### Scenario: Ventas falla durante la creación del evento
- **GIVEN** Catálogo creó borrador pero Ventas rechaza inventario
- **WHEN** falla la coordinación
- **THEN** devuelve error explícito y el borrador queda sin publicar y fuera del catálogo público

### Requirement: Respuestas explícitas ante fallos de servicios
El Gateway MUST informar indisponibilidad de servicios requeridos sin dar apariencia de éxito ni exponer secretos o detalles internos sensibles.

#### Scenario: Un servicio interno requerido no está disponible
- **GIVEN** un servicio interno no responde
- **WHEN** el Gateway requiere su respuesta
- **THEN** devuelve 503 o 504 sin afirmar la operación

## ADDED Requirements

### Requirement: Respuestas de validación legibles
El Gateway MUST mantener errores de validación procesables por el frontend y evitar que datos estructurados se presenten como texto ilegible.

#### Scenario: El backend devuelve varios errores de registro
- **GIVEN** la solicitud de registro contiene uno o más campos inválidos
- **WHEN** el Gateway devuelve el error al frontend
- **THEN** cada error puede mostrarse como mensaje claro y nunca como `[object Object]`

### Requirement: Rol seguro en el registro público
El Gateway MUST asignar el rol cliente en el registro público y MUST NOT aceptar un rol privilegiado enviado por el solicitante.

#### Scenario: Se envía un rol privilegiado al registrarse
- **GIVEN** una solicitud pública incluye un campo de rol administrador u organizador
- **WHEN** se crea la cuenta
- **THEN** la cuenta recibe el rol cliente o la solicitud inválida se rechaza sin otorgar privilegios
