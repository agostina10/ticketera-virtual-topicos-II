# Spec Delta

## ADDED Requirements

### Requirement: Composición segura de contexto conversacional
El Gateway MUST obtener contexto de eventos mediante APIs de los servicios propietarios y MUST NOT acceder directamente a sus bases de datos.

#### Scenario: Consulta de información de evento
- **WHEN** el chatbot requiere datos de catálogo o disponibilidad
- **THEN** el Gateway consulta las APIs propietarias antes de construir la respuesta

### Requirement: Protección de datos conversacionales
El Gateway MUST aplicar autenticación cuando corresponda y no incluir tokens, contraseñas ni historial completo de compras en solicitudes a Ollama.

#### Scenario: Cliente autenticado consulta recomendaciones
- **WHEN** un cliente solicita orientación personalizada
- **THEN** el Gateway usa solo los datos mínimos autorizados y no expone credenciales al componente de lenguaje natural

### Requirement: Límite de uso conversacional
El Gateway MUST aplicar límites de tamaño, tiempo y frecuencia a las consultas conversacionales.

#### Scenario: Consulta excesiva
- **WHEN** una solicitud supera un límite configurado
- **THEN** el Gateway la rechaza explícitamente sin invocar acciones transaccionales