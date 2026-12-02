# Spec Delta

## Purpose

Generar recomendaciones personalizadas a partir del catálogo real y de datos de disponibilidad verificables.

## ADDED Requirements

### Requirement: Recomendaciones multiatributo
El servicio MUST considerar ciudad, categoría, preferencias, presupuesto, fecha y disponibilidad.

#### Scenario: Recomendaciones válidas
- **GIVEN** existen eventos publicados disponibles
- **WHEN** el usuario solicita recomendaciones con criterios
- **THEN** devuelve eventos que cumplen los criterios y agrega razones de coincidencia

#### Scenario: Sin coincidencias
- **GIVEN** ningún evento disponible cumple los criterios
- **WHEN** se solicitan recomendaciones
- **THEN** informa que no hay recomendaciones disponibles

### Requirement: Consulta mediante APIs
El microservicio MUST obtener catálogo y disponibilidad mediante APIs y MUST NOT leer bases ajenas directamente.

#### Scenario: Catálogo disponible
- **GIVEN** Catálogo y Ventas responden correctamente
- **WHEN** se generan recomendaciones
- **THEN** el resultado usa datos vigentes desde esas APIs

#### Scenario: Servicio externo no disponible
- **GIVEN** Catálogo o Ventas no responden
- **WHEN** se solicitan recomendaciones
- **THEN** devuelve un error explícito o un resultado vacío sin inventar eventos

### Requirement: Disponibilidad efectiva
Una recomendación MUST NOT presentarse como disponible si el inventario real está agotado.

#### Scenario: Inventario agotado
- **GIVEN** un evento tenía disponibilidad al obtener el catálogo
- **WHEN** una consulta posterior confirma agotamiento
- **THEN** el evento se excluye de las recomendaciones
