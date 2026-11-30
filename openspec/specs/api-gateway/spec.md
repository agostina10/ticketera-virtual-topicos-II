# API Gateway Specification

## Purpose

Define cómo el Gateway conserva los contratos públicos, aplica autenticación y autorización, y coordina operaciones entre servicios.

## Requirements

### Requirement: Compatibilidad de la API pública
El Gateway MUST exponer las rutas HTTP existentes del Core y conservar los contratos de solicitud y respuesta al delegar operaciones al servicio interno responsable.

#### Scenario: El cliente usa una ruta pública existente
- **WHEN** un cliente envía una solicitud válida a una ruta existente de autenticación, eventos o compras
- **THEN** el Gateway la enruta al servicio responsable y devuelve la respuesta pública establecida

### Requirement: Autenticación y cumplimiento de roles
El Gateway MUST conservar la autenticación JWT y rechazar solicitudes sin credenciales válidas o sin el rol requerido para la operación solicitada.

#### Scenario: Solicitud no autenticada
- **WHEN** un solicitante no autenticado pide una operación protegida
- **THEN** el Gateway rechaza la solicitud sin reenviarla como una operación autenticada

#### Scenario: El solicitante no tiene el rol suficiente
- **WHEN** un solicitante autenticado pide una operación no permitida para su rol
- **THEN** el Gateway rechaza la solicitud y ningún servicio ejecuta la operación

### Requirement: Coordinación de creación de eventos
El Gateway MUST NOT informar que la creación del evento fue exitosa salvo que los servicios propietarios hayan aceptado tanto los metadatos del evento como el inventario de tickets solicitado.

#### Scenario: Ventas falla durante la creación del evento
- **WHEN** el Gateway no puede registrar en Ventas el inventario solicitado después de crear un borrador en Catálogo
- **THEN** devuelve un error explícito y el evento permanece sin publicar e inaccesible en el catálogo público

### Requirement: Respuestas explícitas ante fallos de servicios
El Gateway MUST informar explícitamente la indisponibilidad de un servicio interno y MUST NOT devolver una respuesta con apariencia de éxito para una operación no confirmada.

#### Scenario: Un servicio interno requerido no está disponible
- **WHEN** una solicitud requiere un servicio que no está disponible o agota el tiempo de espera
- **THEN** el Gateway devuelve un error de servicio documentado y no afirma que la operación haya tenido éxito
