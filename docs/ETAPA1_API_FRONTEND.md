# Etapa I – APIs, frontend y operación PostgreSQL

## Estado verificado

Verificado el 1 de diciembre de 2026:

- Gateway: base `ticketera_gateway`, revisión `0002_gateway_password_reset`.
- Catálogo: base `ticketera_catalogo`, revisión `0002_catalogo_metadatos`; 69 eventos en total, 54 previos conservados y 15 eventos de afiche publicados.
- Ventas: base `ticketera_ventas`, revisión `0001_ventas_schema`, tablas `asientos`, `zonas` y `compras`.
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

No se prepara una migración nueva. Las tareas pendientes utilizan el esquema existente de `asientos`, `zonas` y `compras`.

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

Cargar las variables de `backend/.env` en la sesión de PowerShell sin imprimir sus valores:

```powershell
Set-Location "C:\Users\Win10 1909\Documents\TOPICOSDOS.ING\backend"
Get-Content .env | ForEach-Object {
    if ($_ -match '^\s*([A-Za-z_][A-Za-z0-9_]*)=(.*)$') {
        Set-Item "Env:$($matches[1])" $matches[2].Trim().Trim('"').Trim("'")
    }
}
```

Los comandos aplicados (y seguros de repetir con Alembic) fueron:

```powershell
.\.venv\Scripts\python.exe -m alembic -c gateway\alembic.ini upgrade head
.\.venv\Scripts\python.exe -m alembic -c catalogo\alembic.ini upgrade head
```

Gateway y Catálogo quedaron en sus revisiones `0002`; Ventas permanece en `0001`. No ejecutar `downgrade` ni limpiar bases existentes.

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

La regresión aislada fue `121 passed, 2 deselected`. Se excluyen las pruebas heredadas de `test_compras.py`, `test_eventos.py` y `test_modelos_postgresql.py`, y dos pruebas de autenticación que requieren el esquema monolítico `ticketera_db`; no existe una base aislada para ese esquema y no se apuntó a producción.

## APIs públicas principales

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

## Autenticación y matriz de permisos

El registro `POST /usuarios` siempre asigna el rol `cliente`, aunque el cuerpo
incluya un campo `rol`. Requiere `nombre`, `email`, `contrasena` y
`confirmar_contrasena`; las contraseñas deben coincidir, tener al menos ocho
caracteres e incluir letras y números. Una cuenta nueva devuelve:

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

El Gateway devuelve `401` si falta o no es válido el JWT y `403` si el rol no
está autorizado. Catálogo comprueba la propiedad antes de permitir que un
organizador publique un borrador; Ventas vuelve a verificar esa autorización
antes de registrar inventario. Los cambios de rol no permiten que un
administrador se quite a sí mismo el rol ni que se quite el rol de administrador
a la última cuenta administradora.

El frontend guarda la identidad devuelta por `POST /login` en el almacenamiento
local para mostrar el nombre y la navegación correspondiente. `mockups/auth-ui.js`
oculta las secciones que no corresponden al rol, protege visualmente las páginas
de gestión y limpia la sesión al cerrar sesión. La autorización efectiva siempre
se valida en el backend.

Ejemplo protegido (reemplace `<JWT>` en una terminal; no guarde tokens en Git):

```powershell
curl.exe -H "Authorization: Bearer <JWT>" http://127.0.0.1:8000/administrador/usuarios
```

## Inicio manual seguro

Usar las bases aisladas para que los registros y compras de prueba no escriban en las bases actuales. En cada una de tres terminales de PowerShell, cargar `backend/.env.test` sin mostrar sus valores:

```powershell
Set-Location "C:\Users\Win10 1909\Documents\TOPICOSDOS.ING\backend"
Get-Content .env.test | ForEach-Object {
    if ($_ -match '^\s*([A-Za-z_][A-Za-z0-9_]*)=(.*)$') {
        Set-Item "Env:$($matches[1])" $matches[2].Trim().Trim('"').Trim("'")
    }
}
$env:DATABASE_URL = $env:VENTAS_DATABASE_URL
$env:CATALOGO_URL = "http://127.0.0.1:8002"
$env:VENTAS_URL = "http://127.0.0.1:8003"
.\.venv\Scripts\python.exe -m uvicorn gateway.main:app --host 127.0.0.1 --port 8000
```

```powershell
Set-Location "C:\Users\Win10 1909\Documents\TOPICOSDOS.ING\backend"
Get-Content .env.test | ForEach-Object {
    if ($_ -match '^\s*([A-Za-z_][A-Za-z0-9_]*)=(.*)$') {
        Set-Item "Env:$($matches[1])" $matches[2].Trim().Trim('"').Trim("'")
    }
}
$env:DATABASE_URL = $env:VENTAS_DATABASE_URL
$env:CATALOGO_URL = "http://127.0.0.1:8002"
$env:VENTAS_URL = "http://127.0.0.1:8003"
.\.venv\Scripts\python.exe -m uvicorn catalogo.main:app --host 127.0.0.1 --port 8002
```

```powershell
Set-Location "C:\Users\Win10 1909\Documents\TOPICOSDOS.ING\backend"
Get-Content .env.test | ForEach-Object {
    if ($_ -match '^\s*([A-Za-z_][A-Za-z0-9_]*)=(.*)$') {
        Set-Item "Env:$($matches[1])" $matches[2].Trim().Trim('"').Trim("'")
    }
}
$env:DATABASE_URL = $env:VENTAS_DATABASE_URL
$env:CATALOGO_URL = "http://127.0.0.1:8002"
$env:VENTAS_URL = "http://127.0.0.1:8003"
.\.venv\Scripts\python.exe -m uvicorn ventas.main:app --host 127.0.0.1 --port 8003
```

Abrir `mockups/index.html` directamente o servir `mockups/` con VS Code Live Server. Si se usa `backend/.env` en vez de `.env.test`, las operaciones manuales persistirán en las bases actuales.

No iniciar el Gateway y el Core legado simultáneamente en el puerto 8000.

## Pruebas manuales mínimas

1. Registrar una cuenta nueva.
2. Repetir el registro con el mismo correo y verificar el mensaje de duplicado.
3. Iniciar sesión con credenciales válidas e inválidas.
4. Filtrar eventos por ciudad, categoría y fecha.
5. Abrir detalle de un evento y consultar inventario.
6. Confirmar una entrada numerada o general.
7. Recargar el detalle y verificar el inventario actualizado.
8. Consultar el historial con el mismo usuario.
