# Proposal

## Why

RF01 exige una gestión segura de usuarios y la auditoría identificó que la plataforma no posee estado de cuenta, desactivación, reactivación ni baja física condicionada. Sin estas reglas, una cuenta inactiva podría continuar autenticándose y las eliminaciones podrían dañar referencias históricas entre servicios.

## What Changes

- Incorporar estado activo/inactivo administrado exclusivamente por administradores.
- Rechazar inicio de sesión y toda operación autenticada de una cuenta inactiva, incluso con un JWT emitido antes de la desactivación.
- Permitir reactivación administrativa conservando identidad, rol e historial.
- Permitir eliminación física solo si el usuario no posee compras, eventos ni otras referencias asociadas.
- Forzar desactivación como única alternativa si existen referencias históricas.
- Proteger cuentas administrativas y garantizar que siempre exista al menos un administrador activo.
- Mantener integridad histórica y evitar borrados distribuidos no coordinados entre Gateway, Catálogo y Ventas.

## Capabilities

### New Capabilities

- **ciclo-vida-usuarios:** administración segura de estados de cuenta, reactivación y baja física condicionada.

### Modified Capabilities

- **autenticacion:** verificación del estado activo al iniciar sesión y durante operaciones autenticadas.
- **api-gateway:** autorización administrativa, propagación del estado de cuenta y coordinación de verificaciones de referencias.
- **gestion-eventos:** preservación de propiedad e historial cuando un organizador es desactivado o no puede eliminarse.

## Impact

La implementación futura requerirá persistencia del estado, coordinación con servicios propietarios y pruebas de seguridad e integridad. Este change no altera cuentas, tokens, bases de datos ni código existente.