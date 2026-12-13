# Spec Delta

## ADDED Requirements

### Requirement: Composicion segura de contexto conversacional
El Gateway MUST obtener contexto de eventos mediante APIs de los servicios propietarios y MUST NOT acceder directamente a sus bases de datos.

#### Scenario: Consulta de informacion de evento
- **WHEN** el chatbot requiere datos de catalogo o disponibilidad
- **THEN** el Gateway consulta las APIs propietarias antes de construir la respuesta.

### Requirement: Proteccion de datos conversacionales
El Gateway MUST aplicar autenticacion cuando corresponda y no incluir tokens, contrasenas ni historial completo de compras en solicitudes a Ollama.

#### Scenario: Cliente autenticado consulta recomendaciones
- **WHEN** un cliente solicita orientacion personalizada
- **THEN** el Gateway usa solo los datos minimos autorizados y no expone credenciales al componente de lenguaje natural.

### Requirement: Limite de uso conversacional
El Gateway MUST aplicar limites de tamano, tiempo y frecuencia a las consultas conversacionales.

#### Scenario: Consulta excesiva
- **WHEN** una solicitud supera un limite configurado
- **THEN** el Gateway la rechaza explicitamente sin invocar acciones transaccionales.

### Requirement: Coordinacion de la conversacion guiada
El Gateway MUST coordinar el flujo de preguntas y respuestas y mantener los criterios seleccionados durante la conversacion.

#### Scenario: Seleccion de criterios
- **WHEN** el usuario selecciona una ciudad, categoria, publico destinatario o fecha
- **THEN** el Gateway conserva los criterios para continuar la busqueda conversacional.

### Requirement: Consulta de eventos disponibles
El Gateway MUST consultar Catalogo y Ventas mediante sus APIs para obtener eventos publicados, futuros y con entradas disponibles.

#### Scenario: Mostrar eventos coincidentes
- **WHEN** el usuario solicita ver los eventos coincidentes
- **THEN** el Gateway devuelve unicamente eventos que cumplen los criterios seleccionados y tienen disponibilidad positiva.

#### Scenario: Sin eventos disponibles
- **WHEN** no existen eventos que cumplan los criterios y tengan entradas disponibles
- **THEN** el Gateway informa que no se encontraron coincidencias.

### Requirement: Uso seguro de Ollama
El Gateway MUST utilizar Ollama para interpretar consultas en lenguaje natural sin delegarle el acceso a los servicios propietarios ni la ejecucion de operaciones.

#### Scenario: Ollama no disponible
- **WHEN** Ollama no responde dentro del tiempo configurado
- **THEN** el Gateway informa que el asistente no esta disponible y no inventa resultados.

### Requirement: Chatbot exclusivamente de consulta
El Gateway MUST impedir que el chatbot ejecute compras, devoluciones, modificaciones de eventos o acciones administrativas.

#### Scenario: Solicitud de una operacion no permitida
- **WHEN** el usuario solicita una compra, devolucion o modificacion mediante el chat
- **THEN** el Gateway rechaza la solicitud y orienta al usuario hacia el flujo autorizado.
