## Context
El catalogo ya recibe la disponibilidad de cada evento desde la API.

## Goals / Non-Goals
Agregar disponibilidad y limpieza de filtros. Mantener el diseno actual. No agregar filtros por precio ni horario.

## Decisions
Filtrar en JavaScript utilizando entradas_disponibles. Actualizar el contador con los resultados visibles. Restablecer todos los campos al limpiar filtros. No modificar API ni PostgreSQL.

## Risks / Trade-offs
Verificar la combinacion de filtros, el contador y la visualizacion en diferentes tamanos de pantalla.
