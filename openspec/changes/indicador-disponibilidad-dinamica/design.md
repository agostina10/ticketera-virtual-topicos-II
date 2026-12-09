# Design

## Context

Ver `proposal.md` para la motivación. Ventas posee asientos numerados y zonas de admisión general; su endpoint batch actual solo expone booleanos. Gateway compone tanto el catálogo público como las recomendaciones y ya revalida la disponibilidad al recomponer. La tarjeta de evento del mockup es compartida por ambas superficies.

## Goals / Non-Goals

**Goals:**
- Derivar en Ventas una cantidad vendible consolidada por evento sin cambiar el esquema PostgreSQL.
- Ampliar el contrato batch de forma aditiva y conservar su booleano actual.
- Mantener las cantidades de las recomendaciones frescas aun cuando el ranking provenga de caché.
- Centralizar el renderizado del badge en la tarjeta existente.

**Non-Goals:**
- Reservas temporales, devoluciones, reembolsos o restauración de inventario.
- Cambiar la validación atómica de compra o usar la cantidad visual como autorización de venta.
- Cachear cantidades de inventario, incorporar dependencias o crear tablas/migraciones.

## Decisions

- **Contrato aditivo de Ventas.** La respuesta batch conservará `disponibilidad: {id: boolean}` y agregará `entradas_disponibles: {id: integer}`. Para cada ID solicitado, Ventas retornará cero y `false` cuando no exista inventario vendible. Esto evita romper consumidores booleanos; reemplazar el contrato se descarta por incompatibilidad.
- **Agregación en Ventas.** Se harán consultas batch que cuenten asientos disponibles con precio vendible y sumen `zonas.disponible` de zonas vendibles, agrupadas por evento. Gateway no accederá a PostgreSQL ni recalculará inventario, porque Ventas continúa siendo dueño de esa verdad.
- **Consistencia de booleano.** Ventas deriva el booleano de `cantidad > 0`, de modo que ambas representaciones no divergen. Se descartó mantener dos reglas independientes por introducir estados contradictorios.
- **Propagación y validación estricta en Gateway.** Catálogo y recomendaciones solo expondrán una cantidad cuando el mapa de Ventas contenga un entero no negativo para el ID. Una respuesta ausente, inválida o no correlacionable se trata como fallo de dependencia, sin fabricar disponibilidad.
- **Caché sin cantidades.** El ranking cacheado puede conservar eventos candidatos, pero cada respuesta —incluidos los aciertos— consulta Ventas, elimina cantidades cero y sobrescribe `entradas_disponibles`. Se descarta cachear cantidades con TTL porque haría visibles valores obsoletos justo después de una compra.
- **Badge compartido.** El renderer `tarjetaEvento(...)` decide el texto y la clase únicamente a partir de una cantidad entera no negativa: `>5` verde, `2..5` y `1` advertencia, `0` rojo. Si falta o es inválida, no se muestra badge cuantitativo. Se descarta inferir valores desde el booleano porque produciría cifras ficticias.

## Risks / Trade-offs

- **Lectura adicional de Ventas en aciertos de caché** → el lote consulta todos los IDs en una única solicitud y conserva los timeouts/fallos explícitos existentes.
- **Compra concurrente tras la lectura** → el badge es informativo; Ventas conserva la transacción atómica y la validación definitiva de compra.
- **Datos de inventario históricos/inválidos** → la agregación solo cuenta condiciones vendibles y normaliza la ausencia a cero por evento solicitado.
- **Futuros reembolsos** → cuando una devolución restaure el inventario en Ventas, la siguiente lectura lo reflejará; la ruta futura deberá invalidar la caché de recomendaciones pertinente en Gateway.

## Migration Plan

1. Desplegar Ventas con el campo aditivo y verificar que consumidores booleanos sigan funcionando.
2. Desplegar Gateway para propagar y revalidar cantidades; ante rollback de Gateway, el campo adicional de Ventas es ignorado de forma segura.
3. Desplegar el frontend para usar las cantidades cuando estén presentes y omitir el badge cuantitativo cuando no lo estén.
4. No se requieren migraciones, transformaciones de datos ni ventanas de mantenimiento.