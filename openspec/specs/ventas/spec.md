# Ventas Specification

## Purpose

Define cómo Ventas administra el inventario de tickets y procesa compras autorizadas, atómicas e idempotentes.

## Requirements

### Requirement: Inventario de tickets por evento
Ventas MUST mantener los asientos y la capacidad de las zonas de cada evento, y evitar identificadores de inventario duplicados dentro del evento.

#### Scenario: Se registra inventario para un evento
- **WHEN** una solicitud interna autorizada registra asientos o zonas para un evento
- **THEN** Ventas guarda el inventario solicitado con todos los asientos y la capacidad de zona inicialmente disponibles

#### Scenario: Se reintenta un registro de inventario idéntico
- **WHEN** se repite el registro de inventario de un evento con datos idénticos
- **THEN** Ventas confirma el inventario existente sin crear asientos ni zonas duplicados

#### Scenario: Se reintenta un registro de inventario conflictivo
- **WHEN** se repite el registro de inventario de un evento con datos diferentes
- **THEN** Ventas rechaza el conflicto y conserva el inventario existente

### Requirement: Compra autorizada para un evento publicado
Ventas MUST permitir compras de una entrada únicamente a clientes y solo cuando Catálogo confirme que el evento está publicado.

#### Scenario: Un cliente compra para un evento publicado
- **WHEN** un cliente solicita un asiento disponible o una unidad disponible de una zona para un evento publicado
- **THEN** Ventas registra la compra y consume el inventario correspondiente

#### Scenario: El solicitante no es cliente
- **WHEN** un usuario autenticado con otro rol solicita una compra
- **THEN** Ventas rechaza la solicitud sin cambiar el inventario

#### Scenario: El evento no está publicado o Catálogo no confirma su estado
- **WHEN** se solicita comprar para un evento sin publicar o Catálogo no puede confirmar la publicación
- **THEN** Ventas rechaza la solicitud sin registrar la compra ni cambiar el inventario

### Requirement: Disponibilidad y compra atómicas
Ventas MUST actualizar el inventario y registrar la compra atómicamente dentro de su propia transacción PostgreSQL.

#### Scenario: Solicitudes concurrentes compiten por un asiento
- **WHEN** dos clientes solicitan simultáneamente el mismo asiento numerado
- **THEN** una compra tiene éxito y la otra se rechaza sin crear una segunda venta

#### Scenario: Solicitudes concurrentes compiten por la última unidad de una zona
- **WHEN** dos clientes solicitan simultáneamente la última unidad disponible de una zona
- **THEN** una compra tiene éxito y la otra se rechaza sin que la disponibilidad sea negativa

### Requirement: Operación de compra idempotente
Ventas MUST deduplicar solicitudes de compra por `(cliente_id, operation_id)`.

#### Scenario: El mismo cliente repite una operación idéntica
- **WHEN** un cliente repite una compra con el mismo `operation_id`, evento y selector de inventario
- **THEN** Ventas devuelve la compra existente sin consumir inventario ni crear otra compra

#### Scenario: El mismo cliente reutiliza un identificador de operación con datos distintos
- **WHEN** un cliente reutiliza un `operation_id` con un evento, asiento o zona diferente
- **THEN** Ventas rechaza la solicitud y conserva la compra original

#### Scenario: Clientes distintos usan el mismo identificador de operación
- **WHEN** dos clientes usan el mismo `operation_id` en solicitudes válidas independientes
- **THEN** Ventas procesa cada solicitud independientemente, sujeto a la disponibilidad del inventario
