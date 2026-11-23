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

El backend actual se implementará como una aplicación FastAPI modular,
con módulos separados para las responsabilidades principales:

- Autenticación y autorización.
- Gestión de eventos.
- Compra de tickets.

No se crearán procesos o servicios independientes en esta etapa.
Las operaciones de compra se implementarán dentro del backend
modular actual y compartirán la misma base SQLite.

### Base de datos

Se utilizará una base de datos para almacenar
usuarios, eventos, entradas y compras.

Las tablas mínimas para la compra de entradas serán:

- `eventos`: continúa identificando el evento y su estado.
- `asientos`: registra los asientos numerados disponibles
  para un evento. Cada asiento pertenece a un evento y mantiene
  su estado disponible o vendido.
- `zonas`: registra la disponibilidad no numerada de un evento.
  Cada zona contiene su nombre o identificador y las cantidades
  total y disponible.
- `compras`: registra una entrada vendida a un cliente.
  Contiene el evento, el cliente, el tipo de entrada, el asiento
  o zona correspondiente y el `operation_id`.

Las relaciones mínimas serán:

- Un asiento pertenece a exactamente un evento.
- Una zona pertenece a exactamente un evento.
- Una compra pertenece a exactamente un evento y un cliente.
- Una compra numerada referencia un asiento.
- Una compra no numerada referencia una zona.

### Registro de asientos y zonas

Los asientos y zonas se crean y registran como inventario del evento
cuando el event_owner lo crea o antes de publicarlo. El registro
inicial debe pertenecer al organizador del evento y puede realizarse
mediante los campos de inventario de `POST /eventos` o mediante
operaciones de persistencia usadas por ese endpoint.

Para un evento numerado se registrará un asiento por cada ubicación:

- identificador o nombre del asiento;
- evento al que pertenece;
- estado inicial disponible.

La combinación evento-asiento debe ser única para impedir asientos
repetidos dentro del mismo evento.

Para un evento no numerado se registrará una zona por cada capacidad:

- identificador o nombre de la zona;
- evento al que pertenece;
- disponibilidad total;
- disponibilidad actual.

La disponibilidad inicial será igual a la disponibilidad total.
La combinación evento-zona debe ser única. La disponibilidad actual
no deberá ser negativa.

La implementación inicial no necesita admitir cambios masivos de
inventario después de publicar el evento. Publicar el evento solo
será posible con inventario registrado y válido.

### APIs

La aplicación FastAPI expondrá las APIs HTTP entre sus módulos.
La compra se realizará mediante `POST /compras`, protegida por
la autenticación existente y limitada por autorización al rol cliente.

### Control de concurrencia

El sistema deberá controlar las compras simultáneas
para impedir que una misma entrada sea vendida
a más de un cliente.

La operación de compra se ejecutará dentro de una transacción SQLite
atómica. Cada intento debe:

1. Verificar que el usuario autenticado tenga rol `cliente`.
2. Verificar que el evento exista y esté publicado.
3. Verificar o registrar la deduplicación por
   `(cliente_id, operation_id)`.
4. Para una entrada numerada, cambiar el asiento de disponible a
   vendido y crear la compra dentro de la misma transacción.
5. Para una entrada no numerada, comprobar disponibilidad positiva,
   decrementar una unidad y crear la compra dentro de la misma
   transacción.
6. Confirmar la transacción solo después de completar todos los pasos.

La venta numerada usará una restricción única sobre el asiento vendido
por evento. La venta no numerada usará una actualización condicional
de disponibilidad dentro de la transacción. Si dos solicitudes compiten
por el último asiento o por la última unidad de una zona, solo una
transacción podrá confirmar el cambio.

Las operaciones atómicas se implementarán en funciones modulares
de persistencia dentro de `backend/app/database.py`; no se agregará
una arquitectura de microservicios independiente. El endpoint
`POST /compras` seguirá formando parte de la aplicación FastAPI
modular actual.

### Idempotencia

Las solicitudes de compra repetidas con el mismo
identificador de operación no deberán generar
compras duplicadas.

La solicitud `POST /compras` incluirá `operation_id`, `evento_id`
y exactamente uno de `asiento_id` o `zona_id`.

El valor `operation_id` será único por cliente mediante la clave
`UNIQUE(cliente_id, operation_id)`. Dos clientes podrán reutilizar
el mismo texto de operación sin conflicto.

Antes de reservar disponibilidad, el sistema buscará una compra
existente para `(cliente_id, operation_id)`:

- Si existe y corresponde a los mismos datos de compra, devolverá
  el resultado existente sin modificar stock ni crear otra compra.
- Si existe pero corresponde a datos diferentes, rechazará la
  solicitud.
- Si no existe, continuará con la verificación y reserva dentro
  de la misma transacción.