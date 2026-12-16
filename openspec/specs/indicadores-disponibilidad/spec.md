# indicadores-disponibilidad Specification

## Purpose

Define indicadores visuales confiables para comunicar la disponibilidad actual de entradas en cada tarjeta de evento.

## Requirements

### Requirement: Badge de disponibilidad cuantitativa
La interfaz MUST mostrar en la tarjeta de cada evento con una cantidad válida un badge que exprese disponibilidad normal, últimas entradas o agotamiento según la cantidad recibida.

#### Scenario: Disponibilidad normal
- **WHEN** una tarjeta recibe una cantidad mayor que cinco
- **THEN** muestra el texto `Entradas disponibles` con el estado visual verde

#### Scenario: Últimas entradas
- **WHEN** una tarjeta recibe una cantidad entre dos y cinco inclusive
- **THEN** muestra el texto `¡Últimas N entradas!` con el estado visual amarillo o naranja

#### Scenario: Última entrada
- **WHEN** una tarjeta recibe una cantidad igual a uno
- **THEN** muestra el texto `¡Última entrada!` con el estado visual amarillo o naranja

#### Scenario: Evento agotado
- **WHEN** una tarjeta recibe una cantidad igual a cero
- **THEN** muestra el texto `Entradas agotadas` con el estado visual rojo

#### Scenario: Cantidad desconocida o inválida
- **WHEN** una tarjeta no recibe una cantidad entera no negativa confiable
- **THEN** no muestra una cantidad ni infiere un estado cuantitativo de disponibilidad
