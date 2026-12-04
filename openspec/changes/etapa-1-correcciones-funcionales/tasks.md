Tasks
1. Registro y autenticación
- [x] 1.1 Añadir normalización y validaciones de nombre, correo y contraseña en Usuario y verificar pruebas de 422 y duplicados.
- [x] 1.2 Añadir confirmación de contraseña y política documentada; verificar coincidencia y rechazo de contraseñas débiles.
- [x] 1.3 Normalizar correos antes de insertar y consultar; verificar unicidad con un registro repetido.
- [x] 1.4 Mantener bcrypt y asignación cliente; verificar que el hash no sea reversible y el rol correcto.
- [x] 1.5 Actualizar mensajes de duplicado y enlace de recuperación; verificar el texto exacto y el estado 409.
- [x] 1.6 Incorporar recuperación con token temporal y persistencia preparada; verificar vencido, reutilizado y restablecimiento válido.
- [x] 1.7 Mantener manejo JWT, vencimiento, roles y cierre de sesión del frontend; verificar 401, 403 y logout.
2. Integración del frontend
- [x] 2.1 Transformar acceso.html en formulario real con fetch; verificar registro, login, errores y recuperación.
- [x] 2.2 Integrar el catálogo con GET /eventos y estados de carga; verificar datos reales y contador dinámico.
- [x] 2.3 Implementar filtros por nombre, ciudad, categoría y fecha; verificar combinación y mensaje sin resultados.
- [x] 2.4 Generar páginas o vistas de detalle por evento_id; verificar publicado existente y no encontrado.
- [x] 2.5 Mantener estilos actuales y prototipo visual; verificar que no haya referencias estáticas engañosas.
3. Catálogo y eventos
- [x] 3.1 Extender modelos y payload de eventos con ciudad, categoría, precio, imagen, capacidad y modalidad.
- [x] 3.2 Preparar migraciones para los nuevos metadatos; verificar SQL y estado sin aplicarlas.
- [x] 3.3 Exponer el evento seleccionado desde Catálogo y Gateway; verificar contrato completo y borradores excluidos.
- [x] 3.4 Permitir carga de imagen por organizador usando rutas o archivos autorizados; verificar asociaciones válidas.
- [x] 3.5 Crear seed de aproximadamente 15 eventos de música y teatro; verificar 5 ciudades y categorías requeridas.
- [x] 3.6 Aplicar precios entre $150 y $500 en el seed; verificar rangos y datos ficticios.
- [x] 3.7 Hacer el seed idempotente y no destructivo; verificar repetición sin duplicados ni eliminaciones.
- [x] 3.8 Preparar afiches originales con títulos coincidentes; verificar dimensiones uniformes y nombres asociados.
4. Inventario y compras
- [x] 4.1 Exponer consulta pública de asientos y zonas por evento; verificar disponibles, vendidos y capacidades.
- [x] 4.2 Actualizar entradas.html con mapa dinámico y bloqueo visual de ocupados; verificar recarga y selección real.
- [x] 4.3 Calcular resumen e importe desde datos reales del evento; verificar numerada, general y total.
- [x] 4.4 Confirmar compras por POST /compras y mostrar solo éxito persistido; verificar replay e idempotencia.
- [x] 4.5 Reutilizar concurrencia e integridad existentes; verificar mismo asiento y última unidad.
- [x] 4.6 Mostrar agotados y entradas insuficientes; verificar respuestas sin inventario negativo.
- [x] 4.7 Agregar consulta de compras del usuario; verificar privacidad y estado vacío.
- [x] 4.8 Integrar historial visible en el frontend; verificar que solo muestre compras propias.
5. Pruebas y seguridad
- [x] 5.1 Añadir pruebas unitarias de registro, formato, duplicados y contraseñas.
- [x] 5.2 Añadir pruebas de recuperación vencida, reutilizada y exitosa.
- [x] 5.3 Añadir pruebas de JWT vencido, logout y permisos por rol.
- [x] 5.4 Añadir pruebas de filtros, detalle, eventos agotados y contador dinámico.
- [x] 5.5 Añadir pruebas de inventario, compra numerada, compra general y historial.
- [x] 5.6 Ejecutar solo pruebas aisladas con SQLite o bases temporales autorizadas; verificar que no alteren datos existentes.
- [x] 5.7 Ejecutar pruebas de concurrencia e idempotencia contra una base autorizada o efímera.
- [x] 5.8 Actualizar documentación de API y mockups; verificar comandos y rutas sin secretos.
6. Registro, sesiones y permisos por rol
- [x] 6.1 Adaptar las respuestas de validación del registro y su presentación para errores de campo, correo duplicado y contraseña inválida; verificar que nunca aparezca [object Object].
- [x] 6.2 Mostrar el mensaje exacto de registro exitoso y limpiar todos los campos sin iniciar sesión; verificar texto y limpieza en la interfaz.
- [x] 6.3 Aplicar permisos backend para clientes, organizadores propietarios y administradores, incluida la prohibición de escalar el rol desde el registro; verificar 401/403 y límites de propiedad.
- [x] 6.4 Adaptar navegación, identidad visible y cierre de sesión según rol; verificar cliente, organizador, administrador y usuario anónimo.
- [x] 6.5 Completar la gestión administrativa de usuarios y eventos con endpoints protegidos; verificar que solo administradores accedan y que cambios no autorizados no persistan.
- [x] 6.6 Actualizar documentación de autenticación y matriz de permisos; verificar rutas, mensajes y ejemplos sin secretos.
7. Catálogo, filtros y eventos de demostración
- [x] 7.1 Unificar el filtro de Música y Música en vivo preservando la etiqueta de cada afiche; verificar filtros de nombre, ciudad, categoría y fecha individuales y combinados.
- [x] 7.2 Incorporar los 20 eventos nuevos vinculados a sus PNG, con nombres, ciudades, categorías, fechas y precios cotejados; verificar la matriz contra los afiches.
- [x] 7.3 Asignar horarios, lugares y modalidades requeridos, preservando los 15 eventos anteriores; verificar las cinco zonas generales y los 15 inventarios numerados nuevos.
- [x] 7.4 Hacer el seed no destructivo e idempotente para los 35 eventos e inventarios; ejecutarlo dos veces en Catálogo/Ventas aislados y verificar cero duplicados, eliminaciones o cambios de compras existentes.
- [x] 7.5 Completar el catálogo dinámico y detalles para todos los eventos publicados, incluidos estados agotados; verificar disponibilidad y presentación de afiches con proporción intacta.
- [x] 7.6 Actualizar documentación de catálogo, datos de demostración y ejecución segura del seed; verificar comandos contra .env.test.
8. Precios, inventario y compras atómicas en Ventas
- [x] 8.1 Inspeccionar en la base aislada el esquema y referencias de compras/asientos, preparar una migración aditiva para filas, precios y operaciones agrupadas, y verificar que no renombre ni elimine asientos ni pierda compras.
- [x] 8.2 Aplicar la migración solo en ticketera_ventas_test y probar backfill, restricciones, rollback y preservación de identificadores con datos históricos representativos.
- [x] 8.3 Persistir precios ARS 500/390/150 por fila y precio unitario para zonas generales; verificar que la API expone valores del backend y rechaza precios manipulados por el cliente.
- [x] 8.4 Implementar compra multi-asiento y cantidad general con consumo y registro en una transacción; verificar rollback total si falta cualquier asiento/unidad.
- [x] 8.5 Mantener idempotencia por (cliente_id, operation_id) para la operación completa; probar replay idéntico, payload conflictivo, orden distinto de asientos y concurrencia PostgreSQL.
- [x] 8.6 Conservar compras históricas y añadir precio cobrado a nuevas entradas; verificar que historial antiguo sin importe no se recalcula con precios actuales.
- [x] 8.7 Actualizar documentación de API, migraciones y compras; verificar los ejemplos de solicitud y respuesta sin datos sensibles.
9. Interfaz de selección, compra e historial
- [x] 9.1 Implementar escenario, tres filas ordenadas, precios y leyenda de estados en la selección numerada; verificar A1-A8, B1-B8, C1-C8 y bloqueo de ocupados.
- [x] 9.2 Permitir selección de varias butacas y total calculado con precios recibidos del backend; verificar combinación de filas y actualización tras conflicto.
- [x] 9.3 Añadir selector de cantidad para acceso general con disponibles, precio unitario y total; verificar cero, exceso de disponibilidad y compra válida.
- [x] 9.4 Mostrar confirmación agrupada e historial privado con entradas, precios y total; verificar que un cliente no accede a compras ajenas.
- [x] 9.5 Mantener la estética existente y el aviso de inicio de sesión previo a confirmar; verificar todos los estados de compra en navegador.
- [x] 9.6 Actualizar documentación del flujo frontend y lista de aceptación manual; verificar rutas de detalle, compra e historial.
10. Inicio de demostración en PowerShell
- [x] 10.1 Crear un comando PowerShell para cargar .env.test sin imprimir secretos, comprobar puertos 8000/8002/8003/5500 y arrancar los cuatro servidores; verificar rechazo previo si un puerto está ocupado.
- [x] 10.2 Verificar health checks HTTP de Gateway, Catálogo, Ventas y frontend y detener únicamente procesos iniciados por el script; probar inicio, estado, fallo y detención.
- [x] 10.3 Documentar comandos de inicio/detención y troubleshooting; comprobar que las instrucciones funcionan desde la raíz del proyecto y no usan bases actuales.
11. Validación segura y aceptación final
- [x] 11.1 Confirmar que las pruebas de microservicios usan exclusivamente las tres bases PostgreSQL aisladas; verificar nombres de base sin imprimir credenciales ni claves.
- [x] 11.2 Revisar pruebas heredadas del monolito y documentar cómo ejecutarlas con una base aislada que contenga su esquema; no ejecutarlas contra bases actuales.
- [x] 11.3 Ejecutar regresión aislada, concurrencia, idempotencia, preflight de afiches, openspec validate --strict y git diff --check; registrar resultados y corregir fallos.
- [x] 11.4 Completar y registrar pruebas funcionales manuales desde el navegador con los cuatro servidores; mantener el change sin archivar hasta verificarlas.
12. Registro, perfiles y gestión de usuarios
- [ ] 12.1 Verificar la asignación automática de roles según el dominio del correo electrónico.
- [ ] 12.2 Verificar la persistencia de usuarios y roles en PostgreSQL.
- [ ] 12.3 Validar el perfil personal y la visualización de datos reales del usuario autenticado.
- [ ] 12.4 Verificar la gestión administrativa de usuarios y los permisos de cada rol.
- [ ] 12.5 Actualizar las especificaciones de autenticación, documentando las limitaciones de seguridad del registro por dominio.
13. Inventario configurable y precios diferenciados
- [ ] 13.1 Incorporar un modelo de asiento con nombre, fila, posición, categoría y precio unitario.
- [ ] 13.2 Permitir configurar cantidades variables de filas y asientos por fila.
- [ ] 13.3 Permitir elegir entre precio único y precios diferenciados según ubicación.
- [ ] 13.4 Incorporar categorías preferencial, intermedia y económica con precios configurables y colores diferenciados.
- [ ] 13.5 Actualizar los contratos de comunicación entre Gateway, Catálogo y Ventas.
- [ ] 13.6 Crear una nueva migración Alembic para flexibilizar las restricciones de filas y posiciones sin modificar migraciones anteriores.
- [ ] 13.7 Verificar la persistencia de los nuevos inventarios sin alterar compras ni asientos existentes.
- [ ] 13.8 Actualizar crear-evento.html con la configuración dinámica del inventario y la vista previa de distribución.
- [ ] 13.9 Actualizar entradas.html para representar cualquier distribución admitida y mostrar precios, categorías y estados.
- [ ] 13.10 Verificar compras de múltiples asientos con diferentes precios, cálculo del total, concurrencia e idempotencia.
- [ ] 13.11 Mantener el funcionamiento de eventos de acceso general con precio único por zona.
14. Gestión y edición de eventos
- [ ] 14.1 Verificar la creación y publicación de eventos por organizadores y administradores.
- [ ] 14.2 Mostrar eventos propios del organizador con información y estados reales.
- [ ] 14.3 Habilitar la acción Ver evento para consultar eventos publicados y borradores autorizados.
- [ ] 14.4 Habilitar Continuar edición recuperando los datos persistidos del borrador.
- [ ] 14.5 Permitir modificar datos e inventario de borradores sin comprometer la integridad de los servicios.
- [ ] 14.6 Permitir editar información de eventos publicados sin afectar entradas vendidas.
- [ ] 14.7 Implementar eliminación segura de borradores con confirmación y coordinación entre Catálogo y Ventas.
- [ ] 14.8 Verificar permisos de propiedad, gestión administrativa y rechazo de acciones no autorizadas.
15. Carga y gestión de imágenes
- [ ] 15.1 Reemplazar el campo URL por un selector de imágenes desde la computadora.
- [ ] 15.2 Incorporar vista previa del afiche seleccionado.
- [ ] 15.3 Implementar un endpoint protegido para cargar imágenes.
- [ ] 15.4 Validar formato, contenido, tamaño y nombre seguro de los archivos.
- [ ] 15.5 Almacenar las imágenes en una ubicación persistente gestionada por Catálogo y registrar su referencia en PostgreSQL.
- [ ] 15.6 Incorporar una imagen predeterminada cuando el evento no tenga afiche.
- [ ] 15.7 Verificar la visualización de imágenes nuevas y existentes conservando la estética original.
16. Limpieza segura de datos de prueba
- [ ] 16.1 Identificar eventos de prueba y borradores duplicados mediante sus identificadores.
- [ ] 16.2 Verificar compras e inventarios asociados antes de eliminar eventos.
- [ ] 16.3 Preparar respaldos de las bases involucradas antes de realizar operaciones destructivas.
- [ ] 16.4 Eliminar únicamente eventos de prueba autorizados y sin compras asociadas, coordinando Catálogo y Ventas.
- [ ] 16.5 Preservar eventos originales, afiches, usuarios y compras existentes.
- [ ] 16.6 Verificar que la limpieza no afecte el funcionamiento del catálogo ni la idempotencia del seed.
17. Verificación y cierre definitivo de Etapa I
- [ ] 17.1 Actualizar proposal.md, design.md y las especificaciones afectadas por las nuevas decisiones.
- [ ] 17.2 Ejecutar las nuevas migraciones primero sobre bases PostgreSQL aisladas.
- [ ] 17.3 Ejecutar pruebas unitarias, integración, regresión, concurrencia e idempotencia.
- [ ] 17.4 Verificar manualmente el recorrido completo de administrador, organizador y cliente.
- [ ] 17.5 Verificar creación, edición, publicación, eliminación, carga de imágenes y compra de entradas.
- [ ] 17.6 Comprobar que se mantienen los colores, tipografía y estilos originales.
- [ ] 17.7 Actualizar la documentación técnica, CONTRIBUTE.md y la bitácora de desarrollo.
- [ ] 17.8 Contrastar los resultados con los requerimientos originales de la Etapa I.
- [ ] 17.9 Ejecutar openspec validate --strict y git diff --check.
- [ ] 17.10 Archivar el change únicamente después de verificar todas las tareas requeridas.
- [ ] 17.11 Realizar commit y push de las correcciones finales a GitHub.
Workflow follow-up
- No ejecutar migraciones ni importadores sobre las bases actuales sin autorización expresa.
- No archivar ni cerrar la change hasta que las pruebas requeridas estén verificadas.
- Revisar los cambios con el responsable antes de aplicar migraciones o seed.