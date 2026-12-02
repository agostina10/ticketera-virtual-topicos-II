# Tasks

## 1. Registro y autenticación

- [x] 1.1 Añadir normalización y validaciones de nombre, correo y contraseña en Usuario y verificar pruebas de 422 y duplicados.
- [x] 1.2 Añadir confirmación de contraseña y política documentada; verificar coincidencia y rechazo de contraseñas débiles.
- [x] 1.3 Normalizar correos antes de insertar y consultar; verificar unicidad con un registro repetido.
- [x] 1.4 Mantener bcrypt y asignación cliente; verificar que el hash no sea reversible y el rol correcto.
- [x] 1.5 Actualizar mensajes de duplicado y enlace de recuperación; verificar el texto exacto y el estado 409.
- [x] 1.6 Incorporar recuperación con token temporal y persistencia preparada; verificar vencido, reutilizado y restablecimiento válido.
- [x] 1.7 Mantener manejo JWT, vencimiento, roles y cierre de sesión del frontend; verificar 401, 403 y logout.

## 2. Integración del frontend

- [x] 2.1 Transformar acceso.html en formulario real con fetch; verificar registro, login, errores y recuperación.
- [x] 2.2 Integrar el catálogo con GET /eventos y estados de carga; verificar datos reales y contador dinámico.
- [x] 2.3 Implementar filtros por nombre, ciudad, categoría y fecha; verificar combinación y mensaje sin resultados.
- [x] 2.4 Generar páginas o vistas de detalle por evento_id; verificar publicado existente y no encontrado.
- [x] 2.5 Mantener estilos actuales y prototipo visual; verificar que no haya referencias estáticas engañosas.

## 3. Catálogo y eventos

- [x] 3.1 Extender modelos y payload de eventos con ciudad, categoría, precio, imagen, capacidad y modalidad.
- [x] 3.2 Preparar migraciones para los nuevos metadatos; verificar SQL y estado sin aplicarlas.
- [x] 3.3 Exponer el evento seleccionado desde Catálogo y Gateway; verificar contrato completo y borradores excluidos.
- [x] 3.4 Permitir carga de imagen por organizador usando rutas o archivos autorizados; verificar asociaciones válidas.
- [x] 3.5 Crear seed de aproximadamente 15 eventos de música y teatro; verificar 5 ciudades y categorías requeridas.
- [x] 3.6 Aplicar precios entre $150 y $500 en el seed; verificar rangos y datos ficticios.
- [x] 3.7 Hacer el seed idempotente y no destructivo; verificar repetición sin duplicados ni eliminaciones.
- [x] 3.8 Preparar afiches originales con títulos coincidentes; verificar dimensiones uniformes y nombres asociados.

## 4. Inventario y compras

- [x] 4.1 Exponer consulta pública de asientos y zonas por evento; verificar disponibles, vendidos y capacidades.
- [x] 4.2 Actualizar entradas.html con mapa dinámico y bloqueo visual de ocupados; verificar recarga y selección real.
- [x] 4.3 Calcular resumen e importe desde datos reales del evento; verificar numerada, general y total.
- [x] 4.4 Confirmar compras por POST /compras y mostrar solo éxito persistido; verificar replay e idempotencia.
- [x] 4.5 Reutilizar concurrencia e integridad existentes; verificar mismo asiento y última unidad.
- [x] 4.6 Mostrar agotados y entradas insuficientes; verificar respuestas sin inventario negativo.
- [x] 4.7 Agregar consulta de compras del usuario; verificar privacidad y estado vacío.
- [x] 4.8 Integrar historial visible en el frontend; verificar que solo muestre compras propias.

## 5. Pruebas y seguridad

- [x] 5.1 Añadir pruebas unitarias de registro, formato, duplicados y contraseñas.
- [x] 5.2 Añadir pruebas de recuperación vencida, reutilizada y exitosa.
- [x] 5.3 Añadir pruebas de JWT vencido, logout y permisos por rol.
- [x] 5.4 Añadir pruebas de filtros, detalle, eventos agotados y contador dinámico.
- [x] 5.5 Añadir pruebas de inventario, compra numerada, compra general y historial.
- [x] 5.6 Ejecutar solo pruebas aisladas con SQLite o bases temporales autorizadas; verificar que no alteren datos existentes.
- [x] 5.7 Ejecutar pruebas de concurrencia e idempotencia contra una base autorizada o efímera.
- [x] 5.8 Actualizar documentación de API y mockups; verificar comandos y rutas sin secretos.

## 6. Registro, sesiones y permisos por rol

- [x] 6.1 Adaptar las respuestas de validación del registro y su presentación para errores de campo, correo duplicado y contraseña inválida; verificar que nunca aparezca `[object Object]`.
- [x] 6.2 Mostrar el mensaje exacto de registro exitoso y limpiar todos los campos sin iniciar sesión; verificar texto y limpieza en la interfaz.
- [x] 6.3 Aplicar permisos backend para clientes, organizadores propietarios y administradores, incluida la prohibición de escalar el rol desde el registro; verificar 401/403 y límites de propiedad.
- [x] 6.4 Adaptar navegación, identidad visible y cierre de sesión según rol; verificar cliente, organizador, administrador y usuario anónimo.
- [x] 6.5 Completar la gestión administrativa de usuarios y eventos con endpoints protegidos; verificar que solo administradores accedan y que cambios no autorizados no persistan.
- [x] 6.6 Actualizar documentación de autenticación y matriz de permisos; verificar rutas, mensajes y ejemplos sin secretos.

