# Spec Delta

## MODIFIED Requirements

### Requirement: Compatibilidad de la API pública
El Gateway MUST conservar las rutas existentes y delegar además recomendaciones y chatbot sin exponer servicios internos.

#### Scenario: El cliente usa una ruta pública existente
- **GIVEN** el cliente usa una ruta pública de recomendación
- **WHEN** el Gateway delega la solicitud
- **THEN** conserva el contrato público y devuelve errores explícitos

#### Scenario: Consulta de recomendación
- **GIVEN** el microservicio de recomendaciones está disponible
- **WHEN** el cliente usa la ruta pública correspondiente
- **THEN** el Gateway devuelve el resultado y conserva códigos de error explícitos

#### Scenario: Servicio de IA no disponible
- **GIVEN** Ollama no está disponible
- **WHEN** se usa el chatbot
- **THEN** el Gateway entrega la degradación definida sin afirmar datos obtenidos
