# Design

## Context

La Ticketera Virtual utiliza una arquitectura de microservicios compuesta por Gateway, Catálogo y Ventas, con bases de datos PostgreSQL independientes.

El sistema utiliza JWT para la autenticación, permisos según el rol del usuario, transacciones para las compras y mecanismos de concurrencia e idempotencia.

Durante el desarrollo se incorporaron mejoras en el registro de usuarios, los perfiles personales, la gestión de eventos, los filtros de búsqueda, la configuración de asientos, los precios diferenciados y la carga de imágenes.

También se incorporaron nuevas migraciones con Alembic y una configuración para ejecutar las pruebas automatizadas en bases de datos aisladas.

Se busca completar el funcionamiento de la Etapa I - Core, manteniendo la arquitectura, la integridad de los datos y la estética original de la aplicación.

## Goals / Non-Goals

### Goals

- Aplicar permisos según el rol y la propiedad de los eventos.
- Incorporar perfiles personales con datos reales de los usuarios.
- Adaptar la navegación según el usuario autenticado.
- Conservar los 35 eventos de demostración y sus correspondientes afiches.
- Permitir configurar diferentes cantidades de filas y asientos.
- Permitir establecer un precio único o precios diferenciados según la ubicación.
- Permitir la compra de múltiples entradas numeradas y de acceso general.
- Evitar la doble venta de entradas mediante mecanismos de concurrencia.
- Evitar la duplicación de compras mediante idempotencia.
- Permitir la creación, consulta, edición y publicación de eventos.
- Permitir la edición únicamente de eventos en estado borrador.
- Restringir la eliminación de eventos al administrador, siempre que no tengan compras asociadas.
- Permitir la carga de imágenes desde la computadora.
- Identificar y eliminar datos sintéticos de prueba previamente autorizados.
- Ejecutar pruebas automatizadas utilizando bases de datos aisladas.
- Mantener los estilos, colores y tipografía originales.

### Non-Goals

- Cambiar completamente la arquitectura existente.
- Incorporar nuevos microservicios que no sean necesarios para el funcionamiento del Core.
- Incorporar sistemas de pago externos.
- Modificar los precios de compras realizadas anteriormente.
- Eliminar eventos reales que tengan compras asociadas.
- Modificar migraciones de base de datos que ya fueron aplicadas.
- Ejecutar operaciones destructivas sin autorización y sin realizar respaldos previamente.

## Decisions

### 1. Arquitectura de microservicios

Se decidió mantener la arquitectura compuesta por tres microservicios:

- Gateway: recibe las solicitudes del frontend, valida la autenticación y los permisos, y coordina la comunicación con los demás servicios.
- Catálogo: administra la información de los eventos, sus categorías, fechas, ubicaciones, imágenes y estados.
- Ventas: administra los asientos, las zonas de acceso general, los precios, la disponibilidad y las compras.

Cada microservicio utiliza su propia base de datos PostgreSQL, lo que permite separar las responsabilidades y los datos de cada servicio.

La comunicación entre los servicios se realiza mediante APIs HTTP.

### 2. Autenticación y roles

Se utiliza JWT para identificar al usuario autenticado y controlar el acceso a las funcionalidades del sistema.

Las contraseñas se almacenan mediante hashes generados con bcrypt.

Se definieron tres roles:

- Administrador: administrador.
- Organizador: event_owner.
- Cliente: cliente.

Para la demostración del proyecto se decidió asignar automáticamente los roles según el dominio del correo electrónico:

- administrador.tkt.com: administrador.
- organizador.tkt.com: organizador.
- Otros dominios: cliente.

El rol se almacena en PostgreSQL y se utiliza al generar el token JWT.

Esta decisión facilita la demostración de los diferentes roles, pero no constituye un mecanismo seguro para un ambiente de producción, ya que sería necesario verificar la identidad y autorización del usuario.

### 3. Perfiles y permisos

Cada usuario puede consultar su perfil personal con los datos almacenados en la base de datos.

Las funcionalidades y opciones de navegación se adaptan según el rol del usuario.

El administrador puede gestionar usuarios y eventos de la plataforma.

El organizador puede crear, consultar, editar borradores y publicar sus propios eventos.

El cliente puede consultar eventos, comprar entradas y visualizar su historial de compras.

Los permisos deben validarse tanto en el frontend como en el backend. Ocultar un botón no reemplaza los controles de seguridad de las APIs.

### 4. Registro y recuperación de contraseña

Se incorporaron validaciones para el nombre, correo electrónico, contraseña y confirmación de contraseña.

Los correos electrónicos se normalizan antes de almacenarse y se controla que no existan cuentas duplicadas.

Se incorporaron mensajes de error comprensibles para el usuario.

