# Spec Delta

## MODIFIED Requirements

### Requirement: Compra de entradas
El sistema MUST permitir que clientes autenticados compren una o varias entradas para eventos publicados con disponibilidad y MUST exigir inicio de sesión antes de confirmar.

#### Scenario: Compra de entrada
- **GIVEN** existe disponibilidad real en un evento publicado
- **WHEN** un cliente confirma una entrada
- **THEN** el sistema persiste la compra

#### Scenario: Usuario sin sesión intenta confirmar
- **GIVEN** el usuario no tiene una sesión válida
- **WHEN** intenta confirmar una compra
- **THEN** se muestra el mensaje para iniciar sesión y no se envía la compra a Ventas

#### Scenario: Compra de varias entradas
- **GIVEN** el cliente seleccionó varias entradas disponibles del mismo evento
- **WHEN** confirma la operación
- **THEN** todas se compran juntas o ninguna se registra

#### Scenario: Usuario no cliente intenta comprar
- **GIVEN** un usuario autenticado tiene otro rol
- **WHEN** intenta comprar
- **THEN** el sistema rechaza la operación

#### Scenario: Compra para evento no publicado
- **GIVEN** el evento no está publicado
- **WHEN** se intenta comprar
- **THEN** el sistema rechaza la operación

### Requirement: Entradas numeradas y no numeradas
El sistema MUST permitir seleccionar varias butacas numeradas o una cantidad de entradas generales y presentar la disponibilidad y los importes autoritativos del backend.

#### Scenario: Compra de entrada numerada
- **GIVEN** el asiento está disponible
- **WHEN** el cliente lo confirma
- **THEN** registra el asiento y lo marca vendido

#### Scenario: Mapa de butacas de demostración
- **GIVEN** el evento numerado usa la distribución de 24 butacas de demostración
- **WHEN** el cliente consulta el inventario
- **THEN** ve escenario y tres filas ordenadas: A1-A8 preferencial a ARS 500, B1-B8 intermedia a ARS 390 y C1-C8 económica a ARS 150

#### Scenario: Varias butacas y total
- **GIVEN** el evento tiene varias butacas disponibles en filas con precios distintos
- **WHEN** el cliente selecciona varias
- **THEN** cada asiento se muestra como seleccionado, el total suma sus precios persistidos y las butacas ocupadas están deshabilitadas

#### Scenario: Referencias de estados y precios
- **GIVEN** el cliente visualiza un mapa de butacas
- **WHEN** se presenta la selección
- **THEN** se distinguen butacas disponibles, seleccionadas y ocupadas, y cada fila indica su categoría y precio

#### Scenario: Compra con asiento ocupado
- **GIVEN** el asiento está vendido
- **WHEN** otro cliente intenta seleccionarlo
- **THEN** rechaza la compra

#### Scenario: Compra de entrada no numerada
- **GIVEN** la zona tiene disponibilidad
- **WHEN** el cliente elige una cantidad válida y confirma entradas generales
- **THEN** se muestran disponibilidad, precio unitario y total, y se consume la cantidad solicitada sin asignar asientos

#### Scenario: Compra con zona agotada
- **GIVEN** la zona llegó a cero
- **WHEN** se solicita una entrada
- **THEN** rechaza la compra

### Requirement: Prevención de doble venta
El sistema MUST impedir dobles ventas y mantener atomicidad al confirmar varias entradas en una operación.

#### Scenario: Compra simultánea
- **GIVEN** dos clientes seleccionan el mismo asiento
- **WHEN** ambos confirman simultáneamente
- **THEN** solo uno obtiene éxito

#### Scenario: Compra simultánea de la última unidad de una zona
- **GIVEN** dos clientes compiten por la última unidad
- **WHEN** ambas solicitudes llegan simultáneamente
- **THEN** solo una compra se confirma

#### Scenario: Una butaca de una selección múltiple deja de estar disponible
- **GIVEN** una selección incluye varias butacas y otra compra ocupa una de ellas antes de confirmar
- **WHEN** el cliente confirma su operación
- **THEN** se rechaza toda la operación y no se vende ninguna de las demás butacas seleccionadas

### Requirement: Idempotencia de compra
El sistema MUST evitar compras duplicadas al repetir una operación que contiene una o varias entradas y MUST rechazar la reutilización del identificador con datos diferentes.

#### Scenario: Solicitud repetida
- **GIVEN** el cliente repite operation_id con los mismos datos
- **WHEN** reenvía la compra
- **THEN** devuelve el resultado completo de la operación existente sin consumir inventario de nuevo

#### Scenario: Operaciones diferentes de un mismo cliente
- **GIVEN** el cliente usa operation_id distintos
- **WHEN** las compras son válidas
- **THEN** registra independientemente las compras

#### Scenario: Un identificador reutilizado por otro cliente
- **GIVEN** dos clientes usan el mismo operation_id
- **WHEN** realizan compras válidas
- **THEN** procesa cada operación por su propio cliente

#### Scenario: Operación reutilizada con datos diferentes
- **GIVEN** un cliente cambia evento, asiento o zona pero conserva operation_id
- **WHEN** confirma
- **THEN** rechaza el conflicto

#### Scenario: Precio enviado por el navegador
- **GIVEN** el navegador altera o agrega un precio al cuerpo de compra
- **WHEN** el backend valida y confirma la operación
- **THEN** ignora el precio enviado y calcula los importes con precios persistidos del inventario

#### Scenario: Evento con butacas numeradas
- **GIVEN** el evento tiene butacas con precio diferenciado por fila
- **WHEN** se muestra el precio inicial del evento
- **THEN** se informa el mínimo real de los precios disponibles y el resumen usa los importes reales de las butacas elegidas; la distribución de demostración conserva sus precios

## ADDED Requirements

### Requirement: Mapa configurable de butacas
El frontend MUST representar filas y posiciones reales, categorías y precios persistidos, sin limitar el mapa a tres filas.

#### Scenario: Distribución variable
- **GIVEN** el evento tiene 20 filas de 10 asientos
- **WHEN** se consulta la selección
- **THEN** se muestran las 200 ubicaciones con sus precios y estados

#### Scenario: Precios por ubicación
- **GIVEN** existen categorías preferencial, intermedia y económica
- **WHEN** se seleccionan butacas
- **THEN** los colores y la leyenda identifican categorías y precios, los ocupados no son seleccionables y el total suma precios reales
