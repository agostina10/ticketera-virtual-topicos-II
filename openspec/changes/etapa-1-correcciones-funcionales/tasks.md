# Tasks

## 1. Registro y autenticación

- [x] 1.1 Incorporar validaciones de nombre, correo electrónico y contraseña.
- [x] 1.2 Incorporar confirmación de contraseña y validar su coincidencia.
- [x] 1.3 Normalizar los correos electrónicos y evitar registros duplicados.
- [x] 1.4 Utilizar bcrypt para almacenar contraseñas y asignar roles según el dominio del correo electrónico.
- [x] 1.5 Incorporar mensajes de error para cuentas duplicadas y acceso a la recuperación de contraseña.
- [x] 1.6 Incorporar recuperación de contraseña mediante tokens temporales y de un solo uso.
- [x] 1.7 Implementar autenticación mediante JWT, vencimiento de sesiones y cierre de sesión.

## 2. Integración del frontend

- [x] 2.1 Conectar el formulario de acceso y registro con el backend mediante fetch.
- [x] 2.2 Integrar el catálogo con GET /eventos y mostrar información real.
- [x] 2.3 Implementar filtros por nombre, ciudad, categoría y fecha.
- [x] 2.4 Generar vistas de detalle utilizando el identificador del evento.
- [x] 2.5 Mantener los estilos, colores y tipografía originales.

## 3. Catálogo y eventos

- [x] 3.1 Incorporar ciudad, categoría, precio, imagen, capacidad y modalidad a los eventos.
- [x] 3.2 Preparar migraciones para incorporar los nuevos datos de los eventos.
- [x] 3.3 Exponer la información de eventos mediante Catálogo y Gateway.
- [x] 3.4 Incorporar la asociación de imágenes a los eventos.
- [x] 3.5 Crear un seed inicial de 15 eventos de demostración.
- [x] 3.6 Incorporar precios de referencia entre $150 y $500.
- [x] 3.7 Implementar un seed idempotente que no duplique ni elimine registros existentes.
- [x] 3.8 Incorporar afiches originales relacionados con los eventos.

## 4. Inventario y compras

- [x] 4.1 Exponer la consulta de asientos, zonas y disponibilidad por evento.
- [x] 4.2 Incorporar un mapa dinámico de asientos y bloquear los ocupados.
- [x] 4.3 Calcular el importe de la compra utilizando los precios del backend.
- [x] 4.4 Confirmar las compras mediante POST /compras y controlar la idempotencia.
- [x] 4.5 Implementar controles de concurrencia para evitar la doble venta.
- [x] 4.6 Mostrar eventos agotados y controlar la disponibilidad insuficiente.
- [x] 4.7 Incorporar la consulta de compras del usuario autenticado.
- [x] 4.8 Integrar el historial de compras en el frontend.

## 5. Pruebas y seguridad

- [x] 5.1 Incorporar pruebas de registro, validaciones y cuentas duplicadas.
- [x] 5.2 Incorporar pruebas de recuperación de contraseña.
- [x] 5.3 Incorporar pruebas de autenticación JWT y permisos por rol.
- [x] 5.4 Incorporar pruebas de filtros, detalle de eventos y disponibilidad.
- [x] 5.5 Incorporar pruebas de inventario, compras e historial.
- [x] 5.6 Configurar bases de datos aisladas para ejecutar las pruebas.
- [x] 5.7 Ejecutar pruebas de concurrencia e idempotencia.
- [x] 5.8 Actualizar la documentación de las APIs y las pantallas del frontend.

## 6. Registro, sesiones y permisos por rol

- [x] 6.1 Mostrar mensajes de validación comprensibles y evitar errores como [object Object].
- [x] 6.2 Mostrar el mensaje de registro exitoso y limpiar los campos del formulario.
- [x] 6.3 Aplicar permisos según el rol y evitar que el usuario envíe arbitrariamente un rol desde el formulario. La asignación se realiza en el backend según el dominio del correo, como decisión del prototipo académico.
- [x] 6.4 Adaptar la navegación, identidad visible y cierre de sesión según el rol.
- [x] 6.5 Incorporar endpoints protegidos para la gestión administrativa de usuarios y eventos.
- [x] 6.6 Documentar la autenticación y los permisos de los usuarios.

## 7. Catálogo, filtros y eventos de demostración

- [x] 7.1 Unificar las categorías Música y Música en vivo en los filtros, conservando las etiquetas originales.
- [x] 7.2 Incorporar 20 eventos adicionales con sus correspondientes afiches, nombres, ciudades, categorías, fechas y precios.
- [x] 7.3 Configurar horarios, lugares, modalidades e inventarios de los eventos.
- [x] 7.4 Implementar un seed idempotente para los 35 eventos de demostración y sus inventarios.
- [x] 7.5 Completar el catálogo dinámico y la visualización de eventos publicados y agotados.
- [x] 7.6 Documentar los datos de demostración y la ejecución segura del seed.

## 8. Precios, inventario y compras atómicas en Ventas