La recuperación de contraseña utiliza tokens temporales y de un solo uso.

### 5. Catálogo de eventos

El catálogo obtiene la información de los eventos desde el backend.

Se incorporaron filtros por:

- Nombre.
- Ciudad.
- Categoría.
- Fecha.

Se mantienen las categorías originales de los eventos y se unifican las categorías equivalentes para facilitar las búsquedas.

Los eventos publicados pueden visualizarse desde el catálogo público.

Se conservan los 15 eventos de demostración iniciales y los 20 eventos adicionales previstos, junto con sus afiches y características.

### 6. Inventario configurable

Inicialmente, el inventario numerado utilizaba una distribución fija de tres filas de ocho asientos.

Se decidió modificar esta distribución para permitir que el organizador o administrador configure la cantidad de filas y asientos según las características del evento.

Cada asiento contiene:

- Nombre.
- Fila.
- Posición.
- Categoría.
- Precio unitario.
- Estado de disponibilidad.

Gateway recibe y valida la configuración del evento y envía los datos correspondientes a Catálogo y Ventas.

Ventas vuelve a validar y almacena el inventario en PostgreSQL.

Se mantiene la compatibilidad con los inventarios anteriores.

Los asientos históricos que no tengan precios o posiciones definidos se conservan, pero no se habilitan para la venta hasta contar con una configuración válida.

### 7. Precios de las entradas

Se incorporaron dos modalidades de precios para eventos numerados:

- Precio único para todos los asientos.
- Precios diferenciados según la ubicación.

Para los precios diferenciados se definieron tres categorías:

- Preferencial: color verde.
- Intermedia: color amarillo.
- Económica: color azul.

Los valores iniciales de referencia son:

- Preferencial: $500.
- Intermedia: $390.
- Económica: $150.

Estos precios pueden configurarse durante la creación del evento.

Los eventos de acceso general mantienen un precio por zona.

El microservicio Ventas es responsable de determinar el precio real de cada entrada. No se utiliza como valor definitivo un precio enviado por el cliente desde el frontend.

### 8. Visualización y selección de asientos

Se incorporó una vista previa de la distribución de asientos durante la creación del evento.

La pantalla de selección de entradas representa dinámicamente las filas, posiciones, categorías, precios y estados almacenados en la base de datos.

Los asientos ocupados no pueden seleccionarse.

El cliente puede seleccionar varias entradas y visualizar el importe total antes de confirmar la compra.

Para los eventos de acceso general puede seleccionar la cantidad de entradas que desea comprar, según la disponibilidad.

### 9. Concurrencia

Se utilizan transacciones y mecanismos de bloqueo en PostgreSQL para evitar que dos clientes compren simultáneamente el mismo asiento.

Cuando varios usuarios intentan adquirir una misma entrada, solamente una compra puede confirmarse.

Las demás solicitudes reciben una respuesta de conflicto.

En las compras de acceso general se controla que la cantidad solicitada no supere la disponibilidad.

También se utilizan bloqueos asociados al evento para coordinar operaciones que afectan al inventario.

### 10. Idempotencia

Cada operación de compra utiliza un identificador denominado operation_id.

La combinación del identificador del cliente y el identificador de la operación permite reconocer solicitudes repetidas.

Si el cliente vuelve a enviar una solicitud idéntica, el sistema devuelve la compra existente sin generar una nueva.

Si se reutiliza el mismo identificador con datos diferentes, la solicitud se rechaza.

Esto evita compras duplicadas ante reintentos o problemas de comunicación.

### 11. Compras y transacciones

La compra de múltiples entradas se realiza dentro de una transacción de PostgreSQL.

El sistema verifica la disponibilidad, registra las entradas compradas y actualiza el inventario.

Si alguna de las entradas solicitadas no está disponible, se cancela la operación completa mediante rollback.

De esta manera se evita registrar compras incompletas o generar inconsistencias en el inventario.

Los precios cobrados se almacenan junto con las compras para conservar el importe histórico.

Cuando una compra histórica no tiene un precio registrado, se mantiene ese dato como desconocido, sin recalcularlo utilizando los precios actuales.

### 12. Historial de compras

Cada cliente puede consultar las compras realizadas desde su cuenta.

El historial muestra la información del evento, las entradas adquiridas y los importes registrados.

El acceso al historial requiere autenticación y solamente permite consultar las compras del usuario correspondiente.

### 13. Gestión de eventos

Los organizadores pueden consultar sus propios eventos y visualizar sus estados.

Los administradores pueden consultar y gestionar los eventos de la plataforma.

Se incorporaron acciones para:

- Crear eventos.
- Consultar eventos.
- Editar borradores.
- Publicar eventos.
- Eliminar eventos autorizados.

