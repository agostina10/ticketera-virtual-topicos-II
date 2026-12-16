# API Gateway Specification

## Purpose

Define cómo el Gateway conserva los contratos públicos, aplica autenticación y autorización, y coordina operaciones entre servicios.

## Requirements

### Requirement: Compatibilidad de la API pública
El Gateway MUST mantener las rutas de registro y administración de usuarios, conservando la respuesta exitosa de alta de cliente y aplicando las restricciones de dominios institucionales para los roles privilegiados.

#### Scenario: El cliente usa una ruta pública existente
- **WHEN** un cliente envía una solicitud válida a una ruta existente de autenticación, eventos o compras
- **THEN** el Gateway la enruta al servicio responsable y devuelve la respuesta pública establecida

#### Scenario: Registro público no institucional
- **WHEN** se envía `POST /usuarios` con datos válidos y un correo no institucional
- **THEN** responde `201` con una cuenta `cliente`

#### Scenario: Registro público institucional rechazado
- **WHEN** se envía `POST /usuarios` con un correo institucional
- **THEN** responde `403` con un mensaje claro y no persiste un usuario

#### Scenario: Alta administrativa compatible
- **GIVEN** la solicitud contiene un JWT de administrador válido
- **WHEN** se envía `POST /administrador/usuarios` con una combinación correo–rol permitida
- **THEN** responde `201` y persiste la cuenta con el rol solicitado

#### Scenario: Alta o promoción administrativa incompatible
- **GIVEN** la solicitud contiene un JWT de administrador válido
- **WHEN** se intenta crear o promover un rol privilegiado con un dominio incompatible
- **THEN** `POST /administrador/usuarios` o `PATCH /administrador/usuarios/{id}/rol` responde `422` y no persiste el cambio

#### Scenario: Consulta de recomendación
- **GIVEN** un cliente autenticado solicita `GET /recomendaciones/mias`
- **WHEN** Catálogo y Ventas responden correctamente
- **THEN** Gateway devuelve `limite`, recomendaciones con `evento`, `motivo` y el booleano `evento.disponible` confirmado por Ventas, los TTL locales declarados y códigos de error explícitos ante fallos.

#### Scenario: Límite inválido
- **GIVEN** un cliente autenticado informa un límite fuera del rango de 1 a 50
- **WHEN** solicita recomendaciones
- **THEN** Gateway devuelve 422 sin consultar los otros microservicios.

#### Scenario: Historial con compras devueltas
- **GIVEN** Ventas informa compras históricas activas e inactivas del cliente
- **WHEN** Gateway genera o verifica las recomendaciones
- **THEN** conserva el historial completo en Ventas y utiliza solamente las compras activas para obtener las preferencias y excluir los eventos comprados.

### Requirement: Autenticación y cumplimiento de roles
El Gateway MUST conservar la autenticación JWT y rechazar solicitudes sin credenciales válidas o sin el rol requerido para la operación solicitada. Sólo los administradores autenticados pueden crear cuentas administrativas o cambiar roles; las protecciones existentes contra el auto-cambio de rol y la eliminación del último administrador se mantienen.

#### Scenario: Solicitud no autenticada
- **WHEN** un solicitante no autenticado pide una operación protegida
- **THEN** el Gateway rechaza la solicitud sin reenviarla como una operación autenticada

#### Scenario: El solicitante no tiene el rol suficiente
- **WHEN** un solicitante autenticado pide una operación no permitida para su rol
- **THEN** el Gateway rechaza la solicitud y ningún servicio ejecuta la operación

#### Scenario: Gestión administrativa no autorizada
- **WHEN** una persona sin JWT válido o sin rol administrador solicita una alta o cambio administrativo de rol
- **THEN** el Gateway responde `401` o `403` según corresponda y no modifica datos

### Requirement: Coordinación de creación de eventos
El Gateway MUST NOT informar que la creación del evento fue exitosa salvo que los servicios propietarios hayan aceptado tanto los metadatos del evento como el inventario de tickets solicitado.

#### Scenario: Ventas falla durante la creación del evento
- **WHEN** el Gateway no puede registrar en Ventas el inventario solicitado después de crear un borrador en Catálogo
- **THEN** devuelve un error explícito y el evento permanece sin publicar e inaccesible en el catálogo público

