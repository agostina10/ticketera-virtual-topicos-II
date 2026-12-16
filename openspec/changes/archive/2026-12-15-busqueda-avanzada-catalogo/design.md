## Contexto

Actualmente, el catálogo recibe desde la API la cantidad de
entradas disponibles para cada evento. Se busca mejorar la
búsqueda de eventos y la forma en que se muestran los resultados.

## Objetivos

- Incorporar filtro de disponibilidad de entradas.
- Establecer la ciudad como campo obligatorio para realizar
  una búsqueda.
- Permitir combinar los distintos filtros de búsqueda.
- Ordenar los eventos de mayor a menor cantidad de entradas
  disponibles.
- Mostrar eventos agotados al final del catálogo.
- Incorporar la opción de limpiar los filtros.
- Mantener el diseño actual de la pantalla.

## Fuera del alcance

- Incorporar filtros por precio y horario.
- Modificar la API o la estructura de la base de datos.

## Decisiones de implementación

- Realizar el filtrado por disponibilidad y el ordenamiento
  de los eventos mediante JavaScript.
- Validar que el usuario haya seleccionado una ciudad antes
  de realizar una búsqueda.
- Mostrar todos los eventos al ingresar al catálogo.
- Actualizar el contador según la cantidad de eventos que
  coincidan con los filtros seleccionados.
- Restablecer todos los campos al presionar el botón
  Limpiar filtros.
- Utilizar la información que proporciona actualmente la API,
  sin realizar modificaciones en PostgreSQL.

## Aspectos a verificar

- El funcionamiento de los filtros de manera individual
  y combinada.
- La selección obligatoria de la ciudad.
- El ordenamiento de los eventos según la disponibilidad.
- La ubicación de los eventos agotados al final del catálogo.
- La actualización de los eventos.
- El funcionamiento del botón Limpiar filtros.
- La correcta visualización en distintos tamaños de pantalla.