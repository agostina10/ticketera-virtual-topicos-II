Trabajo Final – Tópicos de Ingeniería de Software II (2026)

Plataforma de Ticketera Virtual

Descripción del proyecto

El proyecto consiste en desarrollar una plataforma de ticketera virtual para la gestión de eventos y la compra de entradas.

El sistema contará con tres tipos de usuarios:

- **Administradores:** responsables de la gestión general, mantenimiento y tareas operativas.
- **Organizadores (Event Owners):** responsables del diseño y publicación de eventos.
- **Clientes:** usuarios que podrán consultar eventos y comprar entradas.

Funcionalidades principales

- Autenticación y gestión de los distintos tipos de usuarios.
- Diseño y publicación de eventos.
- Compra de entradas numeradas y no numeradas.
- Prevención de la doble venta de tickets.
- Solicitud, aprobación y rechazo de devoluciones.
- Gestión de colas de venta para eventos masivos.
- Recomendación personalizada de eventos.
- Búsqueda de eventos por tipo, organizador, participante y fecha, con ordenamiento por relevancia.

Desafíos técnicos

- Arquitectura basada en microservicios.
- Control de concurrencia e idempotencia.
- Registro de solicitudes HTTP y medición de tiempos.
- Implementación de estrategias de caché.
- Procesamiento asíncrono y gestión de colas de venta.

 Tecnologías y herramientas

- Python para el desarrollo del backend.
- OpenSpec para el desarrollo guiado por especificaciones.
- Git para el control de versiones.
- GitHub para el alojamiento y seguimiento del proyecto.
- Visual Studio Code como entorno de desarrollo.


El proyecto se desarrollará de manera incremental, utilizando OpenSpec para gestionar los cambios mediante el siguiente flujo:

Proposal → Specs → Design → Tasks → Implement → Archive.

**Etapa I – Core:** backend, APIs, autenticación, compra de tickets y mockups.

**Etapa II – Integración:** sistema de recomendaciones y caché.

**Etapa III – Escalabilidad:** colas de venta, devoluciones, búsqueda avanzada y pruebas de estrés.

Entregables

- Archivo CONTRIBUTE.md con el flujo de trabajo.
- Changes archivados en OpenSpec con especificaciones, diseño y tareas.
- Mockups.
- APIs funcionales.
- Pruebas unitarias.
- Bitácora de documentación.

## Mockups – Etapa I: Core

Los mockups de la carpeta [`mockups/`](./mockups/) conservan la estética de la Ticketera. El catálogo, el registro, el inicio de sesión, las compras y las pantallas protegidas se conectan con las APIs locales; para probar esas funciones, inicia los servicios con `backend/.env.test` y sirve la carpeta con VS Code Live Server.

