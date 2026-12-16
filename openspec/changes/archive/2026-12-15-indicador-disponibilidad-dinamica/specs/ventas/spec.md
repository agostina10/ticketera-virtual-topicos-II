# Spec Delta

## ADDED Requirements

### Requirement: Disponibilidad cuantitativa por lote
Ventas MUST devolver, para cada identificador solicitado en su consulta batch de disponibilidad, la cantidad entera no negativa de entradas vendibles y un booleano de disponibilidad consistente con que esa cantidad sea mayor que cero.

#### Scenario: Inventario mixto disponible
- **WHEN** se consulta un lote que incluye asientos disponibles y unidades disponibles de una o más zonas con precio vendible
- **THEN** Ventas devuelve para cada evento la suma de ambas fuentes en `entradas_disponibles` y el valor correspondiente en `disponibilidad`

#### Scenario: Evento sin inventario vendible
- **WHEN** se consulta un identificador sin asientos o zonas vendibles disponibles, incluido un evento que no posee inventario
- **THEN** Ventas devuelve cantidad cero y disponibilidad `false` para ese identificador

#### Scenario: Inventario no vendible
- **WHEN** asientos o zonas disponibles no cumplen las condiciones de venta por no tener precio unitario vendible
- **THEN** Ventas no los cuenta como entradas disponibles ni los usa para marcar el evento como disponible

#### Scenario: Compatibilidad del consumidor booleano
- **WHEN** un consumidor existente lee la respuesta batch de disponibilidad
- **THEN** el mapa `disponibilidad` mantiene su forma y sus valores booleanos, además del nuevo mapa `entradas_disponibles`