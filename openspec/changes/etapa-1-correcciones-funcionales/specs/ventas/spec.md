# Spec Delta

## MODIFIED Requirements

### Requirement: Inventario de tickets por evento
Ventas MUST mantener asientos y zonas por evento, incluyendo disponibilidad y precios unitarios persistidos, y evitar inventario duplicado dentro del evento.

#### Scenario: Se registra inventario para un evento
- **GIVEN** se crea un evento sin inventario previo
- **WHEN** una solicitud autorizada registra asientos o zonas
- **THEN** Ventas guarda disponibilidad y precios iniciales independientes

#### Scenario: Se reintenta un registro de inventario idéntico
- **GIVEN** el inventario solicitado coincide con el existente
- **WHEN** se repite el registro
- **THEN** devuelve confirmación sin crear duplicados

#### Scenario: Se reintenta un registro de inventario conflictivo
- **GIVEN** el inventario solicitado difiere del existente
- **WHEN** se reintenta
- **THEN** rechaza el conflicto y conserva el inventario original

### Requirement: Compra autorizada para un evento publicado
Ventas MUST permitir compras únicamente a clientes para eventos publicados y MUST calcular el precio desde el inventario persistido, sin confiar en importes enviados por el cliente.

#### Scenario: Un cliente compra para un evento publicado
- **GIVEN** el cliente está autenticado y Catálogo confirma publicación
- **WHEN** solicita disponibilidad válida
- **THEN** Ventas registra la compra y consume inventario

#### Scenario: El solicitante no es cliente
- **GIVEN** el solicitante tiene otro rol
- **WHEN** intenta comprar
- **THEN** rechaza sin modificar inventario

#### Scenario: El evento no está publicado o Catálogo no confirma su estado
- **GIVEN** el evento no está publicado o no puede confirmarse
- **WHEN** se intenta comprar
- **THEN** rechaza sin registrar compra

#### Scenario: Precio persistido de una butaca
- **GIVEN** una butaca disponible tiene precio asignado en Ventas
- **WHEN** el cliente solicita comprarla
- **THEN** Ventas registra el precio unitario persistido como importe cobrado

#### Scenario: Butaca histórica sin precio asignado
- **GIVEN** una butaca histórica no tiene un precio persistido
- **WHEN** el cliente intenta comprarla
- **THEN** Ventas rechaza la compra sin cambiar su disponibilidad ni registrar una compra

#### Scenario: Precio de acceso general
- **GIVEN** una zona disponible tiene precio unitario persistido
- **WHEN** el cliente solicita una cantidad de entradas generales
- **THEN** Ventas valida la cantidad y registra cada entrada al precio persistido de la zona

### Requirement: Disponibilidad y compra atómicas
Ventas MUST confirmar el cambio de inventario y todas las entradas de una operación dentro de una única transacción PostgreSQL.

#### Scenario: Solicitudes concurrentes compiten por un asiento
- **GIVEN** dos clientes solicitan el mismo asiento disponible
- **WHEN** llegan simultáneamente
- **THEN** una compra se confirma y la otra se rechaza

#### Scenario: Solicitudes concurrentes compiten por la última unidad de una zona
- **GIVEN** dos clientes solicitan la última unidad de una zona
- **WHEN** llegan simultáneamente
- **THEN** una compra se confirma y la disponibilidad no es negativa

#### Scenario: Compra multi-asiento todo o nada
- **GIVEN** una operación solicita varios asientos y al menos uno deja de estar disponible
- **WHEN** Ventas confirma la operación
- **THEN** revierte toda la operación y no vende ninguno de los asientos solicitados

#### Scenario: Compra general de varias unidades
- **GIVEN** una zona tiene menos unidades disponibles que la cantidad solicitada
- **WHEN** se procesa la compra
- **THEN** se rechaza sin crear compras ni reducir la disponibilidad

### Requirement: Operación de compra idempotente
Ventas MUST deduplicar cada operación agrupada por cliente y `operation_id`, incluyendo el conjunto de entradas o la cantidad solicitada.

#### Scenario: El mismo cliente repite una operación idéntica
- **GIVEN** el cliente repite la misma operación válida con todas sus entradas
- **WHEN** reutiliza operation_id
- **THEN** devuelve el resultado completo existente sin consumir inventario de nuevo

#### Scenario: El mismo cliente reutiliza un identificador de operación con datos distintos
- **GIVEN** el cliente reutiliza operation_id con evento, asiento, zona o cantidad diferentes
- **WHEN** realiza la solicitud
- **THEN** rechaza sin alterar la compra original

