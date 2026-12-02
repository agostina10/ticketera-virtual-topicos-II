# Spec Delta

## Purpose

Permitir que cada cliente consulte las compras confirmadas asociadas a su cuenta.

## ADDED Requirements

### Requirement: Historial privado del cliente
El sistema MUST devolver únicamente las operaciones y entradas confirmadas del cliente autenticado, con datos suficientes para verificar cada compra.

#### Scenario: Consulta con compras
- **GIVEN** el cliente inició sesión y tiene compras confirmadas
- **WHEN** consulta su historial
- **THEN** recibe evento, fecha de compra, asiento o zona, cantidad, precio unitario cuando esté almacenado, total y operación agrupada

#### Scenario: Consulta sin compras
- **GIVEN** el cliente inició sesión y no tiene compras
- **WHEN** consulta su historial
- **THEN** recibe una respuesta vacía y explícita

#### Scenario: Consulta sin autenticación
- **GIVEN** no existe un JWT válido
- **WHEN** se solicita el historial
- **THEN** el sistema rechaza la consulta

#### Scenario: Historial de operación con varias entradas
- **GIVEN** una operación confirmada contiene varias butacas o entradas generales
- **WHEN** el cliente consulta el historial o la confirmación
- **THEN** ve cada entrada y el total de la operación sin duplicar la compra al refrescar

#### Scenario: Historial de cliente diferente
- **GIVEN** un cliente solicita el historial de otro usuario
- **WHEN** intenta cambiar el identificador de cliente en la petición
- **THEN** el sistema devuelve únicamente sus propias compras o rechaza la petición

#### Scenario: Compra histórica sin precio guardado
- **GIVEN** una compra anterior no conserva un precio unitario
- **WHEN** se presenta en el historial
- **THEN** el sistema conserva sus datos y señala el importe histórico como no disponible, sin calcularlo desde el precio actual
