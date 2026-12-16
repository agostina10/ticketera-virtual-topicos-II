# Proposal

## Why

Se necesita mejorar la gestion de eliminacion y cancelacion de eventos, respetando los permisos de cada usuario y conservando el historial de compras.

Ademas, se incorporara un saldo a favor para que los clientes puedan utilizar los reintegros en futuras compras.

## What Changes

- Permitir que el organizador elimine sus propios eventos cuando no tengan compras asociadas.
- Permitir que el administrador elimine cualquier evento sin compras asociadas.
- Permitir que el administrador cancele eventos con compras asociadas, realizando el reintegro correspondiente.
- Conservar el historial de eventos cancelados y sus compras.
- Impedir nuevas compras para eventos cancelados.
- Cancelar las solicitudes de cola pendientes de eventos cancelados.
- Acreditar el 100% del importe abonado correspondiente a las entradas activas de eventos cancelados.
- Acreditar el importe de las devoluciones aprobadas en el saldo del cliente.
- Evitar reintegros duplicados.
- Informar al cliente sobre las cancelaciones y los reintegros.
- Mostrar el saldo disponible y el historial de movimientos.
- Permitir utilizar el saldo a favor de manera total o parcial en nuevas compras.
- Mantener la seguridad, concurrencia e idempotencia de las operaciones.
- Actualizar la cache y las recomendaciones cuando se cancele o elimine un evento.
- Conservar las funcionalidades existentes.

- Incorporar medios de pago simulados.
- Diferenciar importes abonados y pendientes.
- Reintegrar exclusivamente los importes abonados.
- No almacenar datos bancarios ni numeros de tarjetas.

## Capabilities

### New Capabilities

- `saldo-cliente`: Gestion del saldo a favor, acreditaciones, consumos, movimientos y consulta del saldo.

### Modified Capabilities

- `api-gateway`: Autorizacion y coordinacion de cancelaciones, reintegros y consultas de saldo.
- `catalogo`: Incorporacion del estado cancelado y control de eliminacion de eventos.
- `compra tickets`: Utilizacion opcional del saldo a favor en nuevas compras.
- `gestion-eventos`: Permisos de eliminacion y cancelacion segun el rol y la existencia de compras.
- `ventas`: Procesamiento de reintegros, control de saldo, inventario, concurrencia e idempotencia.

## Impact

- API Gateway.
- Microservicio Catalogo.
- Microservicio Ventas.
- Base de datos PostgreSQL.
- Migraciones Alembic.
- Panel del administrador.
- Panel del organizador.
- Perfil del cliente.
- Historial de compras.
- Pantallas de compra y confirmacion.
- Sistema de colas.
- Sistema de devoluciones.
- Sistema de recomendaciones y cache.
- Pruebas automatizadas y manuales.
- Documentacion del sistema.

