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

### Requirement: Persistencia de usuarios
El Gateway MUST guardar los usuarios y sus roles en PostgreSQL sin duplicar correos electrónicos.

#### Scenario: Registro válido
- **WHEN** los datos proporcionados son válidos
- **THEN** persiste el usuario y su rol correspondiente

#### Scenario: Correo duplicado
- **WHEN** el correo electrónico ya existe
- **THEN** devuelve 409 sin crear otra cuenta

### Requirement: Inicio de sesión con rol persistido
El Gateway MUST generar un JWT con el rol almacenado en la base de datos.

#### Scenario: Inicio de sesión válido
- **GIVEN** el usuario tiene una cuenta registrada
- **WHEN** las credenciales son correctas
- **THEN** devuelve el JWT y los datos correspondientes al usuario

### Requirement: Perfil privado
El Gateway MUST devolver únicamente los datos propios del usuario autenticado sin contraseña ni hash.

#### Scenario: Consulta de perfil
- **WHEN** un usuario autenticado consulta su perfil
- **THEN** recibe su nombre, correo, identificador y rol persistidos

### Requirement: Coordinación de gestión e imágenes
El Gateway MUST autorizar y coordinar consultas privadas, edición, eliminación y carga de afiches con los servicios responsables, sin afirmar éxito parcial.

#### Scenario: Gestión de borrador
- **GIVEN** el solicitante es propietario o administrador
- **WHEN** consulta o modifica un borrador
- **THEN** devuelve datos persistidos y confirma cambios solo tras validaciones de los servicios

#### Scenario: Fallo parcial
- **GIVEN** un servicio requerido falla durante edición o eliminación
- **WHEN** se procesa la operación
- **THEN** informa el fallo y mantiene el evento no vendible si existe inconsistencia, con recuperación verificable

#### Scenario: Carga de afiche
- **GIVEN** el solicitante tiene rol de gestión
- **WHEN** envía un archivo autorizado
- **THEN** delega a Catálogo y devuelve su referencia segura