## 7. Catálogo, filtros y eventos de demostración

- [x] 7.1 Unificar el filtro de `Música` y `Música en vivo` preservando la etiqueta de cada afiche; verificar filtros de nombre, ciudad, categoría y fecha individuales y combinados.
- [ ] 7.2 Incorporar los 20 eventos nuevos vinculados a sus PNG, con nombres, ciudades, categorías, fechas y precios cotejados; verificar la matriz contra los afiches.
- [ ] 7.3 Asignar horarios, lugares y modalidades requeridos, preservando los 15 eventos anteriores; verificar las cinco zonas generales y los 15 inventarios numerados nuevos.
- [ ] 7.4 Hacer el seed no destructivo e idempotente para los 35 eventos e inventarios; ejecutarlo dos veces en Catálogo/Ventas aislados y verificar cero duplicados, eliminaciones o cambios de compras existentes.
- [ ] 7.5 Completar el catálogo dinámico y detalles para todos los eventos publicados, incluidos estados agotados; verificar disponibilidad y presentación de afiches con proporción intacta.
- [ ] 7.6 Actualizar documentación de catálogo, datos de demostración y ejecución segura del seed; verificar comandos contra `.env.test`.

## 8. Precios, inventario y compras atómicas en Ventas

- [ ] 8.1 Inspeccionar en la base aislada el esquema y referencias de compras/asientos, preparar una migración aditiva para filas, precios y operaciones agrupadas, y verificar que no renombre ni elimine asientos ni pierda compras.
- [ ] 8.2 Aplicar la migración solo en `ticketera_ventas_test` y probar backfill, restricciones, rollback y preservación de identificadores con datos históricos representativos.
- [ ] 8.3 Persistir precios ARS 500/390/150 por fila y precio unitario para zonas generales; verificar que la API expone valores del backend y rechaza precios manipulados por el cliente.
- [ ] 8.4 Implementar compra multi-asiento y cantidad general con consumo y registro en una transacción; verificar rollback total si falta cualquier asiento/unidad.
- [ ] 8.5 Mantener idempotencia por `(cliente_id, operation_id)` para la operación completa; probar replay idéntico, payload conflictivo, orden distinto de asientos y concurrencia PostgreSQL.
- [ ] 8.6 Conservar compras históricas y añadir precio cobrado a nuevas entradas; verificar que historial antiguo sin importe no se recalcula con precios actuales.
- [ ] 8.7 Actualizar documentación de API, migraciones y compras; verificar los ejemplos de solicitud y respuesta sin datos sensibles.

## 9. Interfaz de selección, compra e historial

- [ ] 9.1 Implementar escenario, tres filas ordenadas, precios y leyenda de estados en la selección numerada; verificar A1-A8, B1-B8, C1-C8 y bloqueo de ocupados.
- [ ] 9.2 Permitir selección de varias butacas y total calculado con precios recibidos del backend; verificar combinación de filas y actualización tras conflicto.
- [ ] 9.3 Añadir selector de cantidad para acceso general con disponibles, precio unitario y total; verificar cero, exceso de disponibilidad y compra válida.
- [ ] 9.4 Mostrar confirmación agrupada e historial privado con entradas, precios y total; verificar que un cliente no accede a compras ajenas.
- [ ] 9.5 Mantener la estética existente y el aviso de inicio de sesión previo a confirmar; verificar todos los estados de compra en navegador.
- [ ] 9.6 Actualizar documentación del flujo frontend y lista de aceptación manual; verificar rutas de detalle, compra e historial.

## 10. Inicio de demostración en PowerShell

- [ ] 10.1 Crear un comando PowerShell para cargar `.env.test` sin imprimir secretos, comprobar puertos 8000/8002/8003/5500 y arrancar los cuatro servidores; verificar rechazo previo si un puerto está ocupado.
- [ ] 10.2 Verificar health checks HTTP de Gateway, Catálogo, Ventas y frontend y detener únicamente procesos iniciados por el script; probar inicio, estado, fallo y detención.
- [ ] 10.3 Documentar comandos de inicio/detención y troubleshooting; comprobar que las instrucciones funcionan desde la raíz del proyecto y no usan bases actuales.

## 11. Validación segura y aceptación final

- [ ] 11.1 Confirmar que las pruebas de microservicios usan exclusivamente las tres bases PostgreSQL aisladas; verificar nombres de base sin imprimir credenciales ni claves.
- [ ] 11.2 Revisar pruebas heredadas del monolito y documentar cómo ejecutarlas con una base aislada que contenga su esquema; no ejecutarlas contra bases actuales.
- [ ] 11.3 Ejecutar regresión aislada, concurrencia, idempotencia, preflight de afiches, `openspec validate --strict` y `git diff --check`; registrar resultados y corregir fallos.
- [ ] 11.4 Completar y registrar pruebas funcionales manuales desde el navegador con los cuatro servidores; mantener el change sin archivar hasta verificarlas.

## Workflow follow-up

- No ejecutar migraciones ni importadores sobre las bases actuales sin autorización expresa.
- No archivar ni cerrar la change hasta que las pruebas requeridas estén verificadas.
- Revisar los cambios con el responsable antes de aplicar migraciones o seed.
