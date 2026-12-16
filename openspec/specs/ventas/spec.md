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

### Requirement: Compra despachada conserva garantías existentes
Ventas MUST procesar una solicitud despachada con la misma validación atómica e idempotente aplicada a una compra directa.

#### Scenario: Inventario ya no disponible
- **WHEN** una solicitud llega a procesamiento y su inventario ya no está disponible
- **THEN** Ventas rechaza la compra sin sobreventa y la solicitud queda resuelta como no confirmada

### Requirement: Recuperación de procesamiento interrumpido
Ventas MUST permitir reintentar una solicitud reclamada tras un fallo sin duplicar la compra ni el consumo de inventario.

#### Scenario: Worker interrumpido después del despacho
- **WHEN** un worker falla y otro recupera una solicitud no finalizada
- **THEN** el reintento devuelve o produce un único resultado de compra idempotente

### Requirement: Restauración atómica de inventario devuelto
Ventas MUST restaurar el inventario de una devolución aprobada dentro de la misma transacción que registra su aplicación.

#### Scenario: Devolución de asiento numerado
- **WHEN** se aprueba una devolución válida de una entrada con asiento
- **THEN** el asiento vuelve a estar disponible una sola vez y la devolución queda aplicada

#### Scenario: Devolución de entrada general
- **WHEN** se aprueba una devolución válida de una entrada de zona
- **THEN** la disponibilidad de la zona aumenta una sola unidad y no supera su capacidad

### Requirement: Reventa segura de asiento devuelto
Ventas MUST permitir una nueva compra de un asiento devuelto aprobado sin eliminar ni reasignar la compra histórica anterior.

#### Scenario: Asiento devuelto vuelve a venderse
- **WHEN** un asiento liberado por devolución aprobada es comprado por otro cliente
- **THEN** Ventas registra una nueva entrada y conserva ambas relaciones históricas diferenciadas

### Requirement: Aplicación idempotente de devolución
Ventas MUST deduplicar la aplicación de una devolución aprobada por su identificador único.

#### Scenario: Reintento de aplicación
- **WHEN** se reintenta aplicar una devolución ya aplicada
- **THEN** Ventas devuelve el resultado existente sin liberar inventario por segunda vez

### Requirement: Asignación activa única e historial preservado
Ventas MUST conservar cada compra histórica y garantizar que un asiento numerado tenga como máximo una compra activa. Una devolución aprobada MUST desactivar solo la asignación devuelta antes de permitir la reventa.

#### Scenario: Historial y asiento revendido
- **WHEN** se aprueba una devolución y posteriormente se vende el mismo asiento
- **THEN** existen dos compras históricas para el asiento y solo la venta más reciente permanece activa

### Requirement: Reintegros por cancelacion
Ventas MUST procesar los reintegros de las entradas activas de un evento cancelado sin eliminar las compras historicas.

#### Scenario: Cancelacion con compras activas
- **WHEN** se procesa una cancelacion administrativa autorizada
- **THEN** Ventas desactiva las entradas activas y acredita sus importes historicos

#### Scenario: Cancelacion con devolucion pendiente
- **WHEN** una entrada activa tiene una devolucion pendiente y se cancela su evento
- **THEN** el sistema resuelve la solicitud mediante el reintegro por cancelacion sin duplicar acreditaciones

#### Scenario: Reintento de cancelacion
- **WHEN** se repite una cancelacion previamente procesada
- **THEN** Ventas conserva los reintegros originales sin generar nuevas acreditaciones

#### Scenario: Compra sin precio historico
- **WHEN** una entrada que debe reintegrarse no tiene precio historico registrado
- **THEN** el sistema informa el conflicto sin inventar importes ni confirmar un reintegro incorrecto

### Requirement: Atomicidad del saldo
Ventas MUST registrar los cambios de saldo, movimientos, compras y devoluciones relacionadas dentro de transacciones consistentes.

#### Scenario: Error durante una compra o reintegro
- **WHEN** ocurre un error antes de confirmar la transaccion
- **THEN** el sistema revierte los cambios correspondientes

#### Scenario: Consumo simultaneo del saldo
- **WHEN** un cliente realiza compras concurrentes utilizando su saldo
- **THEN** Ventas impide consumir un importe superior al saldo disponible

### Requirement: Idempotencia del saldo
Ventas MUST impedir acreditaciones y consumos duplicados.

#### Scenario: Reintento de compra
- **WHEN** se repite una compra identica con el mismo operation_id
- **THEN** el sistema devuelve el resultado original sin volver a descontar saldo

#### Scenario: Reutilizacion conflictiva
- **WHEN** se reutiliza un operation_id cambiando los datos de compra o la opcion de utilizar saldo
- **THEN** el sistema rechaza la solicitud

### Requirement: Bloqueo de ventas y colas por cancelacion
Ventas MUST impedir nuevas compras y nuevos turnos para eventos cuya cancelacion se encuentra en procesamiento o confirmada.

#### Scenario: Evento cancelado con cola activa
- **WHEN** se procesa la cancelacion del evento
- **THEN** las solicitudes de cola no completadas pasan a cancelado y se conserva su historial

#### Scenario: Compra concurrente con cancelacion
- **WHEN** una compra y una cancelacion compiten por el mismo evento
- **THEN** el sistema garantiza que la compra sea rechazada o incluida en los reintegros correspondientes
