# Design

## Context

Ver `proposal.md` para la motivación y las capacidades observables en las specs del change.

La línea base y el respaldo del 2026-11-23 registran el conjunto original de SQLite, pero no demuestran una importación completa a PostgreSQL. Los servicios actuales usan bases PostgreSQL independientes. Los importadores existentes leen la base transitoria `ticketera_db`; no leen SQLite.

La suite completa ejecutada el 2026-11-29 aprobó 129 pruebas y el smoke test confirmó llamadas Gateway→Catálogo y Gateway→Ventas con las bases independientes. La suite se ejecutó con las URLs de la configuración existente y puede dejar filas de prueba persistentes. La conciliación posterior encontró diferencias y dos conflictos cuya procedencia no está completamente acreditada. Por ello, no se hará importación histórica ni se modificarán los respaldos o las bases existentes en Etapa I.

En la prevalidación local del 2026-11-29 se comprobó que los cuatro nombres temporales propuestos no existían y que el rol PostgreSQL configurado no tenía permiso `CREATEDB`. No se crearon bases ni se ejecutaron migraciones locales. El workflow de GitHub Actions ahora provisiona bases efímeras para verificar las migraciones; esas comprobaciones siguen pendientes hasta ejecutar el job exitosamente.

## Goals / Non-Goals

**Goals:**

- Separar responsabilidades y almacenamiento por propietario de datos sin cambiar los contratos HTTP públicos del Core.
- Conservar la arquitectura implementada de microservicios con una base PostgreSQL independiente por servicio.
- Mantener en una misma transacción de Ventas la disponibilidad y el registro de cada compra.
- Hacer visibles y recuperables los fallos parciales entre Gateway, Catálogo y Ventas sin publicar eventos sin inventario ni confirmar compras sin persistencia.
- Mantener intactos los datos y respaldos existentes; la Etapa I no depende de la importación histórica.

**Non-Goals:**

- Replicar escrituras entre SQLite y PostgreSQL durante la operación normal.
- Introducir una cola, mensajería asíncrona, devoluciones, recomendaciones, caché, búsqueda avanzada o capacidades de escalabilidad de Etapas II/III.
- Eliminar o modificar los archivos SQLite originales.
- Repetir la importación SQLite→PostgreSQL o crear un importador SQLite nuevo en esta continuación.
- Importar o distribuir los datos históricos de `ticketera_db` hacia las bases propietarias en esta etapa.

## Decisions

### Migración gradual antes de la extracción

La implementación separó gradualmente el Core en Gateway, Catálogo y Ventas, cada uno con su base PostgreSQL y esquema Alembic propios. La separación de servicios y contratos se conserva como arquitectura de Etapa I; la distribución de registros históricos entre esas bases no es requisito de esta etapa.

No se mantendrán escrituras duales. En cada fase habrá una sola aplicación activa para escritura; el SQLite original y la base PostgreSQL transitoria quedarán preservados como puntos de recuperación.

### Propiedad de datos y servicios

Se usará un clúster PostgreSQL con bases de datos lógicas independientes por servicio:

- **Gateway:** usuarios, credenciales con hashes existentes, roles, login y emisión JWT; mantiene los endpoints públicos y enruta llamadas.
- **Catálogo:** metadatos de eventos, organizador y estado de publicación.
- **Ventas:** asientos, zonas, compras, disponibilidad e idempotencia.

Cada servicio accede únicamente a su propia base. Las referencias a `evento_id` y `cliente_id` en Ventas son identificadores opacos de otros dominios, no claves foráneas entre bases.

Ventas es dueño del inventario porque la reserva y la compra necesitan un único commit para preservar la prevención de doble venta. Catálogo confirma el estado publicado antes de que Ventas inicie la transacción local de venta. La publicación es unidireccional en el alcance actual; no se agrega una operación de despublicación.

### Coordinación de eventos y fallos entre servicios

