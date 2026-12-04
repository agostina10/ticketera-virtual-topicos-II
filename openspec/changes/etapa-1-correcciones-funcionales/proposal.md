Proposal
Why
Las verificaciones manuales identificaron fallas de registro, permisos y filtros, además de necesidades de compra múltiple y precios por ubicación. Las verificaciones posteriores confirmaron que el inventario numerado configurable no recibe precios ni posiciones válidas fuera de la distribución de demostración, y que faltan acciones funcionales de gestión de eventos y carga de afiches. La Etapa I debe completar estos flujos sin reemplazar los microservicios, alterar compras existentes ni modificar las bases actuales sin autorización.
What Changes
- Corregir el registro y sus errores visibles, conservar el rechazo de credenciales incorrectas y aplicar autorización real por rol en frontend y backend.
- Asignar roles automáticamente según el dominio exacto del correo: administrador.tkt.com, organizador.tkt.com y cliente para los demás dominios. Documentar que esta regla de demostración no acredita identidad ni autorización institucional y no es adecuada para producción sin controles adicionales.
- Verificar perfiles personales, persistencia de usuarios y gestión administrativa con datos reales.
- Completar la gestión de eventos por organizadores y administradores, con límites de propiedad y controles de permisos. Habilitar consulta, continuación de edición, publicación y eliminación segura de borradores; permitir edición de información publicada sin comprometer entradas vendidas.
- Unificar el filtrado de categorías equivalentes sin cambiar las etiquetas originales de los afiches.
- Conservar los 15 eventos de demostración existentes e incorporar 20 eventos nuevos con los datos exactos de sus afiches, imágenes completas, precios y modalidades solicitadas.
- Implementar inventario numerado con cantidades configurables de filas y asientos por fila, precio único o precios diferenciados por ubicación (preferencial, intermedia y económica), categorías y colores coherentes entre creación y selección de entradas.
- Persistir nombre, fila, posición, categoría y precio unitario de los nuevos asientos. Mantener compatibilidad con inventarios anteriores y no inventar metadatos históricos faltantes. Preparar una nueva migración Alembic sin modificar las revisiones ya aplicadas.
- Implementar selección numerada dinámica y compra de múltiples entradas o cantidades de acceso general, con precios autoritativos, disponibilidad persistida, transacciones atómicas e idempotencia. Mantener un precio por zona de acceso general.
- Completar confirmación e historial privado con importes y detalles de cada compra.
- Reemplazar el campo URL del afiche por selección de archivos locales con vista previa, validación de formato, contenido y tamaño, almacenamiento persistente gestionado por Catálogo, referencia en PostgreSQL e imagen predeterminada cuando no se cargue un afiche. Conservar los afiches existentes y la estética original.
- Identificar y limpiar exclusivamente eventos de prueba autorizados y sin compras asociadas, mediante respaldos previos y coordinación entre Catálogo y Ventas. Preservar eventos originales, usuarios, compras e integridad del inventario.
- Preparar un único comando PowerShell para iniciar y verificar Gateway, Catálogo, Ventas y frontend usando únicamente .env.test.
- Actualizar documentación y pruebas, incluidas instrucciones seguras para las pruebas heredadas del monolito, matriz de permisos, pruebas de regresión y aceptación manual.
- Preparar migraciones y seed idempotente; probar primero en bases aisladas y no ejecutar operaciones sobre bases actuales sin autorización expresa.
- Validar las especificaciones y archivar el change únicamente después de verificar las tareas requeridas.
- No iniciar la Etapa II ni instalar Docker, Redis u Ollama.
Capabilities
New Capabilities
- password-recovery: solicitud segura y restablecimiento con tokens temporales y de un solo uso.
- dynamic-event-catalog: catálogo público con datos reales, filtros, detalle y contador dinámico.
- purchase-history: consulta de compras realizadas por el usuario autenticado.
- test-event-seed: carga reproducible e idempotente de los 35 eventos de demostración y su inventario; limpieza controlada de datos de prueba sin afectar eventos originales ni compras.
Modified Capabilities
- autenticacion: registro y errores legibles, validaciones, asignación de roles por dominio para demostración, sesión y navegación según rol.
- api-gateway: autorización efectiva, perfil personal, respuestas de error utilizables y coordinación de eventos, imágenes, inventarios y compras.
- catalogo: metadatos de eventos, filtros coherentes, gestión delimitada por propiedad/rol y almacenamiento de afiches.
- gestion-eventos: creación, consulta, edición, publicación y eliminación segura de borradores propios para organizadores y gestión global para administradores, con protección de compras existentes.
- compra tickets: selección dinámica de múltiples entradas, colores y precios por ubicación, resumen de importes y acceso general por cantidad.
- ventas: inventario configurable por fila/posición/zona, precios persistidos, compra atómica multi-entrada, idempotencia por operación y coordinación segura de cambios de inventario.
Impact
Se modificarán las APIs y modelos de Gateway, Catálogo y Ventas, las migraciones, el seed, los mockups, las pruebas y la documentación. Se reutilizarán PostgreSQL, JWT, las transacciones y la idempotencia existentes. Se mantendrán los estilos, colores y tipografía originales, incorporando colores de categorías de asientos. La nueva migración conservará identificadores, compras y datos históricos; el almacenamiento de imágenes deberá persistir entre reinicios. Las pruebas nuevas utilizarán exclusivamente bases aisladas; las migraciones, el seed y la limpieza sobre bases actuales quedan sujetos a autorización expresa y respaldos previos cuando corresponda. Las mejoras de edición, afiches y precios configurables amplían el alcance funcional del Core sin adelantar las etapas II y III.