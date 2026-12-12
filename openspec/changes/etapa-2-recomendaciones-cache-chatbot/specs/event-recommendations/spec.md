# Spec Delta

## Purpose

Generar recomendaciones personalizadas para clientes autenticados a partir del historial privado de compras, el catálogo publicado y la disponibilidad verificable.

## ADDED Requirements

### Requirement: Recomendaciones inferidas del historial
El Gateway MUST generar recomendaciones personalizadas para un cliente autenticado infiriendo preferencias de categorías, ciudades y características observables de eventos con compras activas, sin requerir formulario ni persistencia manual de preferencias y sin eliminar el historial completo de compras.

#### Scenario: Recomendaciones válidas
- **GIVEN** el cliente tiene compras previas y existen eventos publicados disponibles
- **WHEN** solicita sus recomendaciones
- **THEN** recibe eventos ordenados de forma determinista con una razón de coincidencia basada en el historial

#### Scenario: Cliente sin historial
- **GIVEN** el cliente no tiene compras previas
- **WHEN** solicita sus recomendaciones
- **THEN** recibe eventos publicados y disponibles próximos, ordenados por fecha e identificador

### Requirement: Elegibilidad y revalidación
El Gateway MUST excluir eventos ya comprados por el cliente, vencidos, no publicados, eliminados o sin disponibilidad, y MUST revalidar historial y disponibilidad mediante Ventas antes de responder, incluso cuando el ranking provenga de caché.

#### Scenario: Evento agotado o comprado
- **GIVEN** un evento figura en el catálogo pero está agotado o ya fue comprado por el cliente
- **WHEN** se calculan recomendaciones
- **THEN** el evento no aparece en la respuesta

#### Scenario: Cambio de disponibilidad sobre resultado cacheado
- **GIVEN** existe un resultado cacheado y un evento se agotó o el cliente lo compró posteriormente
- **WHEN** el Gateway responde recomendaciones
- **THEN** consulta historial y disponibilidad vigentes y excluye ese evento

#### Scenario: Devolución total aprobada
- **GIVEN** todas las compras del cliente para un evento fueron devueltas y están inactivas
- **WHEN** el evento sigue publicado, futuro y disponible
- **THEN** vuelve a ser elegible y no aporta preferencias por esas compras devueltas

#### Scenario: Devolución parcial, pendiente o rechazada
- **GIVEN** existe al menos una compra activa para el evento, incluso si otra entrada fue devuelta o tiene una devolución pendiente o rechazada
- **WHEN** se calculan o revalidan recomendaciones
- **THEN** el evento permanece excluido

### Requirement: Consulta mediante APIs
El Gateway MUST obtener catálogo, historial y disponibilidad mediante las APIs de los servicios propietarios y MUST NOT leer directamente bases ajenas.

#### Scenario: Catálogo disponible
- **GIVEN** Catálogo y Ventas responden correctamente
- **WHEN** se generan recomendaciones
- **THEN** el resultado usa eventos publicados, historial propio y disponibilidad obtenidos mediante HTTP

#### Scenario: Servicio externo no disponible
- **GIVEN** Catálogo o Ventas no responden
- **WHEN** se solicitan recomendaciones
- **THEN** devuelve un error explícito sin inventar eventos ni afirmar disponibilidad
