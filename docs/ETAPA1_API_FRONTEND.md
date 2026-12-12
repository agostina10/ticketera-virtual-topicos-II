# Etapa I – APIs, frontend y operación PostgreSQL

## Estado verificado

Verificado el 1 de diciembre de 2026:

- Gateway: base `ticketera_gateway`, revisión `0002_gateway_password_reset`.
- Catálogo: base `ticketera_catalogo`, revisión `0002_catalogo_metadatos`; 69 eventos en total, 54 previos conservados y 15 eventos de afiche publicados.
- Ventas principal: no se conectó ni modificó durante esta continuación.
- Ventas aislada: `ticketera_ventas_test`, revisión `0002_ventas_precios_operaciones`; migración y pruebas verificadas sin alterar sus filas preexistentes.
- Core: base `ticketera_db`, revisión `099b7437a406`.

Los 15 eventos tienen inventario inicial disponible. La repetición del seed creó cero duplicados. No se eliminaron filas.

## Cambios de esquema preparados

### Gateway

Se aplicó la revisión `0002_gateway_password_reset`.

- Nueva tabla: `password_reset_tokens`
- Campos: `id`, `usuario_id`, `token_hash`, `expires_at`, `used`.
- `token_hash` debe ser único.

No modifica ni elimina datos de `usuarios`.

### Catálogo

Se aplicó la revisión `0002_catalogo_metadatos`.

Campos agregados a `eventos`:

- `ciudad TEXT NOT NULL`
- `categoria TEXT NOT NULL`
- `precio NUMERIC(10,2) NOT NULL`
- `imagen TEXT`
- `capacidad INTEGER NOT NULL`
- `modalidad TEXT NOT NULL`

Incluye constraints de precio y capacidad positivos.

### Ventas

La revisión `0002_ventas_precios_operaciones` agrega metadatos de fila y precio a
`asientos`, precio unitario a `zonas` y `compras`, y una tabla
`operaciones_compra` con unicidad por `(cliente_id, operation_id)`. Cada compra
se vincula con su operación mediante `compras.operacion_id`.

El backfill asigna precios únicamente al inventario numerado canónico A1–A24.
Los asientos históricos que no admiten un mapeo seguro conservan sus IDs,
nombres, estados y compras, con metadatos nuevos nulos. Los precios históricos
de compras que no se almacenaron permanecen nulos; no se reconstruyen con los
precios actuales.

## Copias de seguridad verificadas

Antes de migrar las bases actuales se generaron y validaron los respaldos custom:

```powershell
C:\Users\Win10 1909\Documents\TicketeraBackups\ticketera_gateway-20261201-181014.dump
C:\Users\Win10 1909\Documents\TicketeraBackups\ticketera_catalogo-20261201-181014.dump
```

`pg_restore --list` confirmó su legibilidad (11 y 10 entradas, respectivamente). El script `scripts/preparar_backup_postgresql.ps1` detecta `pg_dump.exe` instalado en Windows, crea respaldos únicamente de Gateway y Catálogo y verifica cada archivo. No incluye Ventas ni Core porque esta change no modifica sus esquemas.

Para generar respaldos nuevos:

```powershell
Set-Location "C:\Users\Win10 1909\Documents\TOPICOSDOS.ING"
.\scripts\preparar_backup_postgresql.ps1
```

## Migraciones aplicadas

Las revisiones `0002_gateway_password_reset` y `0002_catalogo_metadatos` se
aplicaron anteriormente a Gateway y Catálogo. No se repitieron durante esta
continuación.

Gateway y Catálogo quedaron en sus revisiones `0002`. La revisión de Ventas
`0002_ventas_precios_operaciones` se aplicó y validó únicamente en
`ticketera_ventas_test`, comprobando el nombre efectivo de la base antes de
operar, el backfill, las restricciones, downgrade/re-upgrade y la conservación
de identificadores y filas históricas. No se conectó ni migró `ticketera_ventas`
ni otra base principal. No volver a aplicar esta migración usando `.env`; no
ejecutar `downgrade` ni limpiar bases existentes.

La versión y el destino efectivo de Ventas se comprobaron antes de validar la
migración y las pruebas. Para cualquier validación futura, cargar únicamente
`backend/.env.test` y confirmar `current_database() =
ticketera_ventas_test` antes de operar. No se incluyen comandos de migración
contra `.env` porque las bases principales requieren autorización expresa.

