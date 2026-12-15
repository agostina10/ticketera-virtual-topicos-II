# Design

## Context

Actualmente la Ticketera cuenta con tres microservicios independientes: Gateway, Catalogo y Ventas. Utiliza PostgreSQL, autenticacion JWT, devoluciones, colas de venta y cache en memoria.

Se ampliaran las funcionalidades existentes sin cambiar la arquitectura del sistema.

## Goals / Non-Goals

**Goals:**

- Permitir la eliminacion segura de eventos.
- Incorporar la cancelacion administrativa.
- Reintegrar el importe de las entradas correspondientes.
- Gestionar el saldo a favor de cada cliente.
- Permitir utilizar el saldo en nuevas compras.
- Conservar el historial y la integridad de los datos.

**Non-Goals:**

- Implementar pagos bancarios reales.
- Permitir transferencias o retiros de saldo.
- Incorporar nuevas herramientas o dependencias.
- Eliminar compras historicas.

## Decisions

### 1. Permisos de eliminacion

El organizador solamente podra eliminar eventos propios que no tengan compras asociadas.

El administrador podra eliminar cualquier evento sin compras asociadas.

Cuando existan compras historicas, se conservara el evento y se utilizara la cancelacion administrativa.

### 2. Cancelacion de eventos

Catalogo incorporara los estados cancelando y cancelado.

El Gateway coordinara la operacion entre Catalogo y Ventas mediante solicitudes HTTP autenticadas.

Durante la cancelacion se bloquearan nuevas ventas y publicaciones.

Ventas registrara persistentemente la cancelacion y procesara los reintegros correspondientes.

Catalogo confirmara el estado cancelado solamente cuando Ventas confirme el procesamiento.

Si ocurre un error de comunicacion, la operacion podra reintentarse sin duplicar reintegros.

### 3. Persistencia del saldo

El microservicio Ventas sera responsable de administrar el saldo de los clientes.

Se incorporaran las siguientes tablas:

- saldos_clientes: identificador del cliente, saldo disponible y fecha de actualizacion.
- movimientos_saldo: identificador, cliente, tipo de movimiento, importe, concepto, referencia de origen y fecha.
- cancelaciones_evento: registro persistente de las cancelaciones procesadas.

Se ampliara operaciones_compra para registrar el saldo aplicado y el medio de pago.

Los importes se almacenaran utilizando Numeric y se procesaran mediante Decimal.

Se incorporaran restricciones para evitar saldos negativos y movimientos duplicados.

### 4. Reintegros

Cuando se apruebe una devolucion, se acreditara el 100% del importe abonado por las entradas devueltas.

Cuando se cancele un evento, se acreditara el importe abonado por todas sus entradas activas.

Las entradas previamente devueltas no generaran nuevos reintegros.

Las solicitudes pendientes relacionadas con un evento cancelado se resolveran sin duplicar acreditaciones.

La cancelacion administrativa no estara limitada por el plazo de 24 horas de las devoluciones solicitadas por clientes.

Si falta un precio historico, se informara el conflicto sin inventar importes.

### 5. Utilizacion del saldo

Antes de confirmar una compra, el cliente podra elegir si desea utilizar su saldo disponible.

Si el saldo cubre el total, no quedara un importe adicional por pagar.

Si el saldo es insuficiente, se aplicara el saldo disponible y se informara el importe restante del pago simulado.

Si el cliente no selecciona esta opcion, su saldo permanecera sin cambios.

El servidor calculara los importes utilizando los datos persistidos y no los valores enviados por el frontend.

### 6. Seguridad y concurrencia

Se conservara la autenticacion JWT y la validacion de roles.

Cada cliente solamente podra consultar y utilizar su propio saldo.

Se utilizaran transacciones PostgreSQL y bloqueos para proteger las operaciones concurrentes.

El registro de la compra, la actualizacion del inventario y el consumo del saldo se realizaran dentro de una misma transaccion.

La aprobacion de devoluciones y sus acreditaciones tambien seran atomicas.

Las compras, devoluciones y cancelaciones concurrentes deberan utilizar un orden compatible de bloqueos.

Los reintentos de operaciones no deberan generar compras, consumos ni reintegros duplicados.

### 7. Colas de venta

Se impedira el ingreso de nuevas solicitudes para eventos en cancelacion o cancelados.

Las solicitudes no completadas se marcaran como canceladas.

Se conservara el historial de las colas.

### 8. Cache y recomendaciones

Se invalidara la cache del catalogo y de las recomendaciones cuando se elimine o cancele un evento.

Los eventos cancelados o en cancelacion no apareceran en el catalogo publico, las recomendaciones, las busquedas ni el chatbot.

### 9. Frontend

Se mantendra la estetica actual de la Ticketera.

Se actualizaran las pantallas del administrador y del organizador para respetar los permisos correspondientes.

El cliente podra visualizar:

- Saldo disponible en su perfil.
- Historial de movimientos.
- Eventos cancelados en sus compras.
- Reintegros acreditados.
- Opcion de utilizar saldo en nuevas compras.
- Importe total, saldo aplicado e importe restante en la confirmacion.

Las notificaciones se mostraran dentro de la Ticketera.

### 10. Migraciones

Se creara una nueva migracion de Ventas a partir de 0005_ventas_colas_eventos.

Catalogo ya dispone de un campo estado de tipo Text, por lo que no requiere una nueva columna para representar la cancelacion.

Se evaluara si necesita una migracion adicional para conservar otros datos de cancelacion.

No se modificaran las migraciones anteriores.

Se realizara un respaldo de PostgreSQL antes de aplicar cambios.

Las migraciones se verificaran primero en las bases de prueba.

No se acreditaran devoluciones historicas automaticamente sin definir previamente su tratamiento.

### 11. Medios de pago simulados

Se permitira utilizar saldo a favor, credito, debito, transferencia y efectivo en boleteria.

Cuando el saldo cubra el total no se requerira otro medio de pago.

Los datos ficticios ingresados para pagos electronicos no se enviaran al servidor ni se almacenaran.

Los pagos electronicos seran simulados y se consideraran confirmados.

El efectivo quedara pendiente de pago en boleteria.

El cliente debera presentarse al menos 15 minutos antes del evento.

En reservas en efectivo con saldo aplicado, los reintegros se calcularan proporcionalmente sobre el saldo consumido, con redondeo a centavos.

Los importes pendientes de pago no generaran acreditaciones.

No se implementara el cobro real en boleteria.

Las operaciones anteriores conservaran sus datos historicos.

## Risks / Trade-offs

- Duplicacion de reintegros: utilizar referencias unicas e idempotencia.
- Consumo simultaneo del saldo: utilizar bloqueos y transacciones.
- Fallos entre microservicios: conservar estados intermedios y permitir reintentos seguros.
- Compras concurrentes con cancelaciones: coordinar los bloqueos por evento.
- Perdida de datos historicos: conservar eventos cancelados, compras y movimientos.
- Precios historicos faltantes: informar el conflicto y evitar reintegros incorrectos.
- Regresiones: ejecutar pruebas automatizadas, manuales y de estres antes de finalizar.
