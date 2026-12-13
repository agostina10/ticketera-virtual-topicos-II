# Spec Delta

## ADDED Requirements

### Requirement: Opciones dinamicas del catalogo
Catalogo MUST proporcionar las ciudades y categorias existentes en los eventos publicados para construir las opciones del chatbot.

#### Scenario: Obtener ciudades disponibles
- **WHEN** Gateway solicita las ciudades disponibles
- **THEN** Catalogo devuelve las ciudades correspondientes a eventos publicados.

#### Scenario: Obtener categorias disponibles por ciudad
- **WHEN** Gateway solicita las categorias para una ciudad seleccionada
- **THEN** Catalogo devuelve las categorias existentes en los eventos publicados de esa ciudad.

### Requirement: Clasificacion del publico destinatario
Cada evento MUST disponer del campo publico_destinatario.

Los valores permitidos MUST ser familia, ninos, adolescentes, adultos y sin_especificar.

Los eventos existentes sin clasificacion verificada MUST conservarse con el valor sin_especificar.

#### Scenario: Consultar publico destinatario
- **WHEN** Gateway consulta eventos por publico destinatario
- **THEN** Catalogo devuelve el valor registrado para cada evento sin inferir clasificaciones ausentes.

### Requirement: Datos estructurados para consultas conversacionales
Catalogo MUST exponer eventos publicados con los campos necesarios para filtrar por ciudad, categoria, publico destinatario y fecha.

#### Scenario: Evento publicado consultable
- **WHEN** Gateway consulta eventos para una busqueda conversacional
- **THEN** Catalogo devuelve los eventos publicados con sus datos disponibles.

#### Scenario: Filtros combinados
- **WHEN** Gateway consulta eventos utilizando ciudad, categoria, publico destinatario y fecha
- **THEN** Catalogo devuelve los eventos que coinciden con los criterios recibidos.

#### Scenario: Sin resultados
- **WHEN** no existen eventos publicados que coincidan con los criterios
- **THEN** Catalogo devuelve una lista vacia sin inventar resultados.
