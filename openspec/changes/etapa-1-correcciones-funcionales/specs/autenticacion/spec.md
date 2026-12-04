# Spec Delta

## MODIFIED Requirements

### Requirement: Autenticación de usuarios
El sistema MUST autenticar usuarios registrados con correo normalizado y contraseña válida, y MUST rechazar cuentas inexistentes o credenciales incorrectas sin revelar cuál dato falló.

#### Scenario: Inicio de sesión
- **GIVEN** el correo corresponde a una cuenta registrada y la contraseña coincide
- **WHEN** el usuario inicia sesión
- **THEN** el sistema devuelve un JWT vigente y los datos mínimos del usuario

#### Scenario: Credenciales incorrectas
- **GIVEN** la cuenta no existe o la contraseña no coincide
- **WHEN** el usuario intenta iniciar sesión
- **THEN** el sistema rechaza el acceso sin indicar cuál credencial falló

#### Scenario: JWT vencido
- **GIVEN** el usuario conserva un JWT vencido
- **WHEN** intenta acceder a una ruta protegida
- **THEN** el sistema devuelve 401 y requiere un inicio de sesión nuevo

### Requirement: Roles de usuario
El sistema MUST distinguir clientes, organizadores (`event_owner`) y administradores, y MUST aplicar permisos por rol en el backend además de adaptar la navegación.

#### Scenario: Acceso según el rol
- **GIVEN** un usuario inició sesión correctamente
- **WHEN** solicita una operación protegida
- **THEN** el sistema aplica el rol para permitir o denegar la operación

#### Scenario: Registro público
- **GIVEN** una persona completa el registro público
- **WHEN** se guarda la cuenta
- **THEN** se asigna administrador para administrador.tkt.com, event_owner para organizador.tkt.com y cliente para cualquier otro dominio exacto, ignorando el rol enviado

#### Scenario: Navegación del cliente
- **GIVEN** inició sesión un cliente
- **WHEN** se muestra la navegación
- **THEN** puede acceder a eventos, compras e historial, y no ve Organización ni Administración

#### Scenario: Navegación del organizador
- **GIVEN** inició sesión un organizador
- **WHEN** se muestra la navegación
- **THEN** puede gestionar sus eventos y no ve funciones exclusivas de administración

#### Scenario: Navegación del administrador
- **GIVEN** inició sesión un administrador
- **WHEN** se muestra la navegación
- **THEN** puede acceder a la gestión de usuarios y eventos de toda la plataforma

#### Scenario: Usuario sin autenticar
- **GIVEN** no existe una sesión válida
- **WHEN** se muestra la navegación
- **THEN** se puede explorar eventos, registrarse e iniciar sesión sin acceder a operaciones protegidas

#### Scenario: Identidad y cierre de sesión
- **GIVEN** existe una sesión autenticada vigente
- **WHEN** el usuario consulta la navegación y cierra sesión
- **THEN** se muestra su identidad y el cierre elimina la sesión local e impide seguir usando el token desde la interfaz

## ADDED Requirements

### Requirement: Registro con datos normalizados y validados
El sistema MUST validar y normalizar nombre, correo y contraseña en el backend, exigir confirmación coincidente y asignar roles por dominio exacto del correo normalizado según la política del prototipo académico.

#### Scenario: Registro válido
- **GIVEN** nombre, correo y contraseña son válidos
- **WHEN** se envía el registro
- **THEN** el sistema normaliza el correo, aplica bcrypt y crea una cuenta con el rol correspondiente al dominio

#### Scenario: Confirmación de registro exitoso
- **GIVEN** la cuenta fue persistida correctamente
- **WHEN** el frontend recibe la respuesta de registro
- **THEN** muestra `Cuenta creada correctamente. Iniciá sesión para continuar`, limpia los campos y no inicia sesión automáticamente

#### Scenario: Campo o correo inválido
- **GIVEN** falta un campo obligatorio o el correo no supera la validación
- **WHEN** se envía el registro
- **THEN** el sistema devuelve errores de validación sin crear la cuenta

#### Scenario: Contraseñas distintas
- **GIVEN** contraseña y confirmación no coinciden
- **WHEN** se registra el usuario
- **THEN** el frontend informa claramente la discrepancia y el backend rechaza el registro

### Requirement: Unicidad de correo
El sistema MUST impedir dos cuentas con el mismo correo normalizado.

#### Scenario: Registro duplicado
- **GIVEN** ya existe una cuenta con el correo normalizado
- **WHEN** se intenta registrar otra
- **THEN** el sistema devuelve el mensaje de duplicado y el enlace de recuperación

#### Scenario: Error de validación legible
- **GIVEN** el backend devuelve uno o varios errores estructurados
- **WHEN** el frontend los presenta
- **THEN** muestra mensajes claros y no convierte objetos en `[object Object]`

### Requirement: Perfil y política de registro
El sistema MUST mostrar el perfil propio y documentar que el dominio sin verificación de titularidad no constituye autorización segura para producción.

#### Scenario: Perfil autenticado
- **GIVEN** existe una sesión válida
- **WHEN** se consulta el perfil
- **THEN** se muestran ID, nombre, correo y rol persistidos sin hash ni contraseña

#### Scenario: Dominio similar
- **GIVEN** se proporciona un correo con un dominio parecido pero no idéntico
- **WHEN** se registra la cuenta
- **THEN** se asigna cliente
