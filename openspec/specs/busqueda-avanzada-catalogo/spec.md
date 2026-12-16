# busqueda-avanzada-catalogo Specification

## Purpose
Permitir la busqueda y el filtrado de eventos mediante criterios de ciudad, nombre, categoria, fecha y disponibilidad.

## Requirements

### Requirement: Filtro de disponibilidad
El catálogo SHALL permitir filtrar los eventos según
la disponibilidad de entradas.

#### Scenario: Casilla desmarcada
- **WHEN** la casilla está desmarcada
- **THEN** se muestran todos los eventos que coinciden
  con los filtros seleccionados, incluidos los agotados.

#### Scenario: Casilla marcada
- **WHEN** el usuario marca la casilla
- **THEN** se muestran solamente los eventos con entradas
  disponibles y se actualiza el contador.

### Requirement: Ciudad obligatoria
El catálogo SHALL solicitar la selección de una ciudad
para realizar una búsqueda.

#### Scenario: Búsqueda sin seleccionar una ciudad
- **WHEN** el usuario intenta realizar una búsqueda
  sin seleccionar una ciudad
- **THEN** se muestra un mensaje solicitando que
  seleccione una ciudad.

#### Scenario: Búsqueda con una ciudad seleccionada
- **WHEN** el usuario selecciona una ciudad y realiza
  una búsqueda
- **THEN** se muestran los eventos que coinciden con
  la ciudad y los demás filtros seleccionados.

#### Scenario: Ingreso al catálogo
- **WHEN** el usuario ingresa al catálogo
- **THEN** se muestran todos los eventos publicados
  sin necesidad de seleccionar una ciudad.

### Requirement: Ordenamiento de eventos
El catálogo SHALL ordenar los eventos de mayor a menor
cantidad de entradas disponibles.

#### Scenario: Visualización de eventos
- **WHEN** se muestran los eventos del catálogo
- **THEN** los eventos con mayor cantidad de entradas
  disponibles aparecen primero.

#### Scenario: Eventos agotados
- **WHEN** los resultados incluyen eventos agotados
- **THEN** estos aparecen al final del catálogo.

### Requirement: Limpiar filtros
El catálogo SHALL permitir restablecer todos los filtros.

#### Scenario: Restablecimiento de filtros
- **WHEN** el usuario presiona el botón Limpiar filtros
- **THEN** se restablecen los campos nombre, ciudad,
  fecha, categoría y disponibilidad, se muestran todos
  los eventos publicados y se actualiza el contador.