## Seed de eventos de demostración

El seed contiene 35 eventos: conserva los 15 anteriores e incorpora 20 afiches
nuevos. Usa `(nombre, fecha)` como clave, inserta solo eventos faltantes y
registra su inventario sin reemplazar metadatos, disponibilidad ni compras
preexistentes. Los eventos nuevos se publican después de confirmar inventario.
Un inventario conflictivo o un error se informa y detiene la ejecución.

**Ejecutar únicamente con `backend/.env.test`.** No cargar `.env`, no ejecutar
migraciones como parte del seed y no apuntar a bases actuales. Desde PowerShell:

```powershell
Set-Location "C:\Users\Win10 1909\Documents\TOPICOSDOS.ING\backend"
Get-Content .env.test | ForEach-Object {
    if ($_ -match '^\s*([A-Za-z_][A-Za-z0-9_]*)=(.*)$') {
        $null = Set-Item "Env:$($matches[1])" $matches[2].Trim().Trim('"').Trim("'")
    }
}
$destinos = & .\.venv\Scripts\python.exe -c "import os; from sqlalchemy.engine import make_url; nombres = ('CATALOGO_DATABASE_URL', 'VENTAS_DATABASE_URL'); urls = [make_url(os.environ[nombre]) for nombre in nombres]; assert all(url.get_backend_name() == 'postgresql' for url in urls), 'Se requieren bases PostgreSQL'; print('|'.join(url.database for url in urls))"
if ($LASTEXITCODE -ne 0) { throw "No se pudieron validar las bases del seed." }
if ($destinos -ne "ticketera_catalogo_test|ticketera_ventas_test") {
    throw "El seed se cancela: las URLs no apuntan a las bases aisladas autorizadas."
}
.\.venv\Scripts\python.exe -m catalogo.seed_eventos
```

La comprobación imprime solamente los nombres de las bases, nunca URLs ni
credenciales. El comando requiere que estén instaladas las dependencias del
backend. El seed escribe directamente en Catálogo y Ventas mediante sus URLs
separadas; no requiere que los servidores estén ejecutándose.

La ejecución ya verificada en las bases aisladas creó 20 eventos y conservó
15 en la primera pasada; la segunda creó cero y conservó 35. Ambas prepararon
inventario para los 35. No se eliminaron ni modificaron filas preexistentes y
las compras existentes permanecieron idénticas. Los horarios y lugares son
datos ficticios de demostración; títulos, ciudades, categorías y fechas se
contrastaron con los afiches de `mockups/imagenes/`.

El catálogo público incluye todos los eventos publicados y añade el campo
booleano `disponible`, consultado en forma agrupada a Ventas. Los agotados
siguen visibles en catálogo y detalle, pero no permiten iniciar una compra.
Los afiches se muestran completos, respetando su proporción.

## Datos de demostración

