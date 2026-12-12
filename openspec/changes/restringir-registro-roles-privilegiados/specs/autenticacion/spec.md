# Spec Delta

## MODIFIED Requirements

### Requirement: Roles de usuario
El sistema MUST distinguir administradores, event owners y clientes. El registro público MUST crear únicamente cuentas cliente con correos no institucionales; las cuentas privilegiadas sólo pueden ser creadas o asignadas por una operación administrativa autenticada que valide el dominio exacto del correo para el rol privilegiado.

#### Scenario: Acceso según el rol
- **WHEN** un usuario inicia sesión correctamente
- **THEN** el sistema identifica su rol para determinar las funcionalidades a las que puede acceder

#### Scenario: Registro público de cliente
- **GIVEN** una persona envía un registro público válido con un correo de dominio no institucional
- **WHEN** el sistema crea la cuenta
- **THEN** asigna `cliente` aunque el cuerpo incluya otro rol

#### Scenario: Registro público con correo institucional
- **GIVEN** una persona envía un registro público válido con un correo `@administrador.tkt.com` o `@organizador.tkt.com`
- **WHEN** solicita crear la cuenta
- **THEN** el sistema devuelve `403`, informa que debe solicitar el alta a un administrador y no crea la cuenta

#### Scenario: Alta privilegiada por administración
- **GIVEN** un administrador autenticado solicita crear o promover una cuenta
- **WHEN** solicita `administrador` con un correo `@administrador.tkt.com` o `event_owner` con un correo `@organizador.tkt.com`
- **THEN** el sistema permite la asignación del rol solicitado

#### Scenario: Dominio incompatible con rol privilegiado
- **GIVEN** un administrador autenticado solicita crear o promover una cuenta
- **WHEN** el correo no tiene el dominio institucional exacto requerido por `administrador` o `event_owner`
- **THEN** el sistema devuelve `422` y conserva la cuenta existente sin cambios, o no crea una cuenta nueva

#### Scenario: Degradación administrativa a cliente
- **GIVEN** un administrador autenticado cambia una cuenta institucional a `cliente`
- **WHEN** se aplican las protecciones administrativas existentes
- **THEN** la degradación se permite sin exigir un dominio no institucional, salvo que otra protección vigente la rechace