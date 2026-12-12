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
- **THEN** Gateway devuelve `limite`, recomendaciones con `evento`, `motivo` y el booleano `evento.disponible` confirmado por Ventas, los TTL locales declarados y códigos de error explícitos ante fallos

#### Scenario: Límite inválido
- **GIVEN** un cliente autenticado informa un límite fuera del rango de 1 a 50
- **WHEN** solicita recomendaciones
- **THEN** Gateway devuelve 422 sin consultar servicios propietarios

#### Scenario: Historial con compras devueltas
- **GIVEN** Ventas informa compras históricas activas e inactivas del cliente
- **WHEN** Gateway compone o revalida recomendaciones
- **THEN** conserva el historial completo en el contrato de Ventas y usa solo compras activas para excluir eventos y derivar preferencias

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

### Requirement: Presentación integrada en Eventos
La pantalla existente de Eventos MUST mostrar, únicamente para un cliente autenticado, una sección superior «Recomendados para vos» con la leyenda «Descubrí eventos seleccionados según tus intereses», antes de la sección «Todos los eventos». Ambas secciones MUST permanecer en la misma pantalla, reutilizar tarjetas, afiches reales, enlaces y estilos existentes, y no agregar una pestaña de navegación.

#### Scenario: Cliente autenticado
- **GIVEN** existe una sesión válida con rol `cliente`
- **WHEN** ingresa a la pantalla de Eventos
- **THEN** el frontend solicita recomendaciones automáticamente y muestra tarjetas compatibles con motivo, afiche, fecha, ciudad, precio y enlace al detalle

#### Scenario: Sesión ausente, rol distinto o fallo no bloqueante
- **GIVEN** no hay sesión de cliente, no hay resultados o falla temporalmente el recomendador
- **WHEN** se carga la pantalla de Eventos
- **THEN** el catálogo completo, buscador y filtros siguen disponibles y no se muestran recomendaciones personalizadas a visitantes, organizadores ni administradores
