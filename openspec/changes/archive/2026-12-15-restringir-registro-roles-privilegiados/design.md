# Design

## Context

Ver `proposal.md` para la motivación. El Gateway mantiene los usuarios y roles en la tabla existente y ya protege las rutas administrativas con JWT. Actualmente el registro público infiere roles privilegiados por dominio y los endpoints administrativos no validan que el correo corresponda al rol solicitado.

## Goals / Non-Goals

**Goals:**

- Reservar los roles `administrador` y `event_owner` para operaciones administrativas autenticadas.
- Mantener una única regla centralizada y reutilizable que normalice el correo y valide dominio–rol.
- Rechazar antes de persistir cualquier alta o promoción privilegiada incompatible.
- Permitir degradaciones a `cliente` sin modificar correos ni registros existentes.
- Conservar los contratos no afectados, hashes, JWT vigentes y protecciones del último administrador.

**Non-Goals:**

- No verificar la titularidad real de un dominio ni incorporar invitaciones, correo transaccional o códigos de alta.
- No editar correos existentes, revocar JWT ya emitidos, migrar datos ni corregir roles históricos.
- No sustituir la autorización backend por controles visuales del frontend.

## Decisions

### Validación centralizada de elegibilidad de roles

Se incorporarán helpers del dominio de usuarios para identificar dominios institucionales y validar una combinación correo–rol. `administrador` exige exactamente `administrador.tkt.com`; `event_owner` exige exactamente `organizador.tkt.com`; `cliente` sólo se acepta en altas nuevas con dominio no institucional.

La promoción administrativa reutiliza la misma regla, pero permite explícitamente cualquier dominio al degradar a `cliente`. Esto satisface la compatibilidad con usuarios institucionales existentes sin abrir asignaciones privilegiadas.

Alternativa descartada: restricciones de base de datos. Requeriría migración y afectaría datos existentes, mientras que el requisito se limita a nuevas operaciones del Gateway.

### Validación antes de hash y persistencia

El registro público y el alta administrativa validarán el dominio antes de llamar a la función que genera el hash y guarda el usuario. Para promociones, Gateway consultará el usuario persistido antes de invocar el cambio de rol. Así, los rechazos `403` y `422` no crean registros parciales ni alteran roles.

Alternativa descartada: validar solamente dentro de la actualización de persistencia. Esa opción no cubre el alta administrativa de forma homogénea ni expresa la política en el contrato HTTP.

### Mensajes orientativos en frontend con backend autoritativo

El formulario público deja de calcular roles automáticos y muestra que los correos institucionales deben solicitar alta administrativa. El panel administrativo incorpora el formulario de alta y ayuda visual por combinación de dominio y rol. Ambos envían las solicitudes normales y muestran el detalle del backend; no bloquean de forma definitiva la validación del servidor.

Alternativa descartada: ocultar roles privilegiados del formulario. El administrador necesita crear esas cuentas y la política debe seguir siendo visible y verificable.

## Risks / Trade-offs

- [El dominio no prueba identidad] → la asignación privilegiada queda limitada a administradores autenticados; la verificación de identidad queda fuera de alcance.
- [Usuarios institucionales existentes pueden conservar roles no compatibles] → no se hace backfill por compatibilidad; la regla opera sólo en altas y futuras promociones.
- [JWT existente conserva el rol hasta vencer] → no se revocan tokens por no alterar sesiones actuales; las nuevas asignaciones se validan antes de persistirse.
- [Validación visual puede diferir] → Gateway conserva la validación autoritativa y devuelve mensajes explícitos.

## Migration Plan

No hay migración. El despliegue consiste en publicar la validación de Gateway y las pantallas actualizadas. El rollback restaura la versión anterior de la aplicación; no se requiere revertir esquema ni datos.