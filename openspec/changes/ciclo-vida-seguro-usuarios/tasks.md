# Tasks

## 1. Política y contratos

- [ ] 1.1 Aprobar reglas de autodesactivación administrativa y confirmar que no hay anonimización en este alcance.
- [ ] 1.2 Definir contratos de activar, desactivar, reactivar, baja física y errores por referencias.
- [ ] 1.3 Definir APIs internas mínimas para verificar compras, eventos y otras referencias.

## 2. Persistencia y autorización

- [ ] 2.1 Crear migración nueva para estado de cuenta e inicializar cuentas existentes como activas en `_test`.
- [ ] 2.2 Implementar acciones administrativas con garantía de al menos un administrador activo.
- [ ] 2.3 Verificar estado vigente al iniciar sesión y en cada ruta protegida.
- [ ] 2.4 Revocar operativamente tokens previos de cuentas desactivadas.

## 3. Integridad distribuida

- [ ] 3.1 Implementar verificación de referencias con Catálogo y Ventas antes de baja física.
- [ ] 3.2 Permitir baja solo sin referencias y desactivación cuando existan referencias.
- [ ] 3.3 Preservar propiedad histórica de eventos y asociación histórica de compras.

## 4. Verificación

- [ ] 4.1 Probar permisos administrativos, activación, desactivación y reactivación.
- [ ] 4.2 Probar rechazo de login y operaciones con token previo de usuario inactivo.
- [ ] 4.3 Probar último administrador, autoadministración y concurrencia de cambios de estado.
- [ ] 4.4 Probar baja sin referencias, rechazo con referencias y fallos de servicios propietarios.
- [ ] 4.5 Ejecutar regresión de autenticación, eventos, compras e historial en bases `_test`.