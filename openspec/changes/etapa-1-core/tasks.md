
# Tareas – Etapa I: Core

## 1. Preparación del proyecto

- [x] 1.1 Configurar el entorno de desarrollo en Python.
- [x] 1.2 Definir la estructura del backend.
- [x] 1.3 Configurar la base de datos.

## 2. Autenticación y usuarios

- [x] 2.1 Implementar el inicio de sesión.
- [x] 2.2 Implementar la validación de credenciales.
- [x] 2.3 Implementar los roles de usuario.
  - [x] Definir administrador, event_owner y cliente.
  - [x] Restringir el registro público al rol cliente.
  - [x] Verificar el acceso del administrador.
  - [x] Verificar que un cliente no pueda acceder como administrador.
  - [x] Verificar los permisos de event_owner.

## 3. Gestión de eventos

- [x] 3.1 Implementar la creación de eventos.
  - [x] Crear la tabla de eventos.
  - [x] Guardar eventos en la base de datos.
  - [x] Verificar que event_owner pueda crear eventos (201).
  - [x] Verificar que un cliente no pueda crear eventos (403).

- [x] 3.2 Implementar la publicación de eventos.
  - [x] Permitir publicar eventos en estado borrador.
  - [x] Rechazar la publicación cuando no haya inventario disponible.
  - [x] Verificar la publicación correcta (200).
  - [x] Impedir publicar nuevamente un evento publicado (404).
  - [x] Impedir que un cliente publique eventos (403).
  - [x] Impedir que un organizador publique eventos ajenos (404).

- [x] 3.3 Implementar la consulta de eventos publicados.
  - [x] Implementar GET /eventos.
  - [x] Mostrar únicamente eventos publicados.
  - [x] Verificar la consulta correcta (200).
  - [x] Comprobar que los eventos en borrador no aparezcan.

## 4. Compra de tickets

- [x] 4.1 Definir la persistencia de asientos numerados por evento.
  - [x] Registrar asientos disponibles al configurar o crear el evento.
  - [x] Impedir asientos duplicados dentro del mismo evento.
- [x] 4.2 Definir la persistencia de zonas no numeradas por evento.
  - [x] Registrar disponibilidad total y disponible por zona.
  - [x] Impedir zonas duplicadas dentro del mismo evento.
  - [x] Impedir disponibilidades negativas.
- [x] 4.3 Implementar la compra de entradas numeradas.
- [x] 4.4 Implementar la compra de entradas no numeradas.
- [x] 4.5 Limitar compras a clientes y eventos publicados.
- [x] 4.6 Implementar el endpoint POST /compras.
  - [x] Recibir operation_id y evento_id.
  - [x] Recibir exactamente uno de asiento_id o zona_id.
- [x] 4.7 Implementar el control transaccional SQLite de concurrencia.
  - [x] Realizar la reserva y la compra en una transacción atómica.
  - [x] Impedir que dos compras confirmen el mismo asiento.
  - [x] Impedir que dos compras agoten sin control la última unidad de una zona.
- [x] 4.8 Implementar la idempotencia de compras.
  - [x] Definir UNIQUE(cliente_id, operation_id).
  - [x] Reutilizar el resultado de una operación igual.
  - [x] Rechazar la reutilización de una operación con datos distintos.

## 5. Pruebas

- [x] 5.1 Probar la autenticación de usuarios.
  - [x] Registro de clientes.
  - [x] Inicio de sesión correcto.
  - [x] Acceso autorizado del administrador.
  - [x] Acceso denegado al cliente en ruta administrativa.
  - [x] Verificar los permisos de event_owner.
  - [x] Completar pruebas de credenciales y accesos inválidos.

- [x] 5.2 Probar la creación y publicación de eventos.
  - [x] Verificar la creación de eventos.
  - [x] Verificar la restricción de creación para clientes.
  - [x] Verificar la publicación de eventos.
  - [x] Verificar que no se puedan publicar eventos ajenos.
  - [x] Verificar que no se pueda publicar dos veces.
  - [x] Verificar la consulta de eventos publicados.
  - [x] Verificar rechazo de publicación sin inventario disponible.

- [x] 5.3 Probar la compra de tickets.
  - [x] Verificar compra numerada con asiento disponible.
  - [x] Verificar rechazo de asiento ocupado.
  - [x] Verificar compra no numerada con disponibilidad.
  - [x] Verificar rechazo de zona agotada.
  - [x] Verificar rechazo de compras por usuarios no clientes.
  - [x] Verificar rechazo de compras para eventos no publicados.
- [x] 5.4 Verificar que no se produzcan ventas duplicadas.
  - [x] Verificar dos compras simultáneas del mismo asiento.
  - [x] Verificar dos compras simultáneas de la última unidad de una zona.
  - [x] Verificar repetición con el mismo operation_id.
  - [x] Verificar operación repetida por otro cliente.
  - [x] Verificar reutilización inválida de operation_id.