#### Scenario: Clientes distintos usan el mismo identificador de operación
- **GIVEN** dos clientes usan el mismo operation_id
- **WHEN** realizan solicitudes válidas independientes
- **THEN** Ventas procesa cada compra por su propio cliente

#### Scenario: Mismo asiento con orden distinto en reintento
- **GIVEN** el cliente repite la misma selección de asientos en distinto orden
- **WHEN** reenvía la operación con el mismo operation_id
- **THEN** Ventas reconoce la misma operación y devuelve las compras existentes

## ADDED Requirements

### Requirement: Consulta pública de inventario
Ventas MUST informar asientos disponibles y ocupados, filas, categorías de precio, precios unitarios y disponibilidad y precio de zonas antes de confirmar una compra.

#### Scenario: Consulta de evento disponible
- **GIVEN** existe un evento publicado con inventario
- **WHEN** el frontend solicita el inventario
- **THEN** recibe estados individuales, precios persistidos y cantidades disponibles actuales

#### Scenario: Consulta tras una compra
- **GIVEN** una compra confirmó y cambió el inventario
- **WHEN** se recarga la página
- **THEN** el inventario mostrado refleja el estado persistido

#### Scenario: Inventario numerado por filas
- **GIVEN** se consulta el inventario numerado de demostración
- **WHEN** Ventas responde
- **THEN** expone ocho asientos por fila A, B y C con sus etiquetas, estados y precios de ARS 500, ARS 390 y ARS 150 respectivamente

### Requirement: Consulta de compras por usuario
Ventas MUST asociar compras confirmadas al cliente autenticado y permitir su consulta.

#### Scenario: Consulta del historial
- **GIVEN** el cliente autenticado tiene compras confirmadas
- **WHEN** consulta su historial
- **THEN** Ventas devuelve únicamente sus compras

### Requirement: Precio cobrado e historial de la operación
Ventas MUST conservar el precio unitario cobrado y la relación de cada entrada con su operación para permitir confirmación e historial verificables.

#### Scenario: Persistir compra nueva
- **GIVEN** una operación de compra es confirmada
- **WHEN** Ventas registra sus entradas
- **THEN** persiste precio unitario y datos suficientes para devolver el total exacto de la operación

#### Scenario: Compras históricas sin precio almacenado
- **GIVEN** una compra existente precede a la persistencia de precios
- **WHEN** se consulta el historial
- **THEN** Ventas conserva la compra y no inventa un importe histórico que no esté almacenado

#### Scenario: Inventario histórico sin mapeo seguro
- **GIVEN** un asiento existente no coincide con la distribución conocida A1-A24
- **WHEN** se aplica la migración de precios
- **THEN** Ventas conserva su identificador, nombre, estado y compras, deja nulos los nuevos metadatos no verificables y no permite venderlo hasta que tenga un precio asignado

### Requirement: Inventario numerado configurable
Ventas MUST admitir asientos estructurados con nombre, fila, posición, categoría y precio positivo, preservar compatibilidad histórica y garantizar unicidad por evento y ubicación.

#### Scenario: Distribución nueva
- **GIVEN** se configura una distribución de 1 a 100 filas y 1 a 100 asientos por fila
- **WHEN** se registra inventario estructurado válido
- **THEN** persiste todas las ubicaciones y precios explícitos

#### Scenario: Precio único
- **GIVEN** se configura un precio único positivo
- **WHEN** se registra inventario
- **THEN** cada asiento recibe ese precio

#### Scenario: Precios diferenciados
- **GIVEN** se configuran precios positivos por ubicación
- **WHEN** se registra inventario
- **THEN** persiste la categoría y precio de cada asiento

#### Scenario: Ubicación duplicada
- **GIVEN** se repite una fila y posición dentro del evento
- **WHEN** se registra inventario
- **THEN** rechaza sin cambios parciales

#### Scenario: Migración compatible
- **GIVEN** existen asientos y compras previas
- **WHEN** se aplica una nueva migración de restricciones
- **THEN** preserva IDs, nombres, estados, importes y metadatos históricos sin inferir datos faltantes

### Requirement: Gestión segura de inventario de borradores
Ventas MUST permitir modificar o retirar inventario solo tras validar autorización, estado de borrador y ausencia de compras, con protección frente a operaciones concurrentes.

#### Scenario: Inventario editable
- **GIVEN** el borrador autorizado no tiene compras
- **WHEN** se solicita reemplazar inventario
- **THEN** valida y persiste el cambio de forma atómica

#### Scenario: Inventario con compras
- **GIVEN** existen compras asociadas
- **WHEN** se solicita eliminar o reemplazar inventario
- **THEN** rechaza sin alterar compras ni disponibilidad
