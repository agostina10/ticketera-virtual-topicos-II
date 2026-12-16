# recommendation-cache Specification

## Purpose

Reducir tiempos de recomposición mediante una caché local en memoria, sin convertirla en una fuente de verdad para compras, historial o disponibilidad.

## Requirements

### Requirement: Caché determinista
El Gateway MUST usar claves versionadas y normalizadas para el catálogo utilizado por el recomendador y para resultados personalizados, sin incluir JWT ni datos sensibles.

#### Scenario: Misma recomendación
- **GIVEN** el mismo cliente solicita el mismo límite normalizado
- **WHEN** el resultado sigue dentro del TTL y no fue invalidado
- - **THEN** devuelve el resultado almacenado como cache hit, después de verificar las compras activas, la fecha del evento y la disponibilidad de entradas

#### Scenario: Cliente diferente o clave ausente
- **GIVEN** no existe una clave válida o solicita otro cliente
- **WHEN** se realiza la consulta
- **THEN** calcula el resultado y registra un cache miss

### Requirement: Expiración e invalidación
La caché MUST usar TTL mediante reloj monotónico, capacidad máxima e invalidación explícita. El catálogo usado por el recomendador tiene TTL de 120 segundos y las recomendaciones por cliente tienen TTL de 60 segundos.

#### Scenario: TTL vencido
- **GIVEN** el TTL terminó
- **WHEN** se solicita el mismo dato
- **THEN** elimina o reemplaza la entrada vencida y recompone el resultado con datos de los servicios propietarios

#### Scenario: Compra o cambio de evento canalizado por Gateway
- **GIVEN** una compra se confirmó o Gateway publicó, editó o eliminó un evento
- **WHEN** finaliza la operación confirmada
- **THEN** invalida las recomendaciones pertinentes y, para cambios de evento, el catálogo local y recomendaciones dependientes

#### Scenario: Revalidación tras devolución aprobada
- **GIVEN** existe una recomendación cacheada y el historial vigente contiene una compra devuelta con `activa=false`
- **WHEN** el Gateway revalida la entrada con disponibilidad vigente
- **THEN** el evento puede volver a recomendarse si no quedan compras activas para ese evento y cumple con los demás requisitos de recomendación.
#### Scenario: Invalidación por devolución aprobada
- **WHEN** se aprueba una devolución mediante el Gateway
- **THEN** se invalida la caché de recomendaciones del cliente.

#### Scenario: Capacidad máxima
- **GIVEN** la caché alcanzó su máximo configurado de entradas
- **WHEN** se agrega una nueva entrada
- **THEN** expulsa una entrada según la política documentada sin bloquear otras solicitudes

### Requirement: Consistencia y fallo seguro
El Gateway MUST proteger la caché frente a concurrencia y continuar con recomposición segura si la caché vence, falla o contiene datos inválidos. Historial y disponibilidad MUST NOT cachearse y una compra MUST seguir confirmándose en Ventas.

#### Scenario: Entrada inválida o error interno
- **GIVEN** una entrada de caché no puede leerse o validarse
- **WHEN** se solicita una recomendación
- **THEN** descarta la entrada, recompone o devuelve un error explícito y no afirma una compra ni disponibilidad no confirmada

### Requirement: Observabilidad segura
El Gateway MUST registrar duración y estado hit, miss, vencimiento o invalidación sin registrar JWT ni el contenido completo del historial.

#### Scenario: Comparación
- **GIVEN** existen muestras cache hit y cache miss
- **WHEN** se revisan las métricas
- **THEN** pueden compararse tiempos de respuesta y determinarse fallos de caché
