# Compra de tickets

## ADDED Requirements

### Requirement: Compra de entradas
El sistema MUST permitir que los clientes compren
entradas para eventos publicados.

#### Scenario: Compra de entrada
- **WHEN** un cliente solicita comprar una entrada disponible
- **THEN** el sistema registra la compra

### Requirement: Entradas numeradas y no numeradas
El sistema MUST permitir la compra de entradas
numeradas y no numeradas.

#### Scenario: Compra de entrada numerada
- **WHEN** un cliente selecciona un asiento disponible
- **THEN** el sistema registra la entrada asociada al asiento

#### Scenario: Compra de entrada no numerada
- **WHEN** un cliente solicita una entrada general disponible
- **THEN** el sistema registra la entrada sin asignar un asiento

### Requirement: Prevención de doble venta
El sistema MUST impedir que una misma entrada
se venda a más de un cliente.

#### Scenario: Compra simultánea
- **WHEN** dos clientes intentan comprar la misma entrada
- **THEN** el sistema permite una sola venta
  y rechaza la compra duplicada

### Requirement: Idempotencia de compra
El sistema MUST evitar compras duplicadas cuando
se repite una misma solicitud.

#### Scenario: Solicitud repetida
- **WHEN** un cliente repite una solicitud de compra
  con el mismo identificador de operación
- **THEN** el sistema no genera una segunda compra