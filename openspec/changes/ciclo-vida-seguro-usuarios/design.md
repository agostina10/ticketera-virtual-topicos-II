# Design

## Context

Gateway administra autenticación y usuarios; Catálogo conserva propietarios de eventos y Ventas conserva clientes de compras. El sistema requiere diferenciar inactividad reversible de eliminación física, sin perder referencias históricas distribuidas.

## Goals / Non-Goals

**Goals:** administración exclusiva, revocación efectiva para tokens existentes, reactivación, baja segura y protección de administradores.

**Non-Goals:** anonimización, cambio de roles, autorregistro administrativo, borrado en cascada de compras/eventos o modificación de cuentas durante esta planificación.

## Decisions

- **Estado explícito:** las cuentas tendrán estado activo/inactivo persistido, activo por defecto para registros nuevos.
- **Autorización vigente:** el Gateway verifica el estado actual de la cuenta en cada operación protegida mediante una fuente autorizada o una versión de sesión; no confía solo en claims antiguos del JWT.
- **Administración exclusiva:** altas de estado, reactivaciones y bajas se exponen solo al administrador; los usuarios no pueden desactivarse ni eliminarse a sí mismos.
- **Baja física conservadora:** Gateway consulta referencias en servicios propietarios. Ante referencias existentes o dependencia no disponible, no elimina. La desactivación es la alternativa segura.
- **Administradores protegidos:** el cambio de estado y baja se ejecutan con verificación transaccional de que queda al menos un administrador activo; además se impide que un administrador elimine/desactive su propia cuenta si con ello viola la garantía.
- **Integridad histórica:** cuentas con compras o eventos no se borran. Sus identificadores permanecen para historial; un organizador inactivo pierde capacidad de administrar, sin alterar eventos ya existentes.

## Risks / Trade-offs

- Consultar estado en cada solicitud añade una lectura; se prioriza revocación inmediata frente a aceptar tokens inactivos.
- Una verificación distribuida puede fallar; se elige denegar la baja física cuando no hay certeza.
- La ausencia de anonimización conserva datos; una política de privacidad específica debe abordarse separadamente.

## Migration Plan

1. Crear migración nueva del estado de cuenta y restricciones necesarias en la base propietaria.
2. Inicializar cuentas existentes como activas tras respaldo y validación en base `_test`.
3. Implementar autenticación, middleware y acciones administrativas.
4. Implementar consultas de referencias por APIs internas sin borrar datos ajenos.
5. Ejecutar pruebas de tokens previos, último administrador, fallos parciales y regresión.

## Open Questions

- Confirmar si administradores pueden desactivar su propia cuenta cuando aún permanece otro administrador activo; se propone permitirlo solo con confirmación reforzada.
- Definir requisito legal/futuro de anonimización, fuera de este alcance.