### Requirement: Respuestas explícitas ante fallos de servicios
El Gateway MUST informar explícitamente la indisponibilidad de un servicio interno y MUST NOT devolver una respuesta con apariencia de éxito para una operación no confirmada.

#### Scenario: Un servicio interno requerido no está disponible
- **WHEN** una solicitud requiere un servicio que no está disponible o agota el tiempo de espera
- **THEN** el Gateway devuelve un error de servicio documentado y no afirma que la operación haya tenido éxito

### Requirement: Cantidades de disponibilidad en respuestas compuestas
El Gateway MUST propagar la cantidad de entradas disponibles provista por Ventas en las respuestas de catálogo y de recomendaciones, sin eliminar los campos de disponibilidad existentes.

#### Scenario: Catálogo con cantidades actuales
- **WHEN** el Gateway compone una respuesta pública de eventos y Ventas responde cantidades válidas
- **THEN** cada evento incluye su cantidad actual de entradas disponibles junto con el estado de disponibilidad compatible

#### Scenario: Recomendaciones con cantidades actuales
- **WHEN** el Gateway devuelve recomendaciones elegibles y Ventas responde cantidades válidas
- **THEN** cada recomendación incluye la cantidad actual de entradas disponibles junto con el estado de disponibilidad compatible

#### Scenario: Fallo de Ventas al componer datos de disponibilidad
- **WHEN** Ventas no responde o entrega una respuesta que no permite determinar la disponibilidad requerida
- **THEN** el Gateway devuelve el error de servicio explícito aplicable y no inventa cantidades ni disponibilidad

### Requirement: Revalidación cuantitativa de recomendaciones en caché
El Gateway MUST consultar Ventas al servir una recomendación desde caché, actualizar las cantidades devueltas y excluir los eventos cuya cantidad actual sea cero.

#### Scenario: Acierto de caché con inventario reducido
- **WHEN** una entrada de recomendaciones aún vigente contiene un evento cuya cantidad cambió después de ser cacheada
- **THEN** el Gateway devuelve la cantidad actual consultada en Ventas en lugar del valor almacenado

#### Scenario: Acierto de caché con evento agotado
- **WHEN** una entrada de recomendaciones aún vigente contiene un evento cuya cantidad actual en Ventas es cero
- **THEN** el Gateway no devuelve ese evento en la respuesta de recomendaciones

### Requirement: Verificación vigente de estado de cuenta
El Gateway MUST verificar el estado vigente de la cuenta antes de autorizar una operación protegida.

#### Scenario: Cuenta desactivada entre solicitudes
- **WHEN** una cuenta se desactiva después de haber iniciado sesión
- **THEN** el Gateway rechaza sus solicitudes posteriores protegidas

### Requirement: Coordinación de baja sin referencias
El Gateway MUST confirmar la ausencia de referencias con los servicios propietarios antes de informar una baja física exitosa.

#### Scenario: Verificación distribuida fallida
- **WHEN** un servicio requerido no puede confirmar referencias
- **THEN** el Gateway no elimina la cuenta y devuelve un error explícito

### Requirement: Consulta administrativa de historial de compras
El Gateway MUST permitir que únicamente un administrador consulte el historial
de compras de un usuario, sin modificar las compras existentes.

#### Scenario: Administrador consulta compras de una cuenta
- **WHEN** un administrador solicita el historial de compras de un usuario existente
- **THEN** el Gateway devuelve el historial confirmado por Ventas

### Requirement: Notificación de cambios de cola
El Gateway MUST notificar al cliente autenticado los cambios de estado de su solicitud mediante un canal de servidor a cliente y mantener consulta HTTP como respaldo.

#### Scenario: Cliente conectado
- **WHEN** cambia el estado o posición de una solicitud del cliente
- **THEN** el cliente recibe una notificación sin exponer solicitudes ajenas

#### Scenario: Cliente desconectado
- **WHEN** el cliente no tiene un canal activo
- **THEN** puede recuperar el estado vigente mediante la consulta autenticada

### Requirement: Backpressure explícito
El Gateway MUST rechazar nuevas solicitudes cuando la cola del evento alcance el límite configurado.

