# Autenticación Specification

## Purpose

Define el inicio de sesión de usuarios y la identificación de sus roles para controlar el acceso a la plataforma.

## Requirements

### Requirement: Autenticación de usuarios
El sistema MUST permitir que los usuarios registrados
se autentiquen en la plataforma

#### Scenario: Inicio de sesión
- **WHEN** un usuario ingresa sus credenciales válidas
- **THEN** el sistema permite el acceso a la plataforma

#### Scenario: Credenciales incorrectas
- **WHEN** un usuario ingresa credenciales incorrectas
- **THEN** el sistema rechaza el acceso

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

### Requirement: Inicio de sesión de cuenta activa
El sistema MUST emitir una sesión únicamente para una cuenta activa con credenciales válidas.

#### Scenario: Cuenta inactiva
- **WHEN** una cuenta inactiva presenta credenciales correctas
- **THEN** el sistema rechaza el inicio de sesión sin emitir un JWT utilizable

### Requirement: Revocación operativa por inactividad
El sistema MUST rechazar operaciones autenticadas de una cuenta inactiva aunque presente un JWT emitido antes de su desactivación.

#### Scenario: Token previo a desactivación
- **WHEN** una cuenta desactivada usa un JWT aún no vencido en una ruta protegida
- **THEN** el sistema rechaza la operación y no la reenvía a servicios internos