El Gateway conserva `POST /eventos` y coordina la creación de un borrador en Catálogo con el registro del inventario en Ventas. La provisión de inventario se identifica por `event_id` y su contenido: un reintento idéntico no duplica filas y un reintento con contenido distinto se rechaza.

Si Ventas no acepta el inventario, el Gateway no devuelve éxito y solicita compensar eliminando el borrador recién creado. Si la compensación también falla, el borrador permanece oculto y no vendible; nunca se publica sin una confirmación positiva de Ventas. `PATCH /eventos/{id}/publicar` confirma inventario en Ventas antes de cambiar el estado en Catálogo.

Para una compra, Ventas consulta Catálogo para confirmar publicación antes de abrir su transacción de PostgreSQL. Si Catálogo no responde, la compra se rechaza sin modificar inventario. Dentro de Ventas, una transacción inserta o verifica la operación idempotente y reserva el asiento o decrementa la zona junto con la compra. Restricciones únicas y actualizaciones condicionales protegen la invariancia incluso bajo concurrencia.

El Gateway preserva los errores de negocio y responde con error explícito ante fallos de upstream: `503` cuando el servicio requerido no está disponible y `504` ante timeout. No convierte fallos en respuestas de éxito. Los reintentos internos se limitan a operaciones declaradas idempotentes.

### Contratos y autenticación

El Gateway mantiene los paths, métodos, payloads y respuestas públicas existentes. JWT continúa emitiéndose allí; Gateway, Catálogo y Ventas validan la firma y los roles con configuración de claves compartida y protegida por entorno. Los servicios no confiarán en encabezados de identidad sin verificar.

Las APIs internas no se exponen como rutas públicas. Los errores internos necesarios para coordinación se traducen en respuestas públicas documentadas, sin filtrar credenciales ni datos de conexión.

### PostgreSQL, ORM y migraciones

Cada servicio usará sus modelos SQLAlchemy y sesiones/transacciones propias. Alembic mantendrá migraciones separadas para las bases Gateway, Catálogo y Ventas. Las restricciones del modelo actual —unicidad de email, asiento por evento, zona por evento, `UNIQUE(cliente_id, operation_id)`, relaciones y capacidad no negativa— se expresarán en PostgreSQL.

Cada dominio administra sus identificadores y restricciones en su propia base. Las referencias a `evento_id` y `cliente_id` se manejan como identificadores de otros dominios y no como claves foráneas entre bases. La importación de identificadores, hashes o estados históricos no forma parte del alcance de Etapa I.

### Importación y preservación de datos

#### Decisión vigente de Etapa I (2026-11-29)

La importación histórica desde SQLite o desde `ticketera_db` queda fuera del alcance. No se ejecutó `--apply` y no se repetirá ni se intentará corregir sobre las bases actuales. El respaldo verificado contiene 9 usuarios, 2 eventos y ningún asiento, zona o compra. En Core y Gateway solo se encontraron dos IDs de usuario coincidentes con el respaldo, pero los cuatro campos comparados difieren; los IDs de los dos eventos originales no aparecen en Core ni Catálogo.

La evidencia también muestra contaminación de pruebas: 518 de 534 usuarios de Core coinciden con patrones de datos sintéticos usados por los tests. En Ventas, el registro de asiento del origen tiene firma de prueba y su contraparte difiere en estado; el registro de compra del origen tiene firma de prueba, pero no se pudo acreditar como sintética la compra destino con el mismo ID. Esto no permite clasificar con seguridad todas las filas como pruebas ni autoriza a sobrescribir o borrar datos.

Se conservan intactos el respaldo SQLite, `ticketera_db` y las tres bases propietarias. Los importadores existentes permanecen disponibles en el código, pero no forman parte del flujo requerido de Etapa I. Cualquier decisión futura de importar historia requerirá un change separado, procedencia de datos resuelta y destinos de staging aislados.

### Pruebas y ejecución local

