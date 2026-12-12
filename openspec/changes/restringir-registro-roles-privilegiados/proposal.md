# Proposal

## Why

El registro público actual asigna roles privilegiados únicamente por el dominio del correo, permitiendo que cualquier persona que use un dominio institucional obtenga permisos de administrador u organizador. Se debe restringir el autorregistro a clientes y reservar las cuentas privilegiadas para la administración autenticada.

## What Changes

- **BREAKING**: `POST /usuarios` deja de crear cuentas `administrador` y `event_owner` por dominio; solamente crea cuentas `cliente` para correos no institucionales.
- `POST /usuarios` devuelve `403` para nuevos registros con dominios `administrador.tkt.com` u `organizador.tkt.com`, sin persistir la cuenta.
- `POST /administrador/usuarios` valida que el dominio normalizado corresponda exactamente al rol solicitado antes de crear una cuenta.
- `PATCH /administrador/usuarios/{id}/rol` valida la correspondencia dominio–rol antes de asignar `administrador` o `event_owner`; las degradaciones a `cliente` permanecen permitidas y conservan las protecciones administrativas actuales.
- La pantalla pública informa que los correos institucionales deben solicitar el alta a un administrador y deja de anunciar privilegios automáticos.
- La pantalla de administración incorpora el alta de usuarios con validación visual orientativa, sin sustituir las validaciones del backend.
- Se actualizan pruebas focalizadas y documentación del contrato, sin migraciones ni cambios sobre usuarios, compras, eventos o historiales existentes.

## Capabilities

### New Capabilities

- Ninguna.

### Modified Capabilities

- `autenticacion`: el registro público y la creación de usuarios privilegiados cambian su política de elegibilidad y autorización.
- `api-gateway`: los contratos de alta y cambio administrativo de roles incorporan validación obligatoria de dominio–rol y respuestas de rechazo.

## Impact

Se modifican `backend/app/usuarios.py`, `backend/gateway/main.py`, las pruebas focalizadas del Gateway, `mockups/acceso.html`, `mockups/usuarios.html`, `docs/ETAPA1_API_FRONTEND.md` y `README.md`. No se agregan dependencias, tablas, migraciones, llamadas interservicio ni cambios en bases de datos reales; los usuarios y datos existentes permanecen intactos.