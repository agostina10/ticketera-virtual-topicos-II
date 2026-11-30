# Compra de tickets Specification

## Purpose

Define la adquisición de entradas numeradas y generales, evitando ventas duplicadas y solicitudes repetidas.

## Requirements

### Requirement: Compra de entradas
El sistema MUST permitir que los clientes compren
entradas para eventos publicados.

#### Scenario: Compra de entrada
- **WHEN** un cliente solicita comprar una entrada disponible
- **THEN** el sistema registra la compra

#### Scenario: Usuario no cliente intenta comprar
- **WHEN** un usuario con rol administrador o event_owner solicita comprar una entrada
- **THEN** el sistema rechaza la compra

#### Scenario: Compra para evento no publicado
- **WHEN** un cliente solicita comprar una entrada para un evento en estado borrador
- **THEN** el sistema rechaza la compra

### Requirement: Entradas numeradas y no numeradas
El sistema MUST permitir la compra de entradas
numeradas y no numeradas.

#### Scenario: Compra de entrada numerada
- **WHEN** un cliente selecciona un asiento disponible de un evento publicado
- **THEN** el sistema registra una entrada asociada a ese asiento

#### Scenario: Compra con asiento ocupado
- **WHEN** un cliente selecciona un asiento que ya fue vendido
- **THEN** el sistema rechaza la compra

#### Scenario: Compra de entrada no numerada
- **WHEN** un cliente solicita una entrada general disponible de una zona
- **THEN** el sistema registra la entrada sin asignar un asiento
  y reduce en uno la disponibilidad de la zona

#### Scenario: Compra con zona agotada
- **WHEN** un cliente solicita una entrada general de una zona sin disponibilidad
- **THEN** el sistema rechaza la compra

### Requirement: Prevención de doble venta
El sistema MUST impedir que una misma entrada
se venda a más de un cliente.

#### Scenario: Compra simultánea
- **WHEN** dos clientes intentan comprar la misma entrada
- **THEN** el sistema permite una sola venta
  y rechaza la compra duplicada

#### Scenario: Compra simultánea de la última unidad de una zona
- **WHEN** dos clientes intentan comprar la última entrada disponible de una zona
- **THEN** el sistema permite una sola venta
  y rechaza la compra duplicada

### Requirement: Idempotencia de compra
El sistema MUST evitar compras duplicadas cuando
se repite una misma solicitud.

#### Scenario: Solicitud repetida
- **WHEN** un cliente repite una solicitud de compra
  con el mismo `operation_id`
- **THEN** el sistema devuelve el resultado de la compra existente
  sin generar una segunda compra

#### Scenario: Operaciones diferentes de un mismo cliente
- **WHEN** un cliente utiliza identificadores `operation_id` diferentes
  para solicitudes de compra válidas
- **THEN** el sistema registra cada compra independientemente
  si existe disponibilidad

#### Scenario: Un identificador reutilizado por otro cliente
- **WHEN** dos clientes utilizan el mismo valor de `operation_id`
- **THEN** el sistema permite que cada cliente procese su propia operación
  porque la unicidad del identificador es por cliente

#### Scenario: Operación reutilizada con datos diferentes
- **WHEN** un cliente reutiliza su `operation_id` con datos de compra diferentes
- **THEN** el sistema rechaza la solicitud
