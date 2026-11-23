# Design

## Context

Ver `proposal.md` para la motivación y las capacidades observables en las specs del change.

El backend actual es una sola aplicación FastAPI. `backend/app/database.py` abre SQLite mediante `TICKETERA_DB_PATH` o, en su ausencia, mediante la ruta relativa `ticketera.db`. En la inspección de planificación, `backend/ticketera.db` contiene 9 usuarios y 2 eventos; asientos, zonas y compras están vacíos. El archivo `ticketera.db` de la raíz tiene 0 bytes. Esta observación es una línea base, no una garantía sobre el estado de los datos al ejecutar la migración.

## Goals / Non-Goals

**Goals:**

- Separar responsabilidades y almacenamiento por propietario de datos sin cambiar los contratos HTTP públicos del Core.
- Migrar con SQLAlchemy y Alembic y validar tanto el esquema nuevo como la importación desde una fuente SQLite seleccionada explícitamente.
- Mantener en una misma transacción de Ventas la disponibilidad y el registro de cada compra.
- Hacer visibles y recuperables los fallos parciales entre Gateway, Catálogo y Ventas sin publicar eventos sin inventario ni confirmar compras sin persistencia.

**Non-Goals:**

- Replicar escrituras entre SQLite y PostgreSQL durante la operación normal.
- Introducir una cola, mensajería asíncrona, devoluciones, recomendaciones, caché, búsqueda avanzada o capacidades de escalabilidad de Etapas II/III.
- Eliminar o modificar los archivos SQLite originales.

## Decisions

### Migración gradual antes de la extracción

Primero se moverá el Core existente a una base PostgreSQL transitoria manteniendo una sola aplicación FastAPI. SQLAlchemy 2.x reemplazará las consultas SQLite y Alembic será la fuente versionada del esquema. Después se crearán las bases PostgreSQL de Gateway, Catálogo y Ventas, cada una con su historial Alembic, y se repartirá la información validada por dominio. Se elige esta secuencia para separar el riesgo de cambio de almacenamiento del riesgo de dividir procesos y contratos.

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

Los identificadores numéricos existentes se preservan dentro de cada dominio y las secuencias PostgreSQL se inicializan por encima del máximo importado. Las contraseñas se transfieren como hashes bcrypt sin transformarlos. Las referencias entre dominios se validan durante la importación, pero no se simulan como claves foráneas distribuidas.

### Importación y preservación de datos

La herramienta de importación recibirá la ruta del SQLite de origen como configuración obligatoria; nunca inferirá la fuente a partir del directorio de trabajo. Antes de importar:

1. Abrirá la fuente SQLite en modo lectura y verificará tablas, conteos, integridad referencial y correspondencia con los modelos destino.
2. Creará y conservará una copia de respaldo; no escribirá en la fuente.
3. Validará todas las relaciones y conflictos antes de insertar.

La primera importación se ejecutará desde SQLite a PostgreSQL transitorio. La segunda distribuirá la información del transitorio a las bases destino Gateway, Catálogo y Ventas. Cada destino se importa en su propia transacción, manteniendo IDs y valores originales. Ambas importaciones serán re-ejecutables: filas iguales con la misma clave primaria se aceptan como ya importadas y datos en conflicto detienen la operación. Como PostgreSQL usa bases independientes, no hay una transacción global entre los tres destinos; no se habilita el Gateway distribuido hasta que todas las importaciones y verificaciones hayan pasado.

La verificación compara conteos por tabla, claves, relaciones, estados, roles, hashes y restricciones. Los archivos SQLite permanecen intactos y disponibles para rollback.

### Pruebas y ejecución local

Las pruebas unitarias pueden usar dobles para llamadas internas, pero las pruebas de migración, restricciones, concurrencia e idempotencia deben ejecutarse contra PostgreSQL real. El entorno de desarrollo y CI levantará bases desechables para las tres ownership boundaries y ejecutará las migraciones Alembic antes de los tests.

La suite conservará pruebas de contrato para las rutas públicas y añadirá pruebas de importación desde una SQLite fixture, compra concurrente con un solo ganador, repetición idempotente, errores de autorización, y fallos/timeout de servicios en los flujos de creación, publicación y compra.

## Risks / Trade-offs

- **[La ruta relativa puede seleccionar la base equivocada]** → La importación exige una ruta explícita; se registran hash, conteos y ubicación de la fuente antes de copiar.
- **[Importaciones parciales entre bases de servicio]** → Validar todo antes de escribir, transacción por destino, ejecución reanudable y corte solo cuando las tres verificaciones coinciden.
- **[Fallo al provisionar inventario deja un borrador huérfano]** → Compensar la creación; si la compensación falla, mantenerlo en borrador, fuera del catálogo público y sin ventas.
- **[Una llamada a Catálogo puede fallar durante una compra]** → Fallar cerrado antes de tocar inventario; no registrar compra ni responder éxito.
- **[Semántica de locks distinta a SQLite]** → Probar concurrencia sobre PostgreSQL y respaldar las transacciones con restricciones únicas y actualizaciones condicionales.
- **[Rollback después de aceptar escrituras en PostgreSQL puede perderlas al volver a SQLite]** → Mantener ventana de corte sin escrituras hasta smoke tests; después de habilitar tráfico, volver requiere exportación/reconciliación explícita, no cambiar solo la URL.
- **[La validación de JWT en varios servicios depende de configuración segura]** → Compartir solo material de verificación necesario, no secretos en código, y probar rechazo de tokens inválidos en cada límite.

## Migration Plan

1. Capturar baseline de comportamiento y datos; identificar explícitamente la fuente SQLite y conservar respaldo.
2. Añadir configuración PostgreSQL, modelos SQLAlchemy y migraciones Alembic en la aplicación monolítica.
3. Probar esquema e importador SQLite→PostgreSQL transitorio con una copia desechable; verificar conteos, relaciones, hashes y secuencias.
4. Importar la fuente validada en modo mantenimiento, correr regresión y cambiar la aplicación monolítica a PostgreSQL.
5. Extraer Gateway, Catálogo y Ventas; crear sus bases y migraciones Alembic independientes y asignar cada tabla a su propietario.
6. Congelar escrituras de la aplicación monolítica, distribuir sus datos a las bases destino, verificar cada dominio y cambiar el Gateway a los servicios.
7. Ejecutar pruebas de contrato, fallos parciales, concurrencia e idempotencia; habilitar tráfico solo tras aprobación.
8. Conservar SQLite y PostgreSQL transitorio sin alterarlos después del corte. Antes de habilitar escrituras en el nuevo sistema, rollback es volver al último backend estable; después de aceptar escrituras nuevas, rollback requiere exportar/reconciliar esas escrituras antes de reactivar un backend anterior.

## Open Questions

Ninguna que cambie el alcance o las garantías acordadas. La ruta SQLite será una entrada explícita a la importación y se verificará de nuevo en el momento de ejecutar el change.
