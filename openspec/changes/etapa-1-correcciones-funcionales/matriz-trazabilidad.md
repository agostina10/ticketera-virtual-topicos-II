# Matriz de trazabilidad y evidencia de Etapa I

## Alcance y criterio

Esta matriz diferencia requisitos obligatorios del enunciado (`docs/REQUERIMIENTOS.MD`) de mejoras adicionales. Es una revisión documental: no modifica checkboxes ni declara aceptación funcional nueva. Una tarea pendiente solo se considera con evidencia suficiente cuando se identifica evidencia automatizada/documental concreta; las verificaciones manuales, de integración operativa o CI siguen pendientes hasta ejecutarse y registrarse.

## Requisitos obligatorios del enunciado

| Requisito | Trazabilidad actual | Evidencia disponible | Estado de planificación |
| --- | --- | --- | --- |
| RF01 Usuarios y autenticación | `autenticacion`, `api-gateway`; tareas 1, 6 y 12 | Roles, JWT y pruebas registradas; existen endpoints y persistencia revisados | Implementado en gran parte; 12.3, 12.4 y 12.5 requieren verificación/documentación adicional |
| RF02 Gestión de eventos | `catalogo`, `gestion-eventos`; tareas 3, 7 y 14 | Creación/publicación y datos de eventos descritos | 14.3 y 14.5-14.8 requieren verificación adicional |
| RF03 Compra de entradas | `compra tickets`, `ventas`, `purchase-history`; tareas 4, 8 y 9 | Pruebas de compras e historial registradas | Implementado; 13.10 requiere verificación específica sobre inventario configurable |
| RF04 Doble venta | `compra tickets`, `ventas`; tareas 4.4-4.5, 5.7, 8.4-8.5 | Transacciones, locks, constraints, idempotencia y pruebas de concurrencia revisadas | Evidencia suficiente de implementación; no duplicar en changes futuros |
| RF05 Devoluciones | No incluido en Etapa I | Sin modelos/endpoints/pruebas | Planificado en `gestionar-devoluciones-e-inventario` |
| RF06 Colas de venta | No incluido en Etapa I | Sin cola/worker/notificaciones/pruebas | Planificado en `colas-venta-masiva` |
| RF07 Entradas numeradas/no numeradas | `compra tickets`, `ventas`; tareas 4, 8, 9 y 13 | Contratos y pruebas de asientos/zona revisados | Implementado; 13.10 requiere verificación adicional |
| RF08 Recomendaciones | Etapa II (`event-recommendations`) | 19/20 tareas; caché y pruebas documentadas | Funcionalidad separada; documentación 4.4 continúa pendiente |
| RF09 Búsqueda avanzada por organizador/participante/relevancia | Filtros básicos de Etapa I | Nombre, ciudad, categoría y fecha implementados | Pendiente fuera de alcance; requiere change propio |
| RT01 Concurrencia e idempotencia | `ventas`, `compra tickets` | Evidencia de pruebas y diseño existente | Evidencia suficiente de implementación |
| RT02 Microservicios | `api-gateway`, Catálogo y Ventas | Límites HTTP y bases separadas documentados | Implementado; fallos de operaciones futuras deben verificarse por change |
| RT03 Bitácora HTTP | Sin trazabilidad explícita completa | No auditada como requisito cerrado | Requiere change o tarea específica |
| RT04 Caché | Etapa II | Caché local documentada y probada según tareas completadas | Implementado en Etapa II; 4.4 documental pendiente |
| RT05 Infraestructura masiva | Sin implementación en Etapa I | Sin cola/backpressure/notificación | Planificado en `colas-venta-masiva` |

## Mejoras adicionales de Etapa I

| Mejora adicional | Evidencia | Pendiente relevante |
| --- | --- | --- |
| Recuperación de contraseña | Tareas 1.6 y 5.2 marcadas; spec dedicada | Sin nuevo pendiente identificado en auditoría |
| Seed de 35 eventos | Tareas 7.2-7.6 marcadas | Verificaciones de preservación poslimpieza: 16.5-16.6 |
| Inventario configurable y precios | Migración 0003 y tareas 13.1-13.6 marcadas | 13.7 y 13.10 requieren verificación adicional |
| Edición/eliminación de eventos | Implementación declarada en tareas parciales | 14.3, 14.5-14.8 requieren verificación adicional |
| Carga de imágenes | Implementación parcial documentada | 15.4-15.6 requieren verificación adicional |
| Aislamiento de pruebas | `conftest.py`, tareas 5.6, 11.1 y 16.8 | 17.12 requiere verificación de GitHub Actions |

## Tareas pendientes con evidencia y verificación requerida

| Tareas | Evidencia actual | Acción necesaria antes de marcar completas |
| --- | --- | --- |
| 12.3-12.5 | Código/especificaciones revisados parcialmente | Prueba manual de perfil, gestión por rol y actualización documental de seguridad |
| 13.7, 13.10 | Migración y pruebas base existen | Pruebas con compras históricas y concurrencia/idempotencia sobre inventario configurable |
| 14.3, 14.5-14.8 | Implementación parcial declarada | Pruebas de permisos, propiedad, borradores, inventario y eliminación coordinada |
| 15.4-15.6 | Selector y endpoint existentes | Pruebas de contenido/tamaño/nombres, reinicio y fallback de imagen |
| 16.5-16.6 | Limpieza y backups documentados | Verificación de preservación y reejecución segura del seed/catálogo |
| 17.1 | Cambios y specs existentes, ahora más trazables | Revisar que proposal/design/specs reflejen solo evidencia comprobable |
| 17.4-17.5 | Sin registro de aceptación integral | Ejecutar recorrido manual por rol y registrar resultados |
| 17.7-17.8 | Documentación/contraste incompletos | Completar documentos y comparación contra enunciado |
| 17.9 | Auditoría actual ejecutó strict y `git diff --check` antes de estos cambios | Repetir validación al finalizar cambios de Etapa I y registrar salida |
| 17.10-17.11 | Restricción vigente: no archivar, commit ni push | Mantener pendientes hasta autorización y verificaciones completas |
| 17.12 | CI revisada, sin evidencia de ejecución final específica | Ejecutar/verificar integración continua autorizada |

## Decisión de estado

No se marca ninguna tarea pendiente como completa mediante esta matriz. La tarea 4.4 de Etapa II permanece explícitamente pendiente, sin cambios.