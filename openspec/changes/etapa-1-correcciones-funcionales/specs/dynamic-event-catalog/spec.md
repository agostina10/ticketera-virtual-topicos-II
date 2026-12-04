# Spec Delta

## Purpose

Exponer eventos publicados con datos reales, búsqueda combinable y detalle disponible para todas las publicaciones.

## ADDED Requirements

### Requirement: Datos completos del evento publicado
El catálogo MUST obtener del backend todos los eventos publicados y devolver identificador, nombre, descripción, categoría de origen, ciudad, lugar, fecha y horario, precio, imagen, modalidad y disponibilidad actual.

#### Scenario: Consulta de catálogo
- **GIVEN** existen eventos publicados con inventario disponible o agotado
- **WHEN** un cliente consulta el catálogo
- **THEN** recibe todos los eventos publicados, sus datos y el estado de disponibilidad actualizado

#### Scenario: Consulta sin disponibilidad
- **GIVEN** un evento publicado quedó sin inventario
- **WHEN** aparece en el catálogo
- **THEN** se identifica como agotado, permite consultar su detalle y no permite confirmar una compra

### Requirement: Filtros de catálogo
El catálogo MUST permitir filtrar por nombre, ciudad, categoría y fecha, individualmente o en combinación.

#### Scenario: Filtros con resultados
- **GIVEN** existen eventos publicados
- **WHEN** el cliente aplica uno o varios filtros
- **THEN** recibe solo eventos que coinciden con todos los criterios

#### Scenario: Filtros sin resultados
- **GIVEN** ningún evento coincide con los criterios
- **WHEN** el cliente aplica los filtros
- **THEN** el sistema informa claramente que no existen resultados

#### Scenario: Filtrar etiquetas de música equivalentes
- **GIVEN** algunos eventos conservan `Música` y otros `Música en vivo` según sus afiches
- **WHEN** el cliente selecciona el filtro unificado `Música en vivo`
- **THEN** aparecen ambos grupos y las etiquetas individuales de los eventos no se modifican

### Requirement: Detalle público por identificador
Cada evento publicado MUST tener una URL o ruta de detalle que use su identificador único.

#### Scenario: Evento publicado existente
- **GIVEN** el identificador corresponde a un evento publicado
- **WHEN** el cliente consulta su detalle
- **THEN** recibe los datos y disponibilidad del evento seleccionado

#### Scenario: Evento inexistente o no publicado
- **GIVEN** el identificador no existe o pertenece a un borrador
- **WHEN** se consulta su detalle
- **THEN** el sistema devuelve una respuesta de no encontrado

### Requirement: Presentación íntegra de afiches
El frontend MUST mostrar los afiches originales completos y mantener sus proporciones.

#### Scenario: Afiche asociado a un evento
- **GIVEN** el evento publicado tiene una imagen asociada
- **WHEN** se presenta en el catálogo o detalle
- **THEN** la imagen se muestra completa, sin recorte ni deformación y con texto alternativo del evento

### Requirement: Presentación de afiches y precios reales
El catálogo MUST mostrar afiches persistidos o imagen predeterminada y precios coherentes con el inventario disponible.

#### Scenario: Afiche nuevo
- **GIVEN** un evento publicado tiene un afiche cargado
- **WHEN** se consulta catálogo o detalle
- **THEN** se muestra completo sin deformación

#### Scenario: Precio variable
- **GIVEN** el inventario disponible tiene distintos precios
- **WHEN** se muestra el evento
- **THEN** se presenta el mínimo disponible real y no un precio fijo de demostración