- [x] 8.1 Revisar la estructura de la base de datos y preparar una migración para incorporar filas, precios y operaciones agrupadas.
- [x] 8.2 Aplicar inicialmente la migración 0002 en la base aislada de Ventas y verificar las restricciones y datos históricos.
- [x] 8.3 Almacenar los precios de referencia de $500, $390 y $150 y los precios de las zonas generales.
- [x] 8.4 Implementar compras de múltiples asientos y cantidades de acceso general mediante transacciones.
- [x] 8.5 Implementar idempotencia mediante cliente_id y operation_id, verificando solicitudes repetidas y conflictivas.
- [x] 8.6 Conservar los precios históricos y evitar recalcular compras anteriores.
- [x] 8.7 Actualizar la documentación de las APIs, migraciones y compras.

## 9. Interfaz de selección, compra e historial

- [x] 9.1 Implementar inicialmente una distribución de tres filas de ocho asientos y una leyenda de precios y estados, posteriormente ampliada a distribuciones configurables.
- [x] 9.2 Permitir seleccionar múltiples asientos y calcular el importe total.
- [x] 9.3 Incorporar un selector de cantidad para entradas de acceso general.
- [x] 9.4 Mostrar la confirmación de compra y el historial privado del cliente.
- [x] 9.5 Mantener la estética original y solicitar autenticación antes de confirmar una compra.
- [x] 9.6 Actualizar la documentación del recorrido de compra.

## 10. Inicio de demostración en PowerShell

- [x] 10.1 Preparar un comando PowerShell para iniciar los cuatro servidores utilizando .env.test y verificar los puertos.
- [x] 10.2 Incorporar controles de funcionamiento de los servicios y detención de los procesos iniciados.
- [x] 10.3 Documentar los comandos de inicio, detención y resolución de problemas.

## 11. Validación segura y aceptación

- [x] 11.1 Verificar que las pruebas de microservicios utilicen las tres bases PostgreSQL aisladas.
- [x] 11.2 Identificar las pruebas heredadas del monolito que requieren una base de datos independiente.
- [x] 11.3 Ejecutar las verificaciones y pruebas de regresión correspondientes a las correcciones iniciales.
- [x] 11.4 Realizar las pruebas funcionales iniciales desde el navegador utilizando los cuatro servidores.

## 12. Registro, perfiles y gestión de usuarios

- [x] 12.1 Verificar la asignación automática de roles según el dominio del correo electrónico.
- [x] 12.2 Verificar la persistencia de usuarios y roles en PostgreSQL.
- [ ] 12.3 Completar la verificación manual del perfil personal y la visualización de los datos del usuario autenticado.
- [ ] 12.4 Completar la verificación de la gestión administrativa de usuarios y los permisos de cada rol.
- [ ] 12.5 Actualizar las especificaciones de autenticación y documentar las limitaciones de seguridad del registro por dominio.

## 13. Inventario configurable y precios diferenciados

- [x] 13.1 Incorporar un modelo de asiento con nombre, fila, posición, categoría y precio unitario.
- [x] 13.2 Permitir configurar diferentes cantidades de filas y asientos por fila.
- [x] 13.3 Permitir elegir entre precio único y precios diferenciados.
- [x] 13.4 Incorporar las categorías preferencial, intermedia y económica con colores y precios configurables.
- [x] 13.5 Actualizar los contratos de comunicación entre Gateway, Catálogo y Ventas.
- [x] 13.6 Crear la migración Alembic 0003 para flexibilizar las restricciones de filas y posiciones.
- [ ] 13.7 Completar la verificación de preservación de compras e inventarios históricos después de las migraciones.
- [x] 13.8 Actualizar crear-evento.html con la configuración dinámica y vista previa de los asientos.
- [x] 13.9 Actualizar entradas.html para representar dinámicamente filas, posiciones, categorías, precios y estados.
- [ ] 13.10 Completar la verificación específica de compras de múltiples asientos con precios diferentes, concurrencia e idempotencia sobre el nuevo inventario configurable.
- [x] 13.11 Mantener el funcionamiento de los eventos de acceso general con precio único por zona.

## 14. Gestión y edición de eventos

- [x] 14.1 Verificar la creación y publicación de eventos por organizadores y administradores.
- [x] 14.2 Mostrar los eventos propios del organizador con información y estados reales.
- [ ] 14.3 Completar la verificación de la consulta de eventos publicados y borradores autorizados.
- [x] 14.4 Incorporar la edición de borradores recuperando los datos persistidos del evento.
- [ ] 14.5 Completar la modificación y verificación del inventario de borradores sin afectar la integridad de los servicios.
- [ ] 14.6 Garantizar que solamente puedan editarse eventos en estado borrador, tanto desde el frontend como desde las APIs.
- [ ] 14.7 Restringir la eliminación de eventos exclusivamente al administrador, con confirmación, ausencia de compras asociadas y coordinación entre Catálogo y Ventas.
- [ ] 14.8 Completar las pruebas de permisos, propiedad de eventos y rechazo de operaciones no autorizadas.

## 15. Carga y gestión de imágenes

