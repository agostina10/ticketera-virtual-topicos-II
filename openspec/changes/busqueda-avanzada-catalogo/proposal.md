## Why

Mejorar la busqueda de eventos del catalogo y facilitar el restablecimiento de los filtros existentes.

## What Changes

- Incorporar una casilla de disponibilidad desmarcada por defecto.
- Mostrar solamente eventos con entradas disponibles cuando se marque la casilla.
- Mostrar tambien los eventos agotados cuando la casilla este desmarcada.
- Incorporar un boton Limpiar filtros que restablezca todos los campos.
- Actualizar el contador segun los resultados filtrados.
- Mantener los filtros actuales, colores, tipografias y estetica.

## Capabilities

### New Capabilities

- `busqueda-avanzada-catalogo`: filtrado por disponibilidad y restablecimiento de filtros.

### Modified Capabilities

Ninguna.

## Impact

- Frontend: mockups/index.html y, si es necesario, mockups/styles.css.
- Sin cambios en las API ni en PostgreSQL.
- Sin cambios en las recomendaciones.
- No se incorporan filtros por precio, horario ni eventos gratuitos.
