# Spec Delta

## Purpose

Permitir recuperar una contraseña registrada mediante solicitudes y enlaces temporales sin divulgar si una cuenta existe.

## ADDED Requirements

### Requirement: Solicitud segura de recuperación
El sistema MUST responder de forma equivalente para correos registrados y no registrados.

#### Scenario: Solicitud de correo registrado
- **GIVEN** existe una cuenta con el correo normalizado recibido
- **WHEN** el usuario solicita recuperar su contraseña
- **THEN** el sistema genera un token temporal y confirma la solicitud sin revelar datos adicionales

#### Scenario: Solicitud de correo inexistente
- **GIVEN** no existe una cuenta con el correo recibido
- **WHEN** el usuario solicita recuperar su contraseña
- **THEN** el sistema devuelve la misma respuesta general que para un correo registrado

### Requirement: Token temporal de un solo uso
El sistema MUST aceptar únicamente tokens vigentes que no hayan sido utilizados.

#### Scenario: Token vigente
- **GIVEN** el usuario recibe un token vigente
- **WHEN** envia una contraseña válida y su confirmación coincide
- **THEN** el sistema reemplaza el hash y revoca el token

#### Scenario: Token vencido
- **GIVEN** el token superó su vencimiento
- **WHEN** el usuario intenta restablecer la contraseña
- **THEN** el sistema rechaza la operación sin modificar la contraseña

#### Scenario: Token reutilizado
- **GIVEN** el token ya fue consumido
- **WHEN** se intenta reutilizar
- **THEN** el sistema rechaza la operación
