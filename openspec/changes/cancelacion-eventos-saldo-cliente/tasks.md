# Tasks

## 1. Preparacion

- [x] 1.1 Verificar el estado actual del repositorio.
- [x] 1.2 Realizar respaldo de las bases PostgreSQL.
- [x] 1.3 Verificar las migraciones existentes.
- [x] 1.4 Definir el tratamiento de las devoluciones historicas.

## 2. Eliminacion y cancelacion de eventos

- [x] 2.1 Permitir al organizador eliminar eventos propios sin compras asociadas.
- [x] 2.2 Impedir que un organizador elimine eventos ajenos.
- [x] 2.3 Permitir al administrador eliminar eventos sin compras asociadas.
- [x] 2.4 Impedir la eliminacion definitiva de eventos con compras historicas.
- [x] 2.5 Incorporar los estados cancelando y cancelado.
- [x] 2.6 Implementar la cancelacion administrativa.
- [x] 2.7 Bloquear nuevas compras durante la cancelacion.
- [x] 2.8 Cancelar las solicitudes de cola no completadas.
- [x] 2.9 Permitir reintentos seguros ante fallos entre microservicios.

## 3. Persistencia del saldo

- [x] 3.1 Crear los modelos de saldo y movimientos.
- [x] 3.2 Crear el registro persistente de cancelaciones.
- [x] 3.3 Incorporar el saldo aplicado en las operaciones de compra.
- [x] 3.4 Crear las migraciones Alembic correspondientes.
- [x] 3.5 Verificar las migraciones en las bases de prueba.
- [x] 3.6 Incorporar restricciones de integridad y unicidad.

## 4. Reintegros

- [x] 4.1 Calcular reintegros utilizando los precios historicos.
- [x] 4.2 Acreditar saldo por cancelacion de eventos.
- [x] 4.3 Acreditar saldo por devoluciones aprobadas.
- [x] 4.4 Resolver las devoluciones pendientes de eventos cancelados.
- [x] 4.5 Evitar reintegros duplicados.
- [x] 4.6 Conservar las compras y devoluciones historicas.
- [x] 4.7 Controlar los casos con precios historicos faltantes.

## 5. Utilizacion del saldo

- [x] 5.1 Implementar la consulta privada del saldo.
- [x] 5.2 Implementar la consulta del historial de movimientos.
- [x] 5.3 Permitir utilizar opcionalmente el saldo en nuevas compras.
- [x] 5.4 Permitir el consumo total o parcial del saldo.
- [x] 5.5 Calcular el importe restante del pago simulado.
- [x] 5.6 Garantizar atomicidad entre compra, inventario y saldo.
- [x] 5.7 Impedir saldos negativos y consumos duplicados.
- [x] 5.8 Conservar la compatibilidad con las compras anteriores.

- [x] 5.9 Incorporar medios de pago simulados.
- [x] 5.10 Registrar el medio de pago de cada operacion.
- [x] 5.11 Calcular los reintegros sobre los importes abonados.
- [x] 5.12 Diferenciar pagos confirmados y pendientes de boleteria.

## 6. Gateway y seguridad

- [x] 6.1 Incorporar las rutas necesarias.
- [x] 6.2 Validar autenticacion JWT y permisos.
- [x] 6.3 Impedir consultas y operaciones sobre saldos ajenos.
- [x] 6.4 Coordinar la cancelacion entre microservicios.
- [x] 6.5 Invalidar la cache del catalogo y las recomendaciones.
- [x] 6.6 Excluir eventos cancelados de busquedas y chatbot.
- [x] 6.7 Incorporar logging de cancelaciones y movimientos.

## 7. Frontend

- [x] 7.1 Actualizar el panel del organizador.
- [x] 7.2 Actualizar el panel del administrador.
- [x] 7.3 Incorporar la confirmacion de cancelacion y reintegro.
- [x] 7.4 Mostrar eventos cancelados en el historial de compras.
- [x] 7.5 Mostrar notificaciones de reintegros.
- [x] 7.6 Mostrar el saldo disponible en el perfil.
- [x] 7.7 Mostrar el historial de movimientos.
- [x] 7.8 Incorporar la opcion de utilizar saldo en la compra.
- [x] 7.9 Mostrar el total, saldo aplicado e importe restante.
- [x] 7.10 Conservar la estetica actual.

- [x] 7.11 Incorporar el selector de medios de pago.
- [x] 7.12 Mostrar el aviso de pago en boleteria.
- [x] 7.13 Mostrar los importes abonados y pendientes.
- [x] 7.14 Incorporar datos de pago ficticios sin almacenarlos.

## 8. Pruebas y validacion

- [x] 8.1 Verificar los permisos de eliminacion.
- [x] 8.2 Verificar la cancelacion de eventos con compras.
- [x] 8.3 Verificar los reintegros por devoluciones aprobadas.
- [x] 8.4 Verificar que no existan reintegros duplicados.
- [x] 8.5 Verificar compras con saldo suficiente.
- [x] 8.6 Verificar compras con saldo insuficiente.
- [x] 8.7 Verificar compras sin utilizar saldo.
- [x] 8.8 Verificar que una compra fallida no descuente saldo.
- [x] 8.9 Verificar concurrencia entre compras y cancelaciones.
- [x] 8.10 Verificar consumos concurrentes del saldo.
- [x] 8.11 Verificar idempotencia.
- [x] 8.12 Verificar fallos de comunicacion entre microservicios.
- [x] 8.13 Verificar el funcionamiento de las colas.
- [x] 8.14 Verificar la invalidacion de cache.
- [x] 8.15 Ejecutar pruebas manuales.
- [x] 8.16 Ejecutar pruebas automatizadas.
- [x] 8.17 Ejecutar pruebas de estres.
- [x] 8.18 Ejecutar la regresion completa.
- [x] 8.19 Verificar la conservacion de datos historicos.
- [x] 8.20 Actualizar la documentacion.
- [x] 8.21 Validar OpenSpec.
- [ ] 8.22 Realizar commit y push a GitHub.

- [x] 8.23 Verificar todos los medios de pago simulados.
- [x] 8.24 Verificar reintegros de reservas pendientes de pago.
- [x] 8.25 Verificar pagos combinados con saldo a favor.
- [x] 8.26 Verificar la informacion de pago en el historial.