#### Scenario: Capacidad de cola agotada
- **WHEN** una cola activa alcanza su máximo pendiente
- **THEN** el Gateway devuelve un rechazo explícito sin registrar una solicitud adicional

### Requirement: Coordinación autorizada de devoluciones
El Gateway MUST autorizar solicitudes de devolución para clientes y decisiones para administradores antes de coordinarlas con el servicio propietario.

#### Scenario: Rol no autorizado
- **WHEN** un rol distinto intenta solicitar o decidir una devolución fuera de sus permisos
- **THEN** el Gateway rechaza la operación antes de modificar datos

### Requirement: Resultado confirmado de devolución
El Gateway MUST informar una devolución aprobada solo después de confirmar el reintegro simulado y la restauración de inventario.

#### Scenario: Falla de restauración
- **WHEN** falla una dependencia requerida antes de confirmar la devolución
- **THEN** el Gateway devuelve un error explícito y no informa una aprobación exitosa

### Requirement: Contratos públicos de devolución
El Gateway MUST exponer contratos para solicitar una devolución propia, consultar su historial y decidir solicitudes pendientes. La solicitud MUST incluir una clave de idempotencia, el motivo obligatorio y las entradas seleccionadas; la decisión MUST incluir el motivo administrativo.

#### Scenario: Solicitud con contrato incompleto
- **WHEN** falta el motivo, la clave de operación o una entrada seleccionada
- **THEN** el Gateway rechaza la solicitud antes de contactar a Ventas

### Requirement: Administración visible de devoluciones
El Gateway MUST permitir que la interfaz administrativa consulte solicitudes pendientes y resuelva únicamente las pendientes, mostrando los datos auditables devueltos por Ventas.

#### Scenario: Administrador consulta solicitudes pendientes
- **WHEN** un administrador abre la sección de devoluciones
- **THEN** recibe identificador, cliente, evento, entradas, motivo, reintegro simulado y estado de cada solicitud pendiente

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

### Requirement: Recomendaciones exclusivas de clientes
El Gateway MUST permitir la consulta de recomendaciones únicamente al rol `cliente` y MUST usar el identificador del JWT para consultar solamente su historial.

#### Scenario: Solicitud no autenticada o con otro rol
- **GIVEN** falta un JWT válido o el usuario no tiene rol cliente
- **WHEN** consulta recomendaciones
- **THEN** Gateway devuelve 401 o 403 y no consulta el historial de Ventas.

#### Scenario: Fallo de un microservicio
- **GIVEN** Catálogo o Ventas no responde o supera el tiempo de espera
- **WHEN** Gateway genera las recomendaciones
- **THEN** devuelve 503 o 504 sin inventar eventos ni disponibilidad.

### Requirement: Presentación integrada en Eventos
La pantalla de Eventos MUST mostrar la sección «Recomendados para vos» solamente para clientes autenticados que tengan recomendaciones disponibles.

La sección se muestra antes de «Todos los eventos», con la leyenda «Descubrí eventos seleccionados según tus intereses», manteniendo las tarjetas, afiches, enlaces y estilos existentes, sin agregar una nueva pestaña de navegación.

#### Scenario: Cliente autenticado
- **GIVEN** existe una sesión válida con rol `cliente`
- **WHEN** el cliente ingresa al catálogo
- **THEN** el frontend solicita las recomendaciones automáticamente y muestra la sección Recomendados para vos solamente cuando existan eventos para recomendar, conservando las tarjetas, motivos, afiches, fechas, ciudades, precios y enlaces al detalle.

#### Scenario: Cliente sin recomendaciones
- **GIVEN** el cliente no tiene compras activas que permitan conocer sus preferencias o no existen eventos para recomendar
- **WHEN** ingresa al catálogo
- **THEN** se oculta la sección Recomendados para vos y el catálogo continúa funcionando normalmente.

#### Scenario: Sesión ausente, rol distinto o fallo del recomendador
- **GIVEN** no hay una sesión de cliente o falla temporalmente el sistema de recomendaciones
- **WHEN** se carga el catálogo
- **THEN** el catálogo completo, el buscador y los filtros siguen disponibles y no se muestran recomendaciones personalizadas a visitantes, organizadores ni administradores.