Las pruebas de lógica de servicios y persistencia aislada usan SQLite en memoria o dobles; las pruebas de restricciones y concurrencia que usan PostgreSQL requieren una URL PostgreSQL configurada. La ejecución registrada aprobó 129 pruebas, sin fallos ni omisiones; `baseline.md` detalla los grupos de pruebas y advierte que no hay un subtotal exacto por backend. Esa ejecución pudo dejar filas sintéticas en las bases señaladas por `.env`; no se borraron datos ni se repetirá la suite para este cambio.

Las pruebas PostgreSQL deben apuntar a bases aisladas que puedan recibir datos sintéticos; algunas pruebas generan registros únicos y no los eliminan. No deben ejecutarse contra producción ni una base compartida con datos que se deban preservar. Las pruebas de migración desde bases vacías requieren bases PostgreSQL de prueba ya provisionadas.

## Risks / Trade-offs

- **[Datos históricos de procedencia incierta]** → No importarlos en Etapa I; conservar los respaldos y bases actuales sin cambios. Si se reabre el trabajo, primero resolver procedencia y usar staging aislado.
- **[Fallo al provisionar inventario deja un borrador huérfano]** → Compensar la creación; si la compensación falla, mantenerlo en borrador, fuera del catálogo público y sin ventas.
- **[Una llamada a Catálogo puede fallar durante una compra]** → Fallar cerrado antes de tocar inventario; no registrar compra ni responder éxito.
- **[Semántica de locks distinta a SQLite]** → Probar concurrencia sobre PostgreSQL y respaldar las transacciones con restricciones únicas y actualizaciones condicionales.
- **[Rollback después de aceptar escrituras en PostgreSQL puede perderlas al volver a SQLite]** → Mantener ventana de corte sin escrituras hasta smoke tests; después de habilitar tráfico, volver requiere exportación/reconciliación explícita, no cambiar solo la URL.
- **[La validación de JWT en varios servicios depende de configuración segura]** → Compartir solo material de verificación necesario, no secretos en código, y probar rechazo de tokens inválidos en cada límite.
- **[El rol local no tiene `CREATEDB`]** → No intentar crear bases ni migrar sobre las bases actuales; usar las bases efímeras del workflow de CI o solicitar bases de prueba provisionadas para una verificación local.

## Migration Plan

1. Conservar la línea base y el respaldo SQLite como evidencia; no importarlos ni alterarlos en esta etapa.
2. Mantener Gateway, Catálogo y Ventas sobre sus bases PostgreSQL independientes existentes.
3. La integración HTTP entre los servicios y la suite de 129 pruebas ya tienen resultados registrados; no repetirlos para este ajuste de alcance.
4. Mantener pendientes las verificaciones `upgrade head` desde bases vacías hasta que el workflow de CI termine exitosamente. No reutilizar ni limpiar las bases existentes para esa prueba.
5. No ejecutar los importadores ni realizar un cutover de datos históricos como parte de Etapa I.

## Estado actualizado de PostgreSQL (2026-11-29)

Las bases existentes `ticketera_db`, `ticketera_gateway`, `ticketera_catalogo` y `ticketera_ventas` son independientes, aceptan conexiones del rol configurado y tienen sus revisiones Alembic registradas. El rol puede crear objetos en `public`; no se requiere `CREATEDB` para usarlas. La evidencia de integración y la conciliación de solo lectura están registradas en `baseline.md`.

La verificación `upgrade head` desde bases vacías sigue pendiente: el rol local no tiene `CREATEDB` y las bases existentes contienen datos, por lo que no se deben reutilizar ni limpiar. El workflow de CI ya está preparado para crear bases temporales efímeras; las tareas 1.4, 3.1, 4.2 y 5.1 permanecen sin marcar hasta una ejecución exitosa. La importación histórica no se ejecutará en Etapa I debido a las diferencias y conflictos documentados.