La edición se limita a los eventos en estado borrador.

Los eventos publicados no pueden editarse.

La modificación de inventarios de borradores debe realizarse de manera coordinada entre Catálogo y Ventas, verificando que no existan compras asociadas.

La modificación completa del inventario de un borrador requiere verificación adicional.

### 14. Eliminación de eventos

Se definió que solamente el administrador podrá eliminar eventos.

Antes de eliminar un evento, el sistema debe verificar que no existan compras asociadas.

La eliminación requiere confirmación del usuario y coordinación entre Catálogo y Ventas.

Si existen compras, la operación debe rechazarse para preservar la información y la integridad de los datos.

Esta restricción debe aplicarse tanto en la interfaz como en las APIs.

La verificación definitiva de estos permisos permanece pendiente.

### 15. Coordinación entre microservicios

Catálogo es responsable de la información de los eventos y Ventas es responsable del inventario y las compras.

Gateway coordina las solicitudes entre ambos servicios.

Como los servicios utilizan bases de datos independientes, no existe una única transacción que abarque todas las operaciones distribuidas.

Por este motivo se utilizan mecanismos de compensación, validaciones, estados intermedios y controles para evitar inconsistencias ante fallos parciales.

Por ejemplo, si se crea un borrador en Catálogo pero falla la creación de su inventario en Ventas, se debe compensar la operación o impedir que el evento sea publicado.

### 16. Carga de imágenes

Se reemplazó el campo de ingreso manual de URL por un selector de archivos desde la computadora.

El usuario puede seleccionar una imagen y visualizarla antes de guardar el evento.

Se admiten los formatos:

- JPG o JPEG.
- PNG.
- WEBP.

El tamaño máximo permitido es de 5 MiB.

Se valida el contenido real del archivo y se generan nombres únicos para evitar conflictos.

Catálogo administra el almacenamiento de las imágenes y PostgreSQL conserva la referencia correspondiente.

Las imágenes se almacenan fuera del repositorio Git.

Se mantiene el uso de los afiches existentes y se contempla una imagen predeterminada cuando el evento no tenga una imagen asignada.

Las imágenes se visualizan manteniendo sus proporciones originales.

La carga y visualización fueron comprobadas manualmente. La persistencia después de reiniciar los servicios y las validaciones específicas de archivos requieren verificación final.

### 17. Migraciones de base de datos

Se utiliza Alembic para administrar los cambios en la estructura de las bases de datos.

La migración 0002 de Ventas incorporó información relacionada con los precios, las posiciones de los asientos y las operaciones de compra agrupadas.

La migración 0003 flexibilizó las restricciones de filas y posiciones para permitir inventarios configurables.

Se decidió crear una nueva migración en lugar de modificar las migraciones aplicadas anteriormente.

La migración 0003 fue aplicada primero en la base de pruebas y posteriormente en la base utilizada por la aplicación, con autorización y respaldo previo.

Se mantienen los identificadores y datos históricos válidos.

### 18. Datos de demostración y seed

Se utiliza un seed para cargar los eventos de demostración y sus inventarios.

El seed debe ser idempotente, es decir, puede ejecutarse nuevamente sin duplicar eventos ni eliminar información existente.

Los eventos de demostración válidos deben diferenciarse de los registros temporales generados durante las pruebas.

### 19. Limpieza de datos de prueba

Durante el desarrollo se identificaron usuarios, eventos y compras sintéticas que habían quedado almacenados en las bases utilizadas por la aplicación.

Se realizaron respaldos de las bases involucradas antes de ejecutar la limpieza.

Se identificaron los registros mediante sus identificadores y características, verificando las referencias existentes.

La limpieza excepcional y autorizada incluyó:

- 25 eventos de prueba.
- 166 usuarios de prueba.
- 31 registros de compra.
- 31 operaciones de compra.
- 25 asientos.
- 10 zonas de inventario.

Esta limpieza corresponde exclusivamente al mantenimiento del entorno de desarrollo y no modifica la regla funcional que impide eliminar eventos con compras asociadas.

Los respaldos se conservaron fuera del repositorio Git y se verificó su legibilidad.

No se realizó una restauración completa de los respaldos.

### 20. Bases de datos de pruebas

Para evitar que las pruebas automatizadas afecten los datos utilizados por la aplicación, se utilizan tres bases PostgreSQL independientes:

- ticketera_gateway_test.
- ticketera_catalogo_test.
- ticketera_ventas_test.

Se utiliza el archivo .env.test para configurar las conexiones correspondientes.

Se incorporó el archivo tests/conftest.py para verificar que las pruebas se ejecuten utilizando las bases autorizadas.

Si alguna conexión no corresponde a una base de pruebas, la ejecución debe detenerse.

