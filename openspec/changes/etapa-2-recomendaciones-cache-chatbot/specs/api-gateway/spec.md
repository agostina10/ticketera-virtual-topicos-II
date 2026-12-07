# Spec Delta

## MODIFIED Requirements

### Requirement: Compatibilidad de la API pública
El Gateway MUST conservar las rutas existentes y agregar recomendaciones personalizadas para clientes sin exponer servicios internos ni sus bases de datos.

#### Scenario: El cliente usa una ruta pública existente
- **GIVEN** el cliente usa una ruta pública existente de autenticación, eventos o compras
- **WHEN** el Gateway procesa o delega la solicitud
- **THEN** conserva su contrato público establecido

#### Scenario: Consulta de recomendación
- **GIVEN** un cliente autenticado solicita `GET /recomendaciones/mias`
- **WHEN** Catálogo y Ventas responden correctamente
- **THEN** Gateway devuelve recomendaciones personalizadas, disponibles y ordenadas con códigos de error explícitos ante fallos

## ADDED Requirements

### Requirement: Recomendaciones exclusivas de clientes
El Gateway MUST permitir la consulta de recomendaciones únicamente al rol `cliente` y MUST usar el identificador del JWT para consultar solamente su historial.

#### Scenario: Solicitud no autenticada o con otro rol
- **GIVEN** falta JWT válido o el solicitante no tiene rol cliente
- **WHEN** consulta recomendaciones
- **THEN** Gateway devuelve 401 o 403 y no consulta el historial de Ventas

#### Scenario: Fallo de un servicio propietario
- **GIVEN** Catálogo o Ventas no responde o supera el timeout
- **WHEN** Gateway recompone recomendaciones
- **THEN** devuelve 503 o 504 sin inventar eventos ni disponibilidad
