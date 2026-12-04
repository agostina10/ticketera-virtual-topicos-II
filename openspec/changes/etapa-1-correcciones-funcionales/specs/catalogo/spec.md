# Spec Delta

## MODIFIED Requirements

### Requirement: Propiedad de los eventos
Catálogo MUST conservar la propiedad del evento y permitir que un organizador gestione solo sus propios eventos, mientras un administrador puede gestionar los eventos de toda la plataforma.

#### Scenario: El propietario crea un evento
- **GIVEN** un organizador autenticado envía metadatos válidos
- **WHEN** crea un evento
- **THEN** Catálogo lo guarda como borrador perteneciente a ese propietario

#### Scenario: El solicitante no puede administrar el evento
- **GIVEN** el solicitante carece del rol requerido o no es propietario del evento
- **WHEN** intenta crear, editar o publicar
- **THEN** Catálogo rechaza la operación y conserva el estado

#### Scenario: Administrador gestiona eventos
- **GIVEN** un administrador autenticado solicita gestionar un evento
- **WHEN** la operación es autorizada
- **THEN** puede administrar eventos sin ser su propietario

### Requirement: Catálogo de eventos publicados
Catálogo MUST exponer los eventos publicados a los clientes y mantener los borradores fuera del catálogo público.

#### Scenario: El cliente consulta los eventos
- **GIVEN** existen eventos publicados y borradores
- **WHEN** consulta el catálogo público
- **THEN** recibe solo eventos publicados

#### Scenario: Contador dinámico
- **GIVEN** el catálogo tiene eventos publicados
- **WHEN** se aplica una consulta
- **THEN** el contador refleja la cantidad real de eventos disponibles o coincidentes

### Requirement: Consulta interna del estado de publicación
Catálogo MUST ofrecer a los servicios internos una consulta autenticada del estado de publicación de un evento, sin exponerla como ruta pública del Gateway.

#### Scenario: Un cliente autenticado consulta el estado de un evento existente
- **GIVEN** existe el evento y el solicitante tiene JWT de cliente
- **WHEN** consulta el estado interno
- **THEN** devuelve identificador y estado de publicación

#### Scenario: Se consulta un evento inexistente
- **GIVEN** el evento no existe
- **WHEN** se consulta su estado
- **THEN** devuelve 404

#### Scenario: El solicitante no está autorizado
- **GIVEN** falta JWT válido o el rol no es cliente
- **WHEN** consulta el estado
- **THEN** devuelve 401 o 403

### Requirement: Publicación confirmada por inventario
Catálogo MUST publicar un borrador únicamente después de que Ventas confirme que el evento tiene inventario válido y disponible.

#### Scenario: Hay inventario disponible
- **GIVEN** Ventas confirmó asientos o una zona disponible
- **WHEN** el propietario o un administrador autorizado publica
- **THEN** Catálogo cambia el estado a publicado

#### Scenario: No hay inventario o Ventas no puede confirmarlo
- **GIVEN** Ventas informa ausencia de disponibilidad
- **WHEN** el propietario o un administrador autorizado publica
- **THEN** Catálogo mantiene el borrador

### Requirement: Conservar el estado de publicación ante fallos
Catálogo MUST NOT cambiar un evento a publicado cuando falla una confirmación de inventario requerida.

#### Scenario: Falla la confirmación del inventario
- **GIVEN** Ventas devuelve error o timeout
- **WHEN** se intenta publicar
- **THEN** se informa el fallo y el estado no cambia

### Requirement: Compensación de borradores de eventos
Catálogo MUST permitir al Gateway eliminar un borrador recién creado que no pudo completar su provisión de inventario, sin afectar eventos publicados.

#### Scenario: Se compensa la creación fallida de un evento
- **GIVEN** un borrador no pudo completar su inventario
- **WHEN** el Gateway solicita compensación
- **THEN** elimina solo el borrador propio y deja publicados intactos

## ADDED Requirements

### Requirement: Metadatos ampliados del evento
El catálogo MUST persistir y exponer nombre, descripción, ciudad, categoría de origen, lugar, fecha y horario, precio, imagen, capacidad y modalidad.

#### Scenario: Creación con metadatos válidos
- **GIVEN** el organizador crea un evento completo
- **WHEN** se guarda el borrador
- **THEN** los metadatos ampliados quedan asociados al identificador

#### Scenario: Creación con precio inválido
- **GIVEN** el precio está fuera del rango permitido para eventos de prueba o no es válido
- **WHEN** se crea el evento
- **THEN** el sistema rechaza la operación

### Requirement: Categorías coherentes para filtrar
El catálogo MUST agrupar categorías equivalentes al filtrar y conservar en cada evento la etiqueta exacta de su afiche.

#### Scenario: Filtrar música en vivo
- **GIVEN** eventos existentes tienen categoría `Música` y nuevos afiches indican `Música en vivo`
- **WHEN** el cliente filtra por `Música en vivo`
- **THEN** recibe eventos de ambas etiquetas y cada evento mantiene su categoría original en la respuesta

#### Scenario: Aplicar filtros combinados
- **GIVEN** existen eventos publicados con distintas ciudades, fechas y categorías
- **WHEN** se aplican simultáneamente ciudad, categoría y fecha
- **THEN** solo se devuelven eventos que cumplen todos los filtros

### Requirement: Gestión privada y afiches
Catálogo MUST permitir consultas privadas y edición autorizada, mantener borradores fuera del catálogo público y almacenar afiches validados en una ubicación persistente.

#### Scenario: Consulta privada
- **GIVEN** el evento es borrador
- **WHEN** el propietario o administrador lo consulta
- **THEN** devuelve metadatos reales sin hacerlo público

#### Scenario: Archivo válido
- **GIVEN** un gestor autorizado selecciona JPG, PNG o WEBP de hasta 5 MB
- **WHEN** carga el archivo
- **THEN** valida contenido y tamaño, genera nombre seguro y persiste una referencia al archivo

#### Scenario: Archivo inválido
- **GIVEN** el archivo supera el límite o no es una imagen admitida
- **WHEN** se intenta cargar
- **THEN** rechaza sin persistirlo

#### Scenario: Sin afiche
- **GIVEN** el evento no tiene imagen
- **WHEN** se visualiza
- **THEN** se utiliza una imagen predeterminada sin deformar los afiches existentes
