## ADDED Requirements

### Requirement: Estado de eventos cancelados
Catalogo MUST conservar los eventos cancelados y excluirlos de las consultas publicas, busquedas, recomendaciones y nuevas ventas.

#### Scenario: Consulta del catalogo
- **WHEN** un cliente consulta los eventos disponibles
- **THEN** los eventos cancelados no aparecen en los resultados

#### Scenario: Consulta administrativa
- **WHEN** un administrador consulta los eventos registrados
- **THEN** puede identificar los eventos cancelados

#### Scenario: Publicacion de evento cancelado
- **WHEN** se intenta publicar nuevamente un evento cancelado
- **THEN** el sistema rechaza la operacion

### Requirement: Coordinacion de cancelacion
Catalogo MUST mantener un estado intermedio que impida nuevas ventas mientras se procesa la cancelacion.

#### Scenario: Cancelacion incompleta
- **WHEN** no se confirma el procesamiento de los reintegros
- **THEN** el sistema no informa una cancelacion exitosa y permite recuperar la operacion de forma segura