- [x] 15.1 Reemplazar el campo URL por un selector de imágenes desde la computadora.
- [x] 15.2 Incorporar una vista previa del afiche seleccionado.
- [x] 15.3 Implementar un endpoint protegido para cargar imágenes.
- [ ] 15.4 Completar las pruebas específicas de formato, contenido, tamaño y nombres seguros de los archivos.
- [ ] 15.5 Verificar que las imágenes almacenadas por Catálogo y sus referencias en PostgreSQL permanezcan disponibles después de reiniciar los servicios.
- [ ] 15.6 Verificar el funcionamiento de la imagen predeterminada cuando no se seleccione un afiche.
- [x] 15.7 Verificar la visualización de imágenes nuevas y existentes conservando la estética original.

## 16. Limpieza segura de datos de prueba

- [x] 16.1 Identificar los eventos sintéticos de prueba mediante sus identificadores.
- [x] 16.2 Verificar las compras y los inventarios asociados antes de realizar la limpieza.
- [x] 16.3 Realizar respaldos de las bases Gateway, Catálogo y Ventas y verificar su legibilidad.
- [x] 16.4 Realizar una limpieza excepcional y autorizada de 25 eventos de prueba, 31 compras sintéticas, 31 operaciones de compra, 25 asientos y 10 zonas de inventario.
- [ ] 16.5 Completar la verificación de preservación de eventos originales, afiches, usuarios válidos y compras no relacionadas con las pruebas.
- [ ] 16.6 Verificar nuevamente el funcionamiento del catálogo y la idempotencia del seed después de la limpieza.
- [x] 16.7 Identificar y eliminar 166 usuarios de prueba autorizados, verificando previamente que no tengan eventos ni compras asociados.
- [x] 16.8 Incorporar tests/conftest.py para controlar las conexiones a las bases de datos antes de ejecutar pytest.
- [x] 16.9 Verificar que después de ejecutar las pruebas no vuelvan a aparecer los usuarios y eventos de prueba identificados durante la limpieza.

## 17. Verificación y cierre definitivo de Etapa I

- [ ] 17.1 Actualizar proposal.md, design.md y las especificaciones según las decisiones tomadas durante el desarrollo.
- [x] 17.2 Ejecutar la migración 0003 primero en la base PostgreSQL aislada y posteriormente en la base utilizada por la aplicación, con autorización y respaldo.
- [x] 17.3 Ejecutar pruebas unitarias, integración, regresión, concurrencia e idempotencia. Último resultado local: 156 pruebas aprobadas, 0 fallidas, 7 omitidas y 1 advertencia.
- [ ] 17.4 Completar la aceptación manual del recorrido de administrador, organizador y cliente.
- [ ] 17.5 Completar la verificación de creación, edición, publicación, eliminación, carga de imágenes y compra de entradas.
- [x] 17.6 Mantener los colores, tipografía y estilos originales de la aplicación.
- [ ] 17.7 Completar README.md, CONTRIBUTE.md y la bitácora de desarrollo.
- [ ] 17.8 Comparar las funcionalidades implementadas con los requerimientos originales de la Etapa I.
- [ ] 17.9 Ejecutar openspec validate --strict y git diff --check sobre las correcciones finales.
- [ ] 17.10 Archivar el change únicamente después de completar y verificar las tareas requeridas.
- [ ] 17.11 Realizar commit y push de las correcciones finales a GitHub.
- [ ] 17.12 Verificar la compatibilidad de tests/conftest.py con GitHub Actions y la ejecución de integración continua.

## Workflow follow-up

- Mantener las pruebas automatizadas separadas de las bases utilizadas por la aplicación.
- Utilizar .env.test para configurar las conexiones de pruebas.
- No ejecutar migraciones, seeds ni operaciones destructivas sobre las bases actuales sin autorización.
- Realizar respaldos antes de modificar o eliminar información existente.
- No incluir contraseñas, tokens, archivos de configuración privados ni respaldos en GitHub.
- Mantener actualizados los documentos de OpenSpec.
- Registrar las decisiones técnicas y los resultados de las pruebas.
- No archivar el change hasta completar las verificaciones correspondientes.

## Resultados de la última ejecución de pruebas

- Pruebas aprobadas: 156.
- Pruebas fallidas: 0.
- Pruebas omitidas: 7.
- Advertencias: 1.

Las pruebas omitidas corresponden a pruebas heredadas del monolito que requieren una base de datos aislada adicional.

La advertencia corresponde a una dependencia de las herramientas de testing.

## Bases de datos utilizadas para pruebas

- ticketera_gateway_test
- ticketera_catalogo_test
- ticketera_ventas_test

Se incorporó tests/conftest.py para verificar las conexiones y evitar que las pruebas automatizadas utilicen las bases de datos de funcionamiento de la aplicación.

## Estado de la Etapa I

Las funcionalidades principales del Core se encuentran implementadas.

El cierre definitivo queda sujeto a completar las verificaciones pendientes, actualizar las especificaciones de OpenSpec y registrar los cambios finales en GitHub.