Las pruebas heredadas del monolito requieren una base aislada adicional y no deben ejecutarse sobre las bases utilizadas por la aplicación.

### 21. Pruebas automatizadas

Se utiliza pytest para ejecutar las pruebas del sistema.

Se realizaron pruebas de:

- Registro y autenticación.
- Permisos de usuarios.
- Persistencia de datos.
- Comunicación entre microservicios.
- Catálogo y filtros.
- Inventario.
- Compra de entradas.
- Concurrencia.
- Idempotencia.
- Historial de compras.
- Regresión.

La última ejecución local obtuvo los siguientes resultados:

- 156 pruebas aprobadas.
- 0 pruebas fallidas.
- 7 pruebas omitidas.
- 1 advertencia.

Las pruebas omitidas corresponden a funcionalidades heredadas del monolito que requieren una base de datos aislada adicional.

La advertencia corresponde a una dependencia utilizada por las herramientas de testing.

Se verificó que después de ejecutar las pruebas no volvieran a aparecer los usuarios y eventos de prueba identificados durante la limpieza.

La compatibilidad de la nueva configuración de pruebas con GitHub Actions requiere una verificación final.

### 22. Inicio de la aplicación

Se utiliza PowerShell para iniciar los servicios y el frontend.

Los puertos utilizados son:

- Gateway: 8000.
- Catálogo: 8002.
- Ventas: 8003.
- Frontend: 5500.

Se mantienen las instrucciones de inicio y detención de los servicios.

Para las demostraciones aisladas se contempla el uso del script PowerShell configurado con .env.test.

Las APIs pueden consultarse mediante Swagger y los endpoints de health permiten verificar el estado de los servicios.

### 23. Gestión del desarrollo

Se utiliza OpenSpec para definir y organizar los cambios del proyecto.

Cada cambio contiene:

- proposal.md: propuesta y objetivos.
- design.md: decisiones técnicas.
- specs/: especificaciones y requisitos.
- tasks.md: tareas de implementación y verificación.

Se utiliza Visual Studio Code como entorno de desarrollo y GitHub Copilot como herramienta de asistencia para la programación.

Git y GitHub permiten mantener el control de versiones y registrar los cambios realizados.

La documentación se actualiza mediante README.md, CONTRIBUTE.md y la bitácora de desarrollo.

## Risks / Trade-offs

- Registro por dominio: facilita la demostración, pero requiere controles adicionales para un ambiente de producción.
- Compras históricas sin precio: se conserva el importe desconocido para evitar modificar información anterior.
- Inventarios históricos incompletos: se preservan los datos y se bloquea la venta hasta contar con una configuración válida.
- Distribuciones grandes de asientos: requieren pruebas adicionales de rendimiento y capacidad.
- Compras simultáneas: se utilizan transacciones y bloqueos para evitar la doble venta.
- Fallos entre microservicios: se utilizan validaciones, compensaciones y estados intermedios.
- Eliminación de eventos: debe restringirse al administrador y rechazarse cuando existan compras asociadas.
- Carga de imágenes: se valida el formato, contenido y tamaño de los archivos.
- Pérdida de información: se realizan respaldos antes de migraciones y operaciones destructivas.
- Pruebas sobre bases incorrectas: se utilizan bases aisladas y controles mediante conftest.py.
- Puertos ocupados: se verifica la disponibilidad antes de iniciar los servicios.
- Cambios visuales: se mantienen los estilos y proporciones originales de la aplicación.

## Migration Plan

1. Revisar la estructura de las bases de datos y las migraciones existentes.

2. Incorporar las nuevas migraciones sin modificar las revisiones aplicadas anteriormente.

3. Ejecutar las migraciones primero en las bases de pruebas.

4. Verificar la persistencia de los datos, los identificadores y las compras históricas.

5. Ejecutar pruebas de integración, concurrencia, idempotencia y regresión.

6. Realizar respaldos antes de aplicar cambios sobre las bases utilizadas por la aplicación.

7. Aplicar las migraciones correspondientes con autorización previa.

8. Identificar y limpiar exclusivamente los registros sintéticos de prueba autorizados.

9. Verificar el funcionamiento de los roles administrador, organizador y cliente.

10. Verificar la creación, edición y publicación de eventos, la carga de imágenes y la compra de entradas.

11. Completar las verificaciones pendientes de permisos, eliminación, edición de inventarios y persistencia de imágenes.

12. Actualizar las especificaciones, las tareas y la documentación del proyecto.

13. Ejecutar la validación de OpenSpec y revisar los cambios mediante Git.

14. Realizar commit y push de los cambios correspondientes.

15. Archivar el change una vez completadas y verificadas las tareas requeridas.