# Diseño técnico – Etapa I: Core

## Contexto

La plataforma permitirá gestionar eventos y vender
entradas mediante tres tipos de usuarios:
administradores, event owners y clientes.

La Etapa I comprende las funcionalidades principales
de autenticación, gestión de eventos y compra de tickets.

## Objetivos

- Permitir la autenticación de usuarios según su rol.
- Permitir la creación y publicación de eventos.
- Gestionar entradas numeradas y no numeradas.
- Evitar la doble venta de entradas.
- Garantizar la idempotencia de las compras.

## Decisiones técnicas

### Lenguaje de programación

Se utilizará Python para desarrollar el backend.

### Arquitectura

Se utilizará una arquitectura de microservicios,
separando las responsabilidades principales:

- Servicio de autenticación.
- Servicio de gestión de eventos.
- Servicio de compra de tickets.

### Base de datos

Se utilizará una base de datos para almacenar
usuarios, eventos, entradas y compras.

### APIs

Los servicios expondrán APIs para permitir
la comunicación entre los componentes del sistema.

### Control de concurrencia

El sistema deberá controlar las compras simultáneas
para impedir que una misma entrada sea vendida
a más de un cliente.

### Idempotencia

Las solicitudes de compra repetidas con el mismo
identificador de operación no deberán generar
compras duplicadas.