La carga de los 35 eventos de demostración y su ejecución segura solo contra las bases aisladas está documentada en [`docs/ETAPA1_API_FRONTEND.md`](./docs/ETAPA1_API_FRONTEND.md#seed-de-eventos-de-demostración).

Incluyen inicio de sesión y registro, eventos publicados, detalle y selección de entradas, historial, panel del organizador y administración. La navegación muestra opciones según el rol autenticado y el backend aplica los permisos; algunas pantallas de gestión conservan contenido demostrativo. No se procesan pagos reales.

## Backend: configuración local

Los pasos siguientes están escritos para PowerShell en Windows. Las bases lógicas PostgreSQL deben existir antes de ejecutar Alembic; el repositorio no las crea. Use bases de desarrollo o temporales aisladas, nunca una base de producción.

1. Desde la raíz del repositorio, cree el entorno Python e instale dependencias:

   ```powershell
   Set-Location .\backend
   py -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   Copy-Item .env.example .env
   ```

2. Edite `.env` con URLs y una clave JWT locales. `.env.example` contiene únicamente placeholders. No suba `.env` ni secretos al repositorio.

   Las URLs son:

   - `DATABASE_URL`: base PostgreSQL transitoria del Core (`ticketera_db`).
   - `TICKETERA_SOURCE_DATABASE_URL`: no se requiere en Etapa I; los importadores históricos no forman parte del flujo actual.
   - `GATEWAY_DATABASE_URL`, `CATALOGO_DATABASE_URL` y `VENTAS_DATABASE_URL`: bases propietarias independientes.
   - `CATALOGO_URL` y `VENTAS_URL`: direcciones internas; por defecto, puertos `8002` y `8003`.

   Gateway, Catálogo y Ventas leen sus variables desde el entorno del proceso. En cada terminal PowerShell, cargue `.env` antes de iniciar un servicio o ejecutar Alembic:

   ```powershell
   Get-Content .env | Where-Object { $_ -match '^\s*[A-Za-z_][A-Za-z0-9_]*=' } | ForEach-Object {
       $name, $value = $_ -split '=', 2
       Set-Item "Env:$name" $value
   }
   ```

## Migraciones

Desde `backend`, con las variables correspondientes cargadas, cada Alembic apunta a su propia URL:

```powershell
.\.venv\Scripts\python.exe -m alembic -c alembic.ini upgrade head
.\.venv\Scripts\python.exe -m alembic -c gateway\alembic.ini upgrade head
.\.venv\Scripts\python.exe -m alembic -c catalogo\alembic.ini upgrade head
.\.venv\Scripts\python.exe -m alembic -c ventas\alembic.ini upgrade head
```

Estos comandos aplican migraciones al destino configurado; no crean la base PostgreSQL. Verifique la URL y el nombre del destino antes de ejecutarlos y no los ejecute contra las bases actuales para probar migraciones limpias. La verificación de `upgrade head` desde bases vacías está preparada en GitHub Actions, que crea cuatro bases PostgreSQL descartables y ejecuta la migración de cada servicio. Queda pendiente hasta que el workflow termine exitosamente; no se repitieron migraciones sobre las bases actuales.

## Datos históricos fuera del alcance de Etapa I

La Etapa I no incluye la importación histórica desde SQLite ni la distribución de datos desde `ticketera_db`. La conciliación detectó filas de pruebas persistentes y conflictos de procedencia no resuelta; no es seguro importar, sobrescribir ni eliminar esos datos. Los respaldos y las cuatro bases PostgreSQL actuales se conservan intactos. La evidencia y el detalle de la conciliación están en [baseline.md](./openspec/changes/migracion-postgresql-servicios-core/baseline.md). No ejecute los importadores existentes ni realice un cutover histórico como parte de esta etapa.

## Arranque local de servicios

Inicie cada servicio en una terminal independiente, desde `backend`, cargando `.env` en cada terminal:

```powershell
.\.venv\Scripts\python.exe -m uvicorn gateway.main:app --host 127.0.0.1 --port 8000
.\.venv\Scripts\python.exe -m uvicorn catalogo.main:app --host 127.0.0.1 --port 8002
.\.venv\Scripts\python.exe -m uvicorn ventas.main:app --host 127.0.0.1 --port 8003
```

El monolito legado se ejecuta por separado con `python -m uvicorn main:app --host 127.0.0.1 --port 8000`; no lo inicie simultáneamente con Gateway en el mismo puerto.

## Pruebas

Desde `backend`:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

La suite completa contiene pruebas con PostgreSQL configurado, SQLite en memoria y dobles HTTP. Algunas pruebas PostgreSQL insertan filas sintéticas y no las eliminan automáticamente. No la ejecute contra las bases usadas por la aplicación: use una base de pruebas aislada o GitHub Actions, cuyo PostgreSQL es descartable. Los resultados históricos —129 aprobadas, 0 fallidas y 0 omitidas— y las limitaciones de su desglose están en [baseline.md](./openspec/changes/migracion-postgresql-servicios-core/baseline.md); no es necesario repetirlos localmente.

## Logs HTTP y CI

Gateway, Catálogo y Ventas registran cada solicitud HTTP con el nombre del servicio, método, ruta, código de respuesta y duración en milisegundos. La ruta se registra como plantilla cuando Starlette la identifica; las rutas no reconocidas se omiten del campo para evitar registrar valores arbitrarios. No se registran query strings, cuerpos, encabezados, contraseñas ni tokens. La salida usa el logger de Uvicorn y se emite al destino de logs configurado por el servidor.

El workflow [backend.yml](./.github/workflows/backend.yml) de GitHub Actions corre en cada push y pull request. Cada ejecución levanta un PostgreSQL efímero, crea bases vacías independientes para Core, Gateway, Catálogo y Ventas, aplica las cuatro migraciones Alembic y ejecuta `pytest` en Core. Todas las bases del job se descartan al terminar; no se usan las bases locales. La verificación de migraciones quedará acreditada cuando este workflow finalice exitosamente en GitHub.