| Nombre | Ciudad | Categoría | Fecha | Precio |
|---|---|---|---|---:|
| Acordes de ciudad | CABA | Música | 6/6/2027 | 380 |
| El misterio del telón | CABA | Teatro | 23/5/2027 | 420 |
| Historias de familia | La Plata | Comedia | 6/3/2027 | 320 |
| Jazz bajo las estrellas | La Plata | Jazz | 24/2/2027 | 390 |
| Melodías frente al mar | Mar del Plata | Música | 20/3/2027 | 360 |
| El último acto | Mar del Plata | Teatro | 27/3/2027 | 300 |
| Rock en las sierras | Córdoba | Rock | 10/4/2027 | 450 |
| Una noche de enredos | Villa Carlos Paz | Comedia | 2/5/2027 | 280 |
| Noches de folklore | Córdoba | Música | 24/4/2027 | 250 |
| Risas sin control | Villa Carlos Paz | Comedia | 9/5/2027 | 330 |
| Ritmos de verano | Villa Carlos Paz | Música | 16/5/2027 | 400 |
| Secretos del escenario | Córdoba | Teatro | 17/4/2027 | 290 |
| Sinfonía de medianoche | La Plata | Música | 13/3/2027 | 350 |
| Tango entre luces | CABA | Tango | 30/5/2027 | 410 |
| Verano a puro rock | Mar del Plata | Rock | 3/4/2027 | 470 |
| Ritmos de Buenos Aires | CABA | Música en vivo | 20/3/2027 | 390 |
| Jazz en la ciudad | CABA | Jazz | 27/3/2027 | 350 |
| Rock urbano | CABA | Rock | 3/4/2027 | 450 |
| Festival de las luces | CABA | Festivales | 10/4/2027 | 480 |
| Entre acordes | La Plata | Música en vivo | 17/4/2027 | 320 |
| Noches de jazz | La Plata | Jazz | 24/4/2027 | 280 |
| Rock bajo el cielo | La Plata | Rock | 1/5/2027 | 420 |
| Festival de primavera | La Plata | Festivales | 8/5/2027 | 350 |
| Melodías serranas | Córdoba | Música en vivo | 15/5/2027 | 300 |
| Jazz entre montañas | Córdoba | Jazz | 22/5/2027 | 380 |
| Ecos del rock | Córdoba | Rock | 29/5/2027 | 450 |
| Festival de las sierras | Córdoba | Festivales | 5/6/2027 | 490 |
| Canciones frente al mar | Mar del Plata | Música en vivo | 12/6/2027 | 350 |
| Jazz al atardecer | Mar del Plata | Jazz | 19/6/2027 | 320 |
| Rock en la costa | Mar del Plata | Rock | 26/6/2027 | 430 |
| Festival del mar | Mar del Plata | Festivales | 3/7/2027 | 500 |
| Una noche de canciones | Villa Carlos Paz | Música en vivo | 10/7/2027 | 250 |
| Jazz junto al lago | Villa Carlos Paz | Jazz | 17/7/2027 | 290 |
| Guitarras en vivo | Villa Carlos Paz | Rock | 24/7/2027 | 400 |
| Festival de verano | Villa Carlos Paz | Festivales | 31/7/2027 | 450 |

Ejecutar la prevalidación:

```powershell
Set-Location backend
.\.venv\Scripts\python.exe preflight_etapa1.py
```

## Bases PostgreSQL aisladas

Se prepararon `ticketera_gateway_test`, `ticketera_catalogo_test` y `ticketera_ventas_test`, propiedad de `ticketera_user`. Las tres conexiones se verificaron y `backend/.env.test` está excluido de Git. No se modificaron permisos. El esquema aislado tiene los 15 eventos y su inventario para pruebas manuales.

Para cargar únicamente las variables de prueba en una terminal:

```powershell
Set-Location "C:\Users\Win10 1909\Documents\TOPICOSDOS.ING\backend"
Get-Content .env.test | ForEach-Object {
    if ($_ -match '^\s*([A-Za-z_][A-Za-z0-9_]*)=(.*)$') {
        Set-Item "Env:$($matches[1])" $matches[2].Trim().Trim('"').Trim("'")
    }
}
$env:DATABASE_URL = $env:VENTAS_DATABASE_URL
```

Las tres migraciones se aplicaron a las bases aisladas. Los cinco casos de concurrencia e idempotencia de Ventas pasaron. Para repetirlos:

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests\test_ventas_service.py -k ventas_postgresql
```

La regresión aislada fue `121 passed, 2 deselected`. Las pruebas heredadas de
`test_autenticacion.py`, `test_compras.py`, `test_eventos.py` y
`test_modelos_postgresql.py` requieren el esquema monolítico. No se ejecutaron
contra `ticketera_db` ni contra otras bases actuales.

### Pruebas heredadas del monolito

Para ejecutarlas, primero debe existir una base PostgreSQL aislada y desechable
llamada `ticketera_db_test`, con permisos para el usuario de pruebas. No se
crea ni modifica esa base con estos comandos. La variable
`TICKETERA_MONOLITH_TEST_DATABASE_URL` debe configurarse localmente con su URL
completa; no guardar credenciales en el repositorio ni en el historial del
shell. La guarda de `tests/monolith_database.py` rechaza otros motores o
nombres de base y comprueba `current_database()` antes de importar la
aplicación. Si falta la variable, esos módulos se omiten; no se permite el
fallback a `backend/.env`.

Si la base aislada está vacía y se autorizó prepararla, aplicar su esquema
desde `backend` usando explícitamente esa URL. La comprobación previa imprime
solo el nombre de la base y debe terminar correctamente antes de Alembic:

```powershell
Set-Location "C:\Users\Win10 1909\Documents\TOPICOSDOS.ING\backend"
if ([string]::IsNullOrWhiteSpace($env:TICKETERA_MONOLITH_TEST_DATABASE_URL)) {
    throw "Configure TICKETERA_MONOLITH_TEST_DATABASE_URL para ticketera_db_test."
}
$env:DATABASE_URL = $env:TICKETERA_MONOLITH_TEST_DATABASE_URL
.\.venv\Scripts\python.exe -c "import os; from sqlalchemy import create_engine, text; from sqlalchemy.engine import make_url; url=make_url(os.environ['DATABASE_URL']); assert url.get_backend_name() == 'postgresql' and url.database == 'ticketera_db_test', 'URL fuera de la base aislada'; engine=create_engine(url); connection=engine.connect(); actual=connection.execute(text('SELECT current_database()')).scalar_one(); connection.close(); engine.dispose(); assert actual == 'ticketera_db_test', 'La conexión efectiva no apunta a ticketera_db_test'; print(actual)"
if ($LASTEXITCODE -ne 0) { throw "Verificación de destino fallida; no ejecutar Alembic ni pytest." }
.\.venv\Scripts\python.exe -m alembic upgrade head
if ($LASTEXITCODE -ne 0) { throw "No se pudo preparar el esquema monolítico aislado." }
.\.venv\Scripts\python.exe -m pytest -q tests\test_autenticacion.py tests\test_compras.py tests\test_eventos.py tests\test_modelos_postgresql.py
```

La migración `099b7437a406` crea las tablas del esquema heredado. Las pruebas
de compras y eventos agregan datos con identificadores de prueba; utilizar una
base aislada dedicada y conservarla entre ejecuciones o aprovisionar otra base
desechable. No limpiar datos automáticamente ni ejecutar estas instrucciones
con `.env`, `ticketera_db` u otra base principal.

En esta continuación no se configuró ni verificó `ticketera_db_test`, no se
aplicó su esquema y las pruebas heredadas no se ejecutaron contra una base.

### Verificación automatizada aislada

En la validación de esta continuación, las tres conexiones de `.env.test` se
comprobaron por nombre configurado y con `SELECT current_database()` antes de
ejecutar la regresión:

- `ticketera_gateway_test`
- `ticketera_catalogo_test`
- `ticketera_ventas_test`

Resultados:

- `python -m pytest -q tests`: `153 passed, 7 skipped`; los skips corresponden
  a las pruebas heredadas protegidas porque no se configuró
  `TICKETERA_MONOLITH_TEST_DATABASE_URL`. Se ejecutaron las pruebas PostgreSQL
  de concurrencia e idempotencia únicamente contra `ticketera_ventas_test`.
- Tras corregir las etiquetas del historial,
  `python -m pytest -q tests\test_ventas_service.py -k historial`:
  `4 passed, 42 deselected`.
- `python preflight_etapa1.py`: correcto; 35 eventos, metadatos cotejados y
  afiches presentes.
- `openspec validate etapa-1-correcciones-funcionales --strict --type change`:
  válido.
- `git diff --check`: sin errores.

La suite reportó una advertencia deprecada de `starlette.testclient` sobre
`httpx`; no afectó el resultado.

## APIs públicas principales

### Cola virtual para eventos masivos

La revisión de Ventas `0005_ventas_colas_eventos` agrega una configuración de
cola por evento y solicitudes persistentes. Fue aplicada y validada únicamente
en `ticketera_ventas_test`; no se conectó, migró ni modificó `ticketera_ventas`
ni otra base real.

Un administrador configura la cola de un evento con `PUT
/administrador/eventos/{id}/cola`. La configuración contiene `habilitada`,
`capacidad_simultanea`, `maximo_pendientes` y `duracion_turno_segundos`. Los
valores iniciales son 1 cliente simultáneo, 100 solicitudes pendientes y un
turno de 600 segundos. Desactivar la cola conserva las solicitudes históricas
pero las compras nuevas recuperan el flujo directo habitual.

Un cliente autenticado entra mediante `POST /eventos/{id}/cola` con un
`operation_id`; el resultado es idempotente por cliente y operación. `GET
/colas/{solicitud_id}` devuelve exclusivamente la solicitud propia, su estado,
posición vigente y vencimiento; `DELETE /colas/{solicitud_id}` cancela una
espera o un turno habilitado. Cuando una cola llega al máximo pendiente, el
servidor devuelve `429` sin crear otra solicitud. Gateway también expone
`GET /colas/{solicitud_id}/eventos` como SSE autenticado y el mockup usa polling
autenticado cada tres segundos como alternativa compatible con el encabezado
Bearer.

Ventas controla el turno junto al inventario: para un evento con cola activa,
`POST /compras` requiere que el mismo cliente tenga un turno habilitado. La
compra conserva la transacción e idempotencia existentes; al confirmarse marca
la solicitud como comprada y libera el cupo, mientras que un conflicto de
inventario conserva el turno hasta su vencimiento o cancelación. Los eventos
sin cola no cambian su flujo de compra.

El panel `mockups/colas-admin.html` conserva la estética del sitio y permite
consultar, activar o desactivar la cola de cada evento con los parámetros
configurables. El panel de administración de usuarios existente no se pudo
editar en esta sesión por un bloqueo de archivo local de Windows; no se forzó
el acceso ni se alteró ese archivo.

| Método | Ruta | Uso |
|---|---|---|
| POST | `/usuarios` | Registro público |
| POST | `/login` | Inicio de sesión JWT |
| POST | `/password-recovery/request` | Solicitar recuperación |
| POST | `/password-recovery/reset` | Restablecer contraseña |
| POST | `/logout` | Cierre de sesión |
| GET | `/eventos` | Eventos publicados, filtros y disponibilidad actual |
| GET | `/eventos/{id}` | Detalle público |
| GET | `/eventos/{id}/inventario` | Asientos y zonas |
| POST | `/eventos` | Crear borrador como organizador o administrador |
| PATCH | `/eventos/{id}/publicar` | Publicar evento propio; el administrador puede publicar cualquier borrador |
| POST | `/compras` | Confirmar compra |
| GET | `/compras/mias` | Historial del cliente |
| POST | `/administrador/usuarios` | Crear una cuenta con rol asignado por administración |
| GET | `/administrador/usuarios` | Listar usuarios sin hashes de contraseñas |
| PATCH | `/administrador/usuarios/{id}/rol` | Cambiar el rol de una cuenta |
| GET | `/administrador/eventos` | Listar eventos de todos los estados |
| PATCH | `/administrador/eventos/{id}` | Actualizar metadatos de cualquier evento |

Filtros de catálogo: `nombre`, `ciudad`, `categoria`, `fecha`.

Las operaciones protegidas reciben `Authorization: Bearer <JWT>`.

### Contratos de inventario y compra en Ventas

`GET /eventos/{id}/inventario` devuelve los asientos y zonas con disponibilidad
y precios persistidos. Para el inventario numerado canónico, A1–A8 cuestan ARS
500 por asiento, A9–A16 ARS 390 y A17–A24 ARS 150. Las zonas generales incluyen
`precio_unitario` y disponibilidad actual.

`POST /compras` acepta una butaca individual existente:

```json
{
  "operation_id": "op-demo-001",
  "evento_id": 123,
  "asiento_id": 101
}
```

También acepta una selección agrupada de butacas:

```json
{
  "operation_id": "op-demo-002",
  "evento_id": 123,
  "asiento_ids": [101, 109]
}
```

O una cantidad de entradas generales:

```json
{
  "operation_id": "op-demo-003",
  "evento_id": 123,
  "zona_id": 45,
  "cantidad": 2
}
```

La compra agrupada confirma todas las entradas en una transacción; si falta
disponibilidad para cualquier asiento o unidad, no se registra ninguna. Ventas
ignora cualquier `precio_unitario` enviado por el cliente y calcula los
importes desde su inventario persistido.

Una compra individual devuelve `compra` con el precio cobrado. Una operación
con varias entradas devuelve el detalle completo y su total:

```json
{
  "mensaje": "Compra registrada correctamente",
  "compra": {
    "id": 501,
    "evento_id": 123,
    "tipo": "numerada",
    "asiento_id": 101,
    "zona_id": null,
    "operation_id": "op-demo-001",
    "precio_unitario": 500.0,
    "idempotente": false
  }
}
```

Para una compra agrupada, la respuesta completa tiene esta forma:

```json
{
  "mensaje": "Compra registrada correctamente",
  "compra": {
    "evento_id": 123,
    "operation_id": "op-demo-002",
    "compras": [
      {
        "id": 502,
        "evento_id": 123,
        "tipo": "numerada",
        "asiento_id": 101,
        "zona_id": null,
        "operation_id": "op-demo-002",
        "precio_unitario": 500.0
      },
      {
        "id": 503,
        "evento_id": 123,
        "tipo": "numerada",
        "asiento_id": 109,
        "zona_id": null,
        "operation_id": "op-demo-002",
        "precio_unitario": 390.0
      }
    ],
    "total": 890.0,
    "idempotente": false
  }
}
```

Un replay idéntico por cliente y `operation_id` devuelve el resultado existente
con estado HTTP `200`; el mismo identificador con evento o selección diferente
se rechaza con `409`. El orden de los asientos no cambia la identidad de la
operación.

`GET /compras/mias` devuelve por entrada `precio_unitario`, `fecha_compra` y el
`total` de su operación. Los metadatos de operación se repiten en cada entrada
agrupada. Para compras históricas cuyo importe o fecha real no se almacenó, el
valor correspondiente es `null`; no se infiere del precio actual ni de la fecha
de migración.

### Flujo frontend de compra e historial

Las páginas usan el identificador de evento y la operación persistida:

| Página | Ruta | Comportamiento |
|---|---|---|
| Detalle | `mockups/evento.html?id={evento_id}` | Consulta `GET /eventos/{id}` e inventario; un evento agotado o sin precios vendibles no permite continuar. |
| Selección | `mockups/entradas.html?id={evento_id}` | Permite seleccionar asientos o cantidad general; el resumen usa precios y disponibilidad de Ventas. |
| Confirmación | `mockups/confirmacion.html?operation={operation_id}` | Consulta `GET /compras/mias` con el JWT y muestra solo la operación propia que coincide exactamente. |
| Historial | `mockups/mis-compras.html` | Agrupa entradas por `operation_id` y muestra fecha, entradas, precios unitarios y total de cada operación propia. |

La confirmación solo muestra éxito si Ventas devuelve la operación en el
historial autenticado. El frontend no acepta un `cliente_id` para consultar
compras ajenas. Para importes o fechas históricas desconocidos se muestra
“No disponible”; no se reconstruyen con datos actuales.

El historial incluye `asiento_etiqueta` (por ejemplo, `B1`) y `zona_nombre`
para presentar la ubicación, además de los identificadores. Si un asiento
histórico no tiene fila y posición verificables, la etiqueta será `null` y el
frontend conservará el fallback al identificador del asiento.

## Autenticación y matriz de permisos
El registro `POST /usuarios` sólo crea cuentas `cliente` con correos de dominio
no institucional, aunque el cuerpo incluya un campo `rol`. Requiere `nombre`,
`email`, `contrasena` y `confirmar_contrasena`; las contraseñas deben coincidir,
tener al menos ocho caracteres e incluir letras y números. Los correos
`@administrador.tkt.com` y `@organizador.tkt.com` reciben `403` con la
indicación de solicitar el alta a un administrador y no crean una cuenta.
Una cuenta pública nueva devuelve:

```json
{
  "mensaje": "Cuenta creada correctamente. Iniciá sesión para continuar",
  "nombre": "Cliente Ejemplo",
  "email": "cliente@example.com",
  "rol": "cliente"
}
```

| Operación | Anónimo | Cliente | `event_owner` | Administrador |
|---|---:|---:|---:|---:|
| Explorar eventos y consultar inventario | Sí | Sí | Sí | Sí |
| Registrarse e iniciar sesión | Sí | Sí | Sí | Sí |
| Comprar entradas y consultar el historial propio | No | Sí | No | No |
| Crear y publicar eventos | No | No | Solo propios | Global |
| Consultar o cambiar roles de usuarios | No | No | No | Sí |
| Consultar o actualizar eventos administrativamente | No | No | No | Sí |

`POST /administrador/usuarios` y `PATCH /administrador/usuarios/{id}/rol` sólo
aceptan JWT de administrador. Para asignar `administrador`, el correo debe ser
exactamente `@administrador.tkt.com`; para asignar `event_owner`, debe ser
exactamente `@organizador.tkt.com`. Las altas nuevas de `cliente` requieren un
dominio no institucional. Una combinación incompatible devuelve `422` y no
persiste el alta ni el cambio. Una degradación administrativa a `cliente` se
permite incluso si el correo existente es institucional, sin modificar ese
correo, siempre que no active otra protección vigente.

El Gateway devuelve `401` si falta o no es válido el JWT y `403` si el rol no
está autorizado. Catálogo comprueba la propiedad antes de permitir que un
organizador publique un borrador; Ventas vuelve a verificar esa autorización
antes de registrar inventario. Los cambios de rol no permiten que un
administrador se quite a sí mismo el rol ni que se quite el rol de administrador
a la última cuenta administradora.

### Ciclo de vida seguro de usuarios

Cada usuario posee un estado persistido `activo`, inicializado en `true` para
las cuentas existentes y las nuevas altas. Sólo un administrador puede cambiar
ese estado mediante `PATCH /administrador/usuarios/{id}/estado` con
`{"activo": true|false}`. Un administrador no puede cambiar el estado de su
propia cuenta y la plataforma no permite desactivar al último administrador
activo. Reactivar conserva el identificador, el rol, la contraseña y todos los
historiales asociados.

El Gateway consulta el estado persistido en cada operación autenticada. Por lo
tanto, una cuenta desactivada no puede iniciar sesión ni reutilizar un JWT
emitido antes de la desactivación; las solicitudes protegidas se rechazan antes
de reenviarse a Catálogo o Ventas.

`GET /administrador/usuarios/{id}/compras` permite al administrador consultar
el historial existente de compras de una cuenta. `DELETE
/administrador/usuarios/{id}` sólo elimina físicamente una cuenta sin compras
ni eventos. Antes de borrar, Gateway consulta conteos internos de referencias a
Ventas y Catálogo: si existe alguna referencia o cualquiera de esos servicios
no responde o devuelve una respuesta inválida, la baja se rechaza y la
alternativa segura es desactivar la cuenta. Tampoco se permite eliminar la
cuenta propia ni al último administrador activo.

La API de administración expone las acciones de desactivar/reactivar, ver
compras y eliminar, además de conservar la administración de roles. Las
confirmaciones y mensajes de error del cliente no sustituyen las validaciones de
permisos ni de integridad del backend.

La política de dominios se aplica únicamente a nuevas altas y cambios futuros
de rol. El ciclo de vida incorpora la migración Gateway `0003_gateway_usuario_activo`;
no modifica ni elimina usuarios, roles, hashes de contraseña, compras, eventos
ni historiales existentes. No agrega dependencias.

La revisión `0003_gateway_usuario_activo` se aplicó en la base Gateway. La
verificación posterior confirmó que los 18 usuarios existentes conservaron sus
identificadores, roles y hashes de contraseña, y quedaron inicializados con
`activo=true`. Se generaron y comprobaron respaldos antes y después de la
operación; Catálogo y Ventas no recibieron migraciones durante este cambio.

El frontend guarda la identidad devuelta por `POST /login` en el almacenamiento
local para mostrar el nombre y la navegación correspondiente. `mockups/auth-ui.js`
oculta las secciones que no corresponden al rol, protege visualmente las páginas
de gestión y limpia la sesión al cerrar sesión. La autorización efectiva siempre
se valida en el backend.

Ejemplo protegido (reemplace `<JWT>` en una terminal; no guarde tokens en Git):

```powershell
curl.exe -H "Authorization: Bearer <JWT>" http://127.0.0.1:8000/administrador/usuarios
```

## Inicio seguro de la demostración

Desde la raíz del proyecto, iniciar los cuatro servicios con el entorno aislado:

```powershell
Set-Location "C:\Users\Win10 1909\Documents\TOPICOSDOS.ING"
.\scripts\demo.ps1 -Action Start
```

El comando carga `backend/.env.test` sin imprimir variables, verifica que las
tres URLs apunten a `ticketera_gateway_test`, `ticketera_catalogo_test` y
`ticketera_ventas_test`, y comprueba los puertos 8000, 8002, 8003 y 5500 antes
de lanzar procesos. No ejecuta migraciones ni seeds. Si alguno de esos puertos
está ocupado, cancela el inicio antes de arrancar cualquier servicio.

Consultar el estado y detener solo los procesos registrados por el script:

```powershell
.\scripts\demo.ps1 -Action Status
.\scripts\demo.ps1 -Action Stop
```

Cada servicio debe devolver HTTP 200 en `/health`; el frontend se verifica en
`http://127.0.0.1:5500/`. Los logs de inicio quedan en la carpeta temporal del
usuario; un error de health check muestra su ruta para troubleshooting.

