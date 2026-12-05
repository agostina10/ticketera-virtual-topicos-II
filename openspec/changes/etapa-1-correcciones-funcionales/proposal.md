# Proposal

## Why

Durante las pruebas realizadas en la primera etapa del proyecto se detectaron algunos problemas relacionados con el registro de usuarios, los permisos, los filtros de búsqueda y la compra de entradas.

También surgió la necesidad de mejorar la gestión de eventos, permitir diferentes distribuciones de asientos, configurar precios según la ubicación y facilitar la carga de imágenes.

El objetivo de este cambio es mejorar y completar las funcionalidades de la Ticketera Virtual, manteniendo la arquitectura de microservicios, la integridad de los datos y la estética original de la aplicación.

## What Changes

- Mejorar el registro de usuarios, las validaciones y los mensajes de error.
- Asignar automáticamente los roles según el dominio del correo electrónico: `administrador.tkt.com` para administradores, `organizador.tkt.com` para organizadores y cliente para los demás dominios. Esta modalidad se utiliza para la demostración del proyecto y requiere controles adicionales para su uso en producción.
- Incorporar perfiles personales y verificar que los datos de los usuarios se almacenen correctamente en PostgreSQL.
- Adaptar las pantallas y funcionalidades según el rol del usuario autenticado.
- Permitir que los administradores gestionen los usuarios y eventos de la plataforma.
- Permitir que los organizadores creen, consulten, editen y publiquen sus propios eventos.
- Permitir la edición de eventos únicamente cuando se encuentren en estado borrador.
- Restringir la eliminación de eventos al administrador, siempre que no tengan compras asociadas.
- Mejorar los filtros de búsqueda por nombre, ciudad, categoría y fecha.
- Conservar los 15 eventos de demostración iniciales e incorporar 20 nuevos eventos con sus correspondientes afiches, ciudades, categorías, fechas y precios.
- Permitir configurar la cantidad de filas y asientos de cada evento.
- Incorporar la posibilidad de establecer un precio único o diferentes precios según la ubicación de los asientos.
- Utilizar colores para diferenciar las categorías preferencial, intermedia y económica.
- Almacenar el nombre, la fila, la posición, la categoría y el precio de cada asiento en la base de datos.
- Incorporar una nueva migración con Alembic sin modificar las migraciones aplicadas anteriormente.
- Permitir la compra de una o varias entradas numeradas y entradas de acceso general.
- Mantener los controles de concurrencia e idempotencia para evitar la doble venta y la duplicación de compras.
- Mostrar los asientos disponibles y ocupados, junto con el importe total de la compra.
- Incorporar la confirmación de compra y el historial personal de cada cliente.
- Reemplazar el campo URL de las imágenes por un selector de archivos desde la computadora.
- Validar el formato, contenido y tamaño de las imágenes, almacenar los archivos y guardar su referencia en PostgreSQL.
- Mantener los afiches existentes y utilizar una imagen predeterminada cuando no se seleccione ninguna.
- Identificar y eliminar los datos generados durante las pruebas, incluyendo usuarios, eventos y compras sintéticas autorizadas, realizando previamente los respaldos correspondientes.
- Mantener separados los datos de funcionamiento de la aplicación y los datos utilizados durante las pruebas.
- Incorporar una configuración que permita verificar las conexiones a las bases de pruebas antes de ejecutar pytest.
- Mantener las instrucciones para iniciar Gateway, Catálogo, Ventas y el frontend desde PowerShell.
- Actualizar las pruebas automatizadas, la documentación y las especificaciones de OpenSpec.
- Validar y archivar el change una vez que las funcionalidades y tareas correspondientes estén verificadas.

## Capabilities

### New Capabilities

- **password-recovery:** recuperación de contraseña mediante tokens temporales y de un solo uso.
- **dynamic-event-catalog:** catálogo dinámico de eventos con información real, filtros de búsqueda y detalle de cada evento.
- **purchase-history:** consulta del historial de compras del usuario autenticado.
- **test-event-seed:** carga de los 35 eventos de demostración y sus inventarios, evitando la duplicación de registros y preservando los datos válidos.

### Modified Capabilities

- **autenticacion:** mejoras en el registro, validaciones, asignación de roles, recuperación de contraseña y manejo de sesiones.
- **api-gateway:** validación de permisos, consulta del perfil personal y comunicación con los servicios de Catálogo y Ventas.
- **catalogo:** incorporación de información de los eventos, filtros de búsqueda, gestión de imágenes y control de publicación.
- **gestion-eventos:** creación, consulta, edición de borradores, publicación y eliminación de eventos según los permisos correspondientes.
- **compra tickets:** selección dinámica de asientos, precios diferenciados, compra de múltiples entradas y acceso general.
- **ventas:** gestión del inventario configurable, disponibilidad de entradas, almacenamiento de precios, control de concurrencia e idempotencia de las compras.

## Impact

Los cambios afectan principalmente a los microservicios Gateway, Catálogo y Ventas, las bases de datos PostgreSQL, las migraciones, las pantallas del frontend, las pruebas automatizadas y la documentación del proyecto.

Se mantiene la arquitectura existente y se reutilizan las tecnologías y mecanismos implementados anteriormente, como JWT, SQLAlchemy, Alembic, las transacciones y la idempotencia.

Las modificaciones en el inventario permiten trabajar con diferentes distribuciones de asientos y precios, sin modificar los identificadores ni los datos históricos válidos.

La incorporación de la carga de imágenes facilita la creación de eventos por parte de los organizadores y administradores.

También se mejora la configuración de las pruebas mediante el uso de bases de datos independientes, evitando que las ejecuciones de pytest afecten los datos utilizados por la aplicación.

Se mantienen los colores, la tipografía y el diseño original de la Ticketera Virtual.

El objetivo de estas modificaciones es completar y mejorar el funcionamiento de la Etapa I – Core, garantizando que las funcionalidades desarrolladas coincidan con las especificaciones y los requerimientos del proyecto.