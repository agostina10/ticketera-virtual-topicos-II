# Spec Delta

## Purpose

Reducir tiempos de cálculo mediante Redis sin convertir la caché en una fuente de verdad para compras o disponibilidad.

## ADDED Requirements

### Requirement: Caché determinista
El sistema MUST construir claves a partir de los parámetros normalizados de búsqueda.

#### Scenario: Misma búsqueda
- **GIVEN** se repite una búsqueda con parámetros equivalentes
- **WHEN** los datos siguen dentro del TTL
- **THEN** devuelve el resultado almacenado como cache hit

#### Scenario: Nueva búsqueda
- **GIVEN** no existe clave para los parámetros
- **WHEN** se realiza la consulta
- **THEN** calcula el resultado y registra un cache miss

### Requirement: Expiración e invalidación
Las recomendaciones almacenadas MUST expirar mediante TTL y invalidarse cuando corresponda.

#### Scenario: TTL vencido
- **GIVEN** el TTL terminó
- **WHEN** se solicita la misma búsqueda
- **THEN** vuelve a consultar datos reales y reemplaza la entrada

#### Scenario: Cambio de catálogo o inventario
- **GIVEN** un evento fue creado, publicado, agotado o actualizado
- **WHEN** ocurre la invalidación correspondiente
- **THEN** las recomendaciones próximas no reutilizan datos obsoletos

### Requirement: Fallo seguro de Redis
El servicio MUST continuar si Redis no está disponible.

#### Scenario: Redis caído
- **GIVEN** Redis rechaza conexión o timeout
- **WHEN** se solicita una recomendación
- **THEN** ejecuta el cálculo convencional y registra el fallo sin mostrarlo como compra confirmada

### Requirement: Medición de rendimiento
El sistema MUST registrar tiempos y estado hit, miss o sin caché.

#### Scenario: Comparación
- **GIVEN** existen muestras cache hit y cache miss
- **WHEN** se revisan las métricas
- **THEN** pueden compararse tiempos de respuesta y determinarse fallos de caché
