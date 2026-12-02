# Design

## Context

La aplicación tiene Gateway, Catálogo y Ventas con PostgreSQL, JWT, transacciones e idempotencia. El registro y el catálogo ya consumen APIs desde los mockups; la pantalla de compra solo admite una selección y Ventas no almacena precios de asientos o zonas. El inventario numerado previo utiliza nombres A1-A24 y puede tener compras asociadas. Se conservan los 15 eventos de demostración existentes y las etiquetas originales de sus afiches.

## Goals / Non-Goals

**Goals:**
- Aplicar permisos por rol en backend y presentar navegación acorde a la sesión.
- Conservar los eventos anteriores e incorporar los 20 eventos cotejados con sus afiches.
- Mantener en PostgreSQL los precios, la disponibilidad y los importes cobrados.
- Confirmar compras múltiples de forma transaccional e idempotente.
- Ejecutar pruebas solo contra las tres bases aisladas y facilitar una demostración mediante un script PowerShell.

**Non-Goals:**
- Cambiar la estética existente, incorporar pagos externos o crear servicios nuevos.
- Eliminar o renombrar asientos con referencias a compras.
- Ejecutar nuevas migraciones o seeds sobre las bases actuales sin autorización expresa.
- Iniciar Etapa II, Etapa III o instalar Docker, Redis u Ollama.

## Decisions

- **Autorización:** Gateway valida JWT y permisos en cada operación protegida. Los organizadores solo gestionan sus propios eventos; administradores gestionan usuarios y eventos globalmente. La UI oculta navegación no autorizada, pero no sustituye la validación del backend. El registro público siempre asigna `cliente`.
- **Errores de registro:** conservar códigos y respuestas de API; convertir errores de validación estructurados en mensajes de campo legibles en el frontend, sin concatenar objetos crudos.
- **Categorías:** mantener en cada evento la etiqueta exacta de su afiche (`Música` o `Música en vivo`) y mapear ambas a un solo filtro `Música en vivo`. Así se conserva la fuente sin duplicar la categoría de búsqueda.
- **Precios e inventario:** Ventas es autoridad para disponibilidad y precio. Cada asiento tendrá fila, posición, categoría y precio persistidos; cada zona general tendrá precio unitario. El navegador presenta esos valores, pero el backend los vuelve a validar y guarda el precio cobrado.
- **Asientos existentes:** usar una migración aditiva con columnas de presentación, preservando IDs, nombres y estados. Solo los grupos completos A1-A24 reciben posiciones A1-A8, B1-B8 y C1-C8, categorías y precios mediante campos nuevos. Para cualquier otro asiento, conservar sus datos y dejar fila, posición, categoría y precio nulos; no inferir metadatos ni permitir comprarlo hasta que tenga un precio asignado. La migración verifica las referencias de compra antes de actualizar datos existentes y no elimina ni renombra asientos.
- **Operaciones de compra:** crear una entidad de operación única por `(cliente_id, operation_id)` y conservar cada entrada como detalle relacionado. Guardar una huella canónica de la solicitud para detectar reintentos idénticos o conflictivos. Mantener el `operation_id` existente para compatibilidad; asociar compras históricas a operaciones durante el backfill y permitir precio histórico nulo cuando nunca fue almacenado.
- **Atomicidad e idempotencia:** en una sola transacción PostgreSQL validar todos los asientos o la cantidad de zona, bloquear inventario, registrar todos los detalles y consumir disponibilidad. Cualquier conflicto revierte el conjunto entero. Un reintento idéntico devuelve la operación completa sin nueva venta.
- **Compatibilidad de solicitudes:** conservar la compra de una butaca o unidad general existente; agregar selección de múltiples IDs de asiento o cantidad para zona. Ignorar cualquier precio enviado por el navegador.
- **Seed:** identificar eventos de demostración por una clave estable de evento y fecha. Insertar solo faltantes, preservar los 15 registros anteriores, compras y modalidades; no borrar ni modificar inventario conflictivo. Registrar disponibilidad e imágenes antes de publicar.
- **Inicio de demostración:** un script PowerShell carga `.env.test` sin imprimir valores, comprueba los puertos 8000, 8002, 8003 y 5500, inicia los cuatro procesos, espera health checks HTTP y detiene únicamente los procesos que él mismo inició y registró.
- **Pruebas heredadas:** usar las tres bases aisladas para las pruebas de microservicios. Mantener las pruebas del monolito excluidas hasta disponer de una base aislada con su esquema; documentar sus comandos con una guarda explícita que rechace URLs a bases actuales.

## Risks / Trade-offs

- [Compras históricas sin precio almacenado] → Mantener el importe como desconocido; no reconstruirlo con precios actuales.
- [Inventario anterior distinto de A1-A24] → Conservar IDs, nombres, estados y compras; dejar los nuevos metadatos nulos y bloquear su venta hasta asignar un precio explícito.
- [Fallo de una entrada en compra múltiple] → Ejecutar validación, registro y decremento dentro de una transacción y probar rollback en PostgreSQL.
- [Proceso o puerto ocupado durante la demostración] → Fallar antes de iniciar procesos y no detener procesos que no pertenezcan al script.
- [Pruebas heredadas usan una URL de producción/desarrollo] → Rechazar conexiones que no identifiquen la base aislada y dejar instrucciones separadas para el esquema del monolito.
- [Imágenes con proporción diferente] → Renderizar con ajuste `contain`, nunca recortar ni estirar.

## Migration Plan

1. Inspeccionar versiones, restricciones, compras y referencias de asientos en las tres bases aisladas; probar la migración aditiva desde un snapshot con inventario histórico, incluidos asientos cuyo formato no permita un mapeo seguro.
2. Aplicar las migraciones y seed únicamente a las bases `.env.test`; ejecutar concurrencia, idempotencia, regresión y pruebas de rollback.
3. Validar que el seed contiene los 35 eventos, cotejar cada uno de los 20 afiches y repetirlo para probar que no crea duplicados.
4. No conectar comandos de migración o seed a bases actuales. Si en el futuro se solicita su actualización, generar respaldo legible de cada base afectada, verificar restauración y esperar autorización explícita antes de ejecutar.
5. Mantener la change sin archivar hasta completar la verificación funcional manual desde el navegador.
