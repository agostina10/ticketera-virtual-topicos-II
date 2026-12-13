## ADDED Requirements

### Requirement: Filtro de disponibilidad
El catalogo SHALL permitir filtrar eventos por disponibilidad.

#### Scenario: Casilla desmarcada
- **WHEN** la casilla esta desmarcada
- **THEN** se muestran todos los eventos que coinciden con los filtros existentes, incluidos los agotados.

#### Scenario: Casilla marcada
- **WHEN** el usuario marca la casilla
- **THEN** se muestran solo eventos con entradas disponibles y se actualiza el contador.

### Requirement: Limpiar filtros
El catalogo SHALL permitir restablecer todos los filtros.

#### Scenario: Restablecimiento
- **WHEN** el usuario pulsa Limpiar filtros
- **THEN** se restablecen nombre, ciudad, fecha, categoria y disponibilidad, y se recarga el catalogo.