Si el inicio falla, revisar primero `-Action Status`, los logs indicados y la
disponibilidad de los cuatro puertos. `-Action Stop` solo detiene procesos cuyo
PID, hora de inicio, ejecutable y comando coinciden con el registro del script;
no termina procesos ajenos. No iniciar el Gateway y el Core legado
simultáneamente en el puerto 8000.

## Lista de aceptación manual

Ejecutar con Gateway, Catálogo y Ventas apuntando a las bases aisladas de
`.env.test`; no usar `backend/.env` para estas pruebas.

1. Registrar una cuenta y repetir el registro con el mismo correo; verificar
   validaciones, mensaje de duplicado e inicio de sesión.
2. Filtrar el catálogo por ciudad, categoría y fecha; abrir
   `evento.html?id={evento_id}` y comprobar que el detalle conserva ese ID.
3. Desde el detalle, abrir `entradas.html?id={evento_id}`; comprobar que los
   asientos ocupados/sin precio y las zonas agotadas no se pueden seleccionar.
4. Combinar butacas de filas con precios distintos; verificar el total y que
   `POST /compras` contiene `asiento_ids` y `operation_id`, sin precios del
   cliente.
5. Para acceso general, probar cantidad cero, una cantidad mayor a la
   disponibilidad y una cantidad válida; solo la última puede confirmarse y
   debe enviar `zona_id` y `cantidad`.
