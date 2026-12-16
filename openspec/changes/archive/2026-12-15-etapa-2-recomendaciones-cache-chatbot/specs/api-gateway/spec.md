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

#### Scenario: Consulta de recomendación
- **GIVEN** un cliente autenticado solicita `GET /recomendaciones/mias`
- **WHEN** Catálogo y Ventas responden correctamente
- **THEN** Gateway devuelve `limite`, recomendaciones con `evento`, `motivo` y el booleano `evento.disponible` confirmado por Ventas, los TTL locales declarados y códigos de error explícitos ante fallos.

#### Scenario: Límite inválido
- **GIVEN** un cliente autenticado informa un límite fuera del rango de 1 a 50
- **WHEN** solicita recomendaciones
- **THEN** Gateway devuelve 422 sin consultar los otros microservicios.

#### Scenario: Historial con compras devueltas
- **GIVEN** Ventas informa compras históricas activas e inactivas del cliente
- **WHEN** Gateway genera o verifica las recomendaciones
- **THEN** conserva el historial completo en Ventas y utiliza solamente las compras activas para obtener las preferencias y excluir los eventos comprados.

## ADDED Requirements

### Requirement: Recomendaciones exclusivas de clientes
El Gateway MUST permitir la consulta de recomendaciones únicamente al rol `cliente` y MUST usar el identificador del JWT para consultar solamente su historial.

#### Scenario: Solicitud no autenticada o con otro rol
- **GIVEN** falta un JWT válido o el usuario no tiene rol cliente
- **WHEN** consulta recomendaciones
- **THEN** Gateway devuelve 401 o 403 y no consulta el historial de Ventas.

#### Scenario: Fallo de un microservicio
- **GIVEN** Catálogo o Ventas no responde o supera el tiempo de espera
- **WHEN** Gateway genera las recomendaciones
- **THEN** devuelve 503 o 504 sin inventar eventos ni disponibilidad.

### Requirement: Presentación integrada en Eventos
La pantalla de Eventos MUST mostrar la sección «Recomendados para vos» solamente para clientes autenticados que tengan recomendaciones disponibles.

La sección se muestra antes de «Todos los eventos», con la leyenda «Descubrí eventos seleccionados según tus intereses», manteniendo las tarjetas, afiches, enlaces y estilos existentes, sin agregar una nueva pestaña de navegación.

#### Scenario: Cliente autenticado
- **GIVEN** existe una sesión válida con rol `cliente`
- **WHEN** el cliente ingresa al catálogo
- **THEN** el frontend solicita las recomendaciones automáticamente y muestra la sección Recomendados para vos solamente cuando existan eventos para recomendar, conservando las tarjetas, motivos, afiches, fechas, ciudades, precios y enlaces al detalle.

#### Scenario: Cliente sin recomendaciones
- **GIVEN** el cliente no tiene compras activas que permitan conocer sus preferencias o no existen eventos para recomendar
- **WHEN** ingresa al catálogo
- **THEN** se oculta la sección Recomendados para vos y el catálogo continúa funcionando normalmente.

#### Scenario: Sesión ausente, rol distinto o fallo del recomendador
- **GIVEN** no hay una sesión de cliente o falla temporalmente el sistema de recomendaciones
- **WHEN** se carga el catálogo
- **THEN** el catálogo completo, el buscador y los filtros siguen disponibles y no se muestran recomendaciones personalizadas a visitantes, organizadores ni administradores.