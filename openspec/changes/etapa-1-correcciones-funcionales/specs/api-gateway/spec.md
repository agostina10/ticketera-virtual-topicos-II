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

### Requirement: Asignación automática de roles
El Gateway MUST asignar el rol según el dominio exacto del correo normalizado, ignorar roles enviados por el solicitante y permitir el registro sin código de invitación ni autorización previa.

#### Scenario: Registro de administrador
- **GIVEN** el usuario proporciona datos válidos
- **WHEN** el dominio es administrador.tkt.com
- **THEN** asigna el rol administrador

#### Scenario: Registro de organizador
- **GIVEN** el usuario proporciona datos válidos
- **WHEN** el dominio es organizador.tkt.com
- **THEN** asigna el rol event_owner

#### Scenario: Registro de cliente
- **GIVEN** el usuario proporciona datos válidos
- **WHEN** el dominio es diferente de los dominios institucionales
- **THEN** asigna el rol cliente

#### Scenario: Manipulación del rol
- **WHEN** el solicitante envía un rol diferente al correspondiente a su dominio
- **THEN** ignora el rol enviado y asigna el correspondiente al dominio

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
