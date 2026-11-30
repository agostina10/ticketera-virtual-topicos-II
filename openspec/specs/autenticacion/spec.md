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
El sistema MUST distinguir tres tipos de usuarios:
administradores, event owners y clientes.

#### Scenario: Acceso según el rol
- **WHEN** un usuario inicia sesión correctamente
- **THEN** el sistema identifica su rol para determinar
  las funcionalidades a las que puede acceder