6. Intentar confirmar sin iniciar sesión; comprobar el aviso y que no se envía
   el POST de compra.
7. Provocar un conflicto de disponibilidad; comprobar el mensaje, la limpieza
   de la selección y la recarga del inventario.
8. Tras una compra válida, abrir `confirmacion.html?operation={operation_id}`;
   verificar entradas, precios, fecha y total devueltos por Ventas. Una
   operación ajena a la sesión no debe aparecer como confirmada.
9. Abrir `mis-compras.html` con el mismo cliente; comprobar agrupación por
   operación, precios unitarios y total, y que una cuenta distinta solo vea su
   propio historial.
10. Para registros históricos sin precio o fecha almacenados, comprobar que se
    indica “No disponible” y que no se usan precios actuales ni fechas de
    migración.

### Resultado de aceptación manual en esta continuación

Se iniciaron Gateway, Catálogo, Ventas y el frontend con `scripts/demo.ps1`;
los cuatro health checks respondieron correctamente y las conexiones
correspondieron a las bases `_test`.

- Registro, rechazo de correo duplicado, inicio de sesión y navegación de
  cliente: correctos.
- Filtros combinados de ciudad, categoría y fecha, detalle por ID e imagen:
  correctos.
- Selección numerada: se corrigió la etiqueta visual para mostrar A1-A8,
  B1-B8 y C1-C8 aunque Ventas conserve sus nombres históricos. A1+B1 totalizó
  ARS 890; el POST real incluyó solo IDs de asiento y `operation_id`, sin
  precios del cliente. La compra se confirmó y apareció agrupada en el
  historial con etiquetas, precios, fecha y total.
- Tras recargar, A1 y B1 aparecieron ocupados. La cuenta de otro cliente vio
  historial vacío y no pudo verificar la operación ajena. Sin sesión, la
  confirmación mostró el aviso y no emitió POST.
- Un 409 controlado desde el navegador limpió la selección y recargó el
  inventario.
- Al inicio no había zonas generales disponibles. Con autorización, se creó
  un evento y una zona nuevos únicamente en `ticketera_catalogo_test` y
  `ticketera_ventas_test` (4 unidades a ARS 250), sin modificar ni borrar
  registros existentes. Desde el navegador, 0 y 5/4 quedaron bloqueados; la
  compra real de 3 unidades envió `evento_id`, `zona_id`, `cantidad` y
  `operation_id`, sin precio del cliente. Confirmación e historial mostraron
  tres entradas de ARS 250, total ARS 750; Ventas reflejó 1 unidad restante.
