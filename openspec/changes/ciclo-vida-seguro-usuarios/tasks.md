# Tasks

## 1. Política y contratos

- [x] 1.1 Aprobar reglas de autodesactivación administrativa y confirmar que no hay anonimización en este alcance.
- [x] 1.2 Definir contratos de activar, desactivar, reactivar, baja física y errores por referencias.
- [x] 1.3 Definir APIs internas mínimas para verificar compras, eventos y otras referencias.

## 2. Persistencia y autorización

- [x] 2.1 Crear migración nueva para estado de cuenta e inicializar cuentas existentes como activas en `_test`.
- [x] 2.2 Implementar acciones administrativas con garantía de al menos un administrador activo.
- [x] 2.3 Verificar estado vigente al iniciar sesión y en cada ruta protegida.
- [x] 2.4 Revocar operativamente tokens previos de cuentas desactivadas.

## 3. Integridad distribuida

- [x] 3.1 Implementar verificación de referencias con Catálogo y Ventas antes de baja física.
- [x] 3.2 Permitir baja solo sin referencias y desactivación cuando existan referencias.
- [x] 3.3 Preservar propiedad histórica de eventos y asociación histórica de compras.

## 4. Verificación

- [x] 4.1 Probar permisos administrativos, activación, desactivación y reactivación.
- [x] 4.2 Probar rechazo de login y operaciones con token previo de usuario inactivo.
- [x] 4.3 Probar último administrador, autoadministración y concurrencia de cambios de estado.
- [x] 4.4 Probar baja sin referencias, rechazo con referencias y fallos de servicios propietarios.
- [x] 4.5 Ejecutar regresión focalizada de autenticación, eventos, compras e historial en bases `_test`.

## 5. Interfaz administrativa

- [x] 5.1 Actualizar `mockups/usuarios.html` para mostrar estado activo/inactivo y permitir activar, desactivar, reactivar, eliminar y consultar el historial de compras con confirmaciones y mensajes de resultado.