## ADDED Requirements

### Requirement: Autorizacion de cancelaciones y saldo
El Gateway MUST verificar la autenticacion JWT y los permisos correspondientes antes de delegar operaciones de cancelacion, eliminacion o consulta de saldo.

#### Scenario: Cancelacion administrativa
- **WHEN** un administrador solicita cancelar un evento
- **THEN** el Gateway coordina la operacion con los servicios responsables

#### Scenario: Cancelacion no autorizada
- **WHEN** un usuario sin rol administrador solicita cancelar un evento con compras
- **THEN** el Gateway rechaza la operacion

#### Scenario: Consulta privada de saldo
- **WHEN** un cliente autenticado solicita su saldo
- **THEN** el Gateway utiliza la identidad del JWT para consultar solamente su informacion

### Requirement: Coordinacion e invalidacion de cache
El Gateway MUST invalidar la cache correspondiente cuando se confirme una eliminacion, cancelacion, compra o devolucion que afecte los datos almacenados.

#### Scenario: Evento cancelado
- **WHEN** se confirma una cancelacion
- **THEN** el Gateway invalida el catalogo y las recomendaciones afectadas

#### Scenario: Fallo durante la cancelacion
- **WHEN** un servicio requerido no confirma la operacion
- **THEN** el Gateway informa el error sin comunicar una cancelacion exitosa
