## ADDED Requirements

### Requirement: Compra utilizando saldo a favor
El sistema MUST ofrecer al cliente la opcion de utilizar su saldo disponible antes de confirmar una compra.

#### Scenario: Confirmacion de compra con saldo
- **WHEN** el cliente confirma una compra utilizando su saldo
- **THEN** el sistema informa el importe total, el saldo aplicado y el importe restante

#### Scenario: Compra rechazada
- **WHEN** una compra no puede completarse
- **THEN** el saldo del cliente permanece sin cambios

#### Scenario: Compra para evento cancelado
- **WHEN** un cliente intenta realizar una nueva compra para un evento cancelado o en cancelacion
- **THEN** el sistema rechaza la operacion sin descontar saldo
