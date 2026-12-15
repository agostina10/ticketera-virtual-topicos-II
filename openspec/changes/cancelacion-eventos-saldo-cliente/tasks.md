# Tasks

## 1. Preparacion

- [ ] 1.1 Verificar el estado actual del repositorio.
- [ ] 1.2 Realizar respaldo de las bases PostgreSQL.
- [ ] 1.3 Verificar las migraciones existentes.
- [ ] 1.4 Definir el tratamiento de las devoluciones historicas.

## 2. Eliminacion y cancelacion de eventos

- [ ] 2.1 Permitir al organizador eliminar eventos propios sin compras asociadas.
- [ ] 2.2 Impedir que un organizador elimine eventos ajenos.
- [ ] 2.3 Permitir al administrador eliminar eventos sin compras asociadas.
- [ ] 2.4 Impedir la eliminacion definitiva de eventos con compras historicas.
- [ ] 2.5 Incorporar los estados cancelando y cancelado.
- [ ] 2.6 Implementar la cancelacion administrativa.
- [ ] 2.7 Bloquear nuevas compras durante la cancelacion.
- [ ] 2.8 Cancelar las solicitudes de cola no completadas.
- [ ] 2.9 Permitir reintentos seguros ante fallos entre microservicios.

## 3. Persistencia del saldo

- [ ] 3.1 Crear los modelos de saldo y movimientos.
- [ ] 3.2 Crear el registro persistente de cancelaciones.
- [ ] 3.3 Incorporar el saldo aplicado en las operaciones de compra.
- [ ] 3.4 Crear las migraciones Alembic correspondientes.
- [ ] 3.5 Verificar las migraciones en las bases de prueba.
- [ ] 3.6 Incorporar restricciones de integridad y unicidad.

## 4. Reintegros

- [ ] 4.1 Calcular reintegros utilizando los precios historicos.
- [ ] 4.2 Acreditar saldo por cancelacion de eventos.
- [ ] 4.3 Acreditar saldo por devoluciones aprobadas.
- [ ] 4.4 Resolver las devoluciones pendientes de eventos cancelados.
- [ ] 4.5 Evitar reintegros duplicados.
- [ ] 4.6 Conservar las compras y devoluciones historicas.
- [ ] 4.7 Controlar los casos con precios historicos faltantes.

## 5. Utilizacion del saldo

- [ ] 5.1 Implementar la consulta privada del saldo.
- [ ] 5.2 Implementar la consulta del historial de movimientos.
- [ ] 5.3 Permitir utilizar opcionalmente el saldo en nuevas compras.
- [ ] 5.4 Permitir el consumo total o parcial del saldo.
- [ ] 5.5 Calcular el importe restante del pago simulado.
- [ ] 5.6 Garantizar atomicidad entre compra, inventario y saldo.
- [ ] 5.7 Impedir saldos negativos y consumos duplicados.
- [ ] 5.8 Conservar la compatibilidad con las compras anteriores.

## 6. Gateway y seguridad

- [ ] 6.1 Incorporar las rutas necesarias.
- [ ] 6.2 Validar autenticacion JWT y permisos.
- [ ] 6.3 Impedir consultas y operaciones sobre saldos ajenos.
- [ ] 6.4 Coordinar la cancelacion entre microservicios.
- [ ] 6.5 Invalidar la cache del catalogo y las recomendaciones.
- [ ] 6.6 Excluir eventos cancelados de busquedas y chatbot.
- [ ] 6.7 Incorporar logging de cancelaciones y movimientos.

## 7. Frontend

- [ ] 7.1 Actualizar el panel del organizador.
- [ ] 7.2 Actualizar el panel del administrador.
- [ ] 7.3 Incorporar la confirmacion de cancelacion y reintegro.
- [ ] 7.4 Mostrar eventos cancelados en el historial de compras.
- [ ] 7.5 Mostrar notificaciones de reintegros.
- [ ] 7.6 Mostrar el saldo disponible en el perfil.
- [ ] 7.7 Mostrar el historial de movimientos.
- [ ] 7.8 Incorporar la opcion de utilizar saldo en la compra.
- [ ] 7.9 Mostrar el total, saldo aplicado e importe restante.
- [ ] 7.10 Conservar la estetica actual.

## 8. Pruebas y validacion

- [ ] 8.1 Verificar los permisos de eliminacion.
- [ ] 8.2 Verificar la cancelacion de eventos con compras.
- [ ] 8.3 Verificar los reintegros por devoluciones aprobadas.
- [ ] 8.4 Verificar que no existan reintegros duplicados.
- [ ] 8.5 Verificar compras con saldo suficiente.
- [ ] 8.6 Verificar compras con saldo insuficiente.
- [ ] 8.7 Verificar compras sin utilizar saldo.
- [ ] 8.8 Verificar que una compra fallida no descuente saldo.
- [ ] 8.9 Verificar concurrencia entre compras y cancelaciones.
- [ ] 8.10 Verificar consumos concurrentes del saldo.
- [ ] 8.11 Verificar idempotencia.
- [ ] 8.12 Verificar fallos de comunicacion entre microservicios.
- [ ] 8.13 Verificar el funcionamiento de las colas.
- [ ] 8.14 Verificar la invalidacion de cache.
- [ ] 8.15 Ejecutar pruebas manuales.
- [ ] 8.16 Ejecutar pruebas automatizadas.
- [ ] 8.17 Ejecutar pruebas de estres.
- [ ] 8.18 Ejecutar la regresion completa.
- [ ] 8.19 Verificar la conservacion de datos historicos.
- [ ] 8.20 Actualizar la documentacion.
- [ ] 8.21 Validar OpenSpec.
- [ ] 8.22 Realizar commit y push a GitHub.
