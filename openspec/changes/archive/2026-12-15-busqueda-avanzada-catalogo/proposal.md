## Why

Mejorar la búsqueda de eventos del catálogo, facilitar el uso
de los filtros y mostrar los eventos según la cantidad de
entradas disponibles.

## What Changes

- Establecer la ciudad como campo obligatorio para realizar
  una búsqueda.
- Mostrar todos los eventos al ingresar al catálogo.
- Permitir combinar los filtros de búsqueda existentes.
- Incorporar una casilla de disponibilidad desmarcada por defecto.
- Mostrar solamente los eventos con entradas disponibles
  cuando se marque la casilla.
- Mostrar también los eventos agotados cuando la casilla
  esté desmarcada.
- Ordenar los eventos de mayor a menor cantidad de entradas
  disponibles.
- Mostrar los eventos agotados al final del catálogo.
- Incorporar un botón Limpiar filtros que restablezca
  todos los campos.
- Actualizar el contador según los resultados de la búsqueda.
- Mantener los colores, las tipografías y el diseño actual.

## Capabilities

### New Capabilities

- `busqueda-avanzada-catalogo`: búsqueda con ciudad obligatoria,
  filtro de disponibilidad, ordenamiento de eventos y
  limpieza de filtros.

### Modified Capabilities

Ninguna.

## Impact

- Frontend: mockups/index.html , si es necesario,
  mockups/styles.css.
- No se realizan cambios en las API ni en PostgreSQL.
- Los cambios en las recomendaciones se documentan por separado.
- No se incorporan filtros por precio, horario ni eventos gratuitos.