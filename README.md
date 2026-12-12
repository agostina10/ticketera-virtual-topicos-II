# Trabajo Final – Tópicos de Ingeniería de Software II (2026)

## Plataforma de Ticketera Virtual

**Alumna:** María Agostina Giordano  
**Carrera:** Maestría en Ingeniería de Software  
**Modalidad:** Individual  
**Año:** 2026

## 1. Descripción del proyecto

El proyecto consiste en el desarrollo de una plataforma de ticketera virtual que permite gestionar eventos y realizar la compra de entradas.

La idea es simular el funcionamiento de una ticketera, donde los usuarios puedan consultar diferentes eventos, seleccionar sus entradas y realizar una compra, mientras que los organizadores puedan crear y publicar sus propios eventos.

Uno de los principales desafíos del proyecto es garantizar que una misma entrada no pueda venderse dos veces, incluso cuando varios usuarios intenten comprarla al mismo tiempo.

Para el desarrollo del sistema se decidió trabajar con una arquitectura de microservicios, separando las responsabilidades de la aplicación para facilitar su mantenimiento, crecimiento y la incorporación de nuevas funcionalidades.

## 2. Objetivos del proyecto

- Desarrollar una plataforma funcional para la gestión de eventos y la compra de entradas.
- Implementar diferentes tipos de usuarios con sus respectivos permisos.
- Garantizar la integridad de los datos y evitar la doble venta de entradas.
- Aplicar los conceptos y herramientas trabajados durante la materia.
- Utilizar una arquitectura de microservicios.
- Incorporar pruebas automatizadas que permitan verificar el funcionamiento del sistema.
- Desarrollar el proyecto de manera incremental, utilizando OpenSpec.

## 3. Tipos de usuarios

El sistema cuenta con tres tipos de usuarios:

Organizador (Event Owner)

Es el responsable de crear, diseñar y publicar sus propios eventos. Puede definir el nombre, la descripción, la fecha, la ubicación, la categoría y la capacidad del evento, cargar su afiche desde la computadora y configurar la distribución de los asientos y los precios de las entradas.

También puede consultar sus propios eventos y editar aquellos que todavía se encuentran en estado borrador.

Administrador

Es el responsable de la gestión general de la plataforma. Puede consultar y administrar los usuarios y eventos del sistema.

Al igual que el organizador, puede crear eventos, cargar sus afiches, configurar los asientos, establecer los precios y publicar eventos.

A diferencia del organizador, tiene acceso a la gestión global de los eventos, independientemente de quién los haya creado.

### Cliente

Puede registrarse, iniciar sesión, consultar los eventos publicados, utilizar los filtros de búsqueda, seleccionar entradas, realizar compras y consultar su historial.

Cada usuario tiene acceso a diferentes funcionalidades según el rol que tenga asignado.

## 4. Funcionalidades desarrolladas en la Etapa I

### Gestión de usuarios

- Registro de nuevos usuarios.
- Inicio y cierre de sesión.
- Validación de correos electrónicos registrados.
- Confirmación y recuperación de contraseña.
- Autenticación mediante JWT.
- Almacenamiento seguro de contraseñas mediante bcrypt.
- Gestión de roles y permisos.
- Consulta del perfil del usuario.
- Administración de usuarios.

El registro público crea únicamente cuentas cliente con correos no institucionales. Los correos `@administrador.tkt.com` y `@organizador.tkt.com` deben solicitar el alta a un administrador autenticado. La administración crea o promueve administradores sólo con `@administrador.tkt.com` y organizadores sólo con `@organizador.tkt.com`; las combinaciones incompatibles se rechazan. Las degradaciones a cliente se permiten sin cambiar el correo y se conservan las protecciones del último administrador. Esta regla opera sobre nuevas altas y cambios futuros, sin modificar usuarios, contraseñas, compras, eventos ni historiales existentes y sin requerir migraciones.

### Gestión de eventos

Los organizadores pueden crear eventos ingresando diferentes datos:

- Nombre del evento.
- Descripción.
- Fecha.
- Lugar.
- Ciudad.
- Categoría.
- Imagen representativa.
- Capacidad.
- Modalidad de las entradas.
- Precio.

Los eventos pueden guardarse como borradores y publicarse posteriormente.

También se incorporó la posibilidad de seleccionar una imagen desde la computadora, en lugar de ingresar manualmente una dirección URL.

### Catálogo de eventos

El catálogo permite consultar los eventos publicados y acceder a la información de cada uno.

Se incorporaron filtros de búsqueda por nombre, ciudad, categoría y fecha.

Para representar diferentes situaciones se cargaron eventos de demostración correspondientes a distintas ciudades y categorías, como teatro, comedia, rock, jazz, música en vivo y festivales.

### Entradas numeradas y no numeradas

El sistema permite trabajar con dos modalidades de entradas.

**Entradas numeradas:** el organizador puede configurar la cantidad de filas y asientos del evento. También puede establecer un precio único o diferentes precios según la ubicación.

Para facilitar la selección de entradas, se utilizan distintos colores que permiten identificar las categorías de los asientos:

| Categoría | Color |
|---|---|
| Preferencial | Verde |
| Intermedia | Amarillo |
| Económica | Azul |

Los precios son configurables al momento de crear el evento.

**Entradas no numeradas:** se utilizan para eventos con acceso general, donde el cliente selecciona la cantidad de entradas que desea comprar sin elegir un asiento específico.

### Compra de entradas

El cliente puede seleccionar una o varias entradas, visualizar el importe total y confirmar la compra.

Una vez realizada la operación, las entradas quedan registradas en la base de datos y los asientos comprados dejan de estar disponibles para otros usuarios.

También se incorporó una pantalla de confirmación y un historial donde cada cliente puede consultar sus compras.

El sistema simula el proceso de compra, pero no realiza pagos reales.

### Gestión de eventos desde los paneles

Se desarrollaron pantallas diferenciadas para el administrador y el organizador.

Se incorporaron operaciones de consulta, publicación, edición de borradores y eliminación de eventos.

Para conservar la integridad de la información, los eventos que tienen compras asociadas no pueden eliminarse mediante el flujo normal de la aplicación.

La restricción definitiva de la eliminación exclusivamente al administrador se encuentra pendiente de verificación y ajuste.

## 5. Arquitectura del sistema

Para el desarrollo del proyecto se decidió utilizar una arquitectura basada en microservicios.

Esta arquitectura permite dividir el sistema en servicios más pequeños, donde cada uno tiene una responsabilidad específica.

Actualmente, el sistema está compuesto por tres servicios principales:

### API Gateway

Es el punto de entrada a la aplicación.

Se encarga de recibir las solicitudes del frontend, gestionar la autenticación, validar los permisos de los usuarios y comunicarse con los demás servicios.

### Servicio de Catálogo

Es el responsable de gestionar la información relacionada con los eventos.

Entre sus responsabilidades se encuentran la creación, consulta, publicación y actualización de eventos, los filtros de búsqueda y la gestión de imágenes.

### Servicio de Ventas

Es el responsable de gestionar las entradas, los asientos, la disponibilidad y las compras.

También contiene la lógica necesaria para controlar la concurrencia y evitar que una misma entrada pueda venderse más de una vez.

Los servicios se comunican mediante solicitudes HTTP y cada uno cuenta con su propia base de datos PostgreSQL.

Esta separación permite organizar mejor las responsabilidades y reducir la dependencia entre los distintos componentes.

## 6. Bases de datos

Para el almacenamiento de la información se utiliza PostgreSQL.

Inicialmente se trabajó con una estructura más centralizada, pero durante el desarrollo se decidió separar la información de acuerdo con las responsabilidades de cada microservicio.

| Base de datos | Información almacenada |
|---|---|
| ticketera_gateway | Usuarios, roles y recuperación de contraseña. |
| ticketera_catalogo | Eventos, organizadores, categorías e información del catálogo. |
| ticketera_ventas | Asientos, zonas, disponibilidad, compras y operaciones de compra. |

Se utiliza SQLAlchemy para trabajar con las bases de datos desde Python y Alembic para gestionar las modificaciones en sus estructuras mediante migraciones.

Además, se configuraron bases de datos independientes para ejecutar las pruebas automatizadas sin utilizar las bases de funcionamiento de la aplicación.

## 7. Desafíos técnicos

### Control de concurrencia

Uno de los desafíos principales es evitar que dos o más usuarios puedan comprar la misma entrada al mismo tiempo.

Para resolver este problema se utilizan transacciones, bloqueos y validaciones sobre la disponibilidad de las entradas.

De esta manera, cuando varios usuarios intentan comprar un mismo asiento, solamente una operación puede completarse correctamente.

### Idempotencia

La idempotencia permite evitar que una misma operación de compra se registre más de una vez.

Por ejemplo, si un usuario realiza una compra y vuelve a enviar la misma solicitud debido a un problema de conexión, el sistema puede identificar que esa operación ya fue procesada.

Para esto se utiliza un identificador de operación asociado al cliente.

### Registro de solicitudes HTTP

Se incorporó un mecanismo de registro de solicitudes HTTP que permite conocer:

- El servicio que recibió la solicitud.
- El método HTTP utilizado.
- La ruta solicitada.
- El código de respuesta.
- El tiempo de procesamiento.

Esta información permite realizar un seguimiento del funcionamiento de los servicios y facilita la identificación de posibles errores.

Por seguridad, no se registran contraseñas ni tokens de autenticación.

## 8. Tecnologías y herramientas utilizadas

| Tecnología o herramienta | Utilización |
|---|---|
| Python | Desarrollo de la lógica del backend. |
| FastAPI | Creación de las APIs de los microservicios. |
| PostgreSQL | Almacenamiento persistente de la información. |
| SQLAlchemy | Comunicación entre Python y las bases de datos. |
| Alembic | Gestión de migraciones. |
| Pydantic | Validación de los datos recibidos por las APIs. |
| JWT | Autenticación de usuarios. |
| bcrypt | Protección de contraseñas. |
| HTTPX | Comunicación HTTP entre servicios. |
| HTML | Estructura de las pantallas. |
| CSS | Diseño y presentación de la interfaz. |
| JavaScript | Interacción del frontend con las APIs. |
| Pillow | Validación de imágenes. |
| Swagger | Documentación y pruebas de las APIs. |
| pytest | Ejecución de pruebas automatizadas. |
| OpenSpec | Desarrollo guiado por especificaciones. |
| Git | Control de versiones. |
| GitHub | Alojamiento del repositorio. |
| GitHub Actions | Automatización de pruebas e integración continua. |
| Visual Studio Code | Entorno de desarrollo. |
| GitHub Copilot | Asistencia durante la implementación del proyecto. |

## 9. Metodología de desarrollo

El proyecto se desarrolla de manera incremental, utilizando OpenSpec como herramienta para organizar los requerimientos, las decisiones técnicas y las tareas de implementación.

El flujo de trabajo utilizado es:

**Proposal → Specs → Design → Tasks → Implement → Archive**

Cada cambio comienza con una propuesta donde se describe qué se quiere implementar.

Luego se definen las especificaciones, se toman las decisiones de diseño y se organizan las tareas necesarias.

Una vez realizada la implementación, se ejecutan las pruebas correspondientes y se verifica que el resultado coincida con lo especificado antes de archivar el cambio.

También se utiliza Git para mantener un registro de las modificaciones realizadas durante el desarrollo.

Durante el proyecto se trabajó con GitHub Copilot como herramienta de asistencia para la generación, modificación y revisión de código, utilizando las especificaciones de OpenSpec como guía.

Las funcionalidades desarrolladas se revisaron mediante pruebas automatizadas y pruebas manuales desde Swagger y la interfaz de la aplicación.

## 10. Etapas del proyecto

El proyecto se encuentra dividido en tres etapas, de acuerdo con el enunciado del trabajo final.

### Etapa I – Core

Comprende el desarrollo del núcleo principal de la aplicación:

- Backend y APIs.
- Arquitectura de microservicios.
- Autenticación y gestión de usuarios.
- Gestión y publicación de eventos.
- Compra de entradas.
- Control de concurrencia.
- Idempotencia.
- Mockups conectados al backend.
- Pruebas automatizadas.

Estado: implementación principal realizada, con pruebas aprobadas y revisión final de OpenSpec pendiente.

### Etapa II – Integración

Comprende la incorporación de nuevas funcionalidades:

- Sistema de recomendaciones de eventos.
- Estrategias de caché.
- Mejora de los tiempos de respuesta.

Como funcionalidad complementaria se propone incorporar un chatbot que permita realizar consultas sobre los eventos disponibles utilizando lenguaje natural.

Estado: recomendaciones y caché local implementadas y verificadas; el chatbot continúa fuera del alcance de esta etapa y queda como mejora futura.

### Etapa III – Escalabilidad

Comprende la incorporación de funcionalidades relacionadas con el crecimiento de la plataforma:

- Colas de venta para eventos masivos.
- Procesamiento asíncrono.
- Solicitud y gestión de devoluciones.
- Búsqueda avanzada de eventos.
- Pruebas de estrés.

Estado: pendiente de implementación.

## 11. Estructura del proyecto

```text
backend/
    app/
    gateway/
    catalogo/
    ventas/
    migrations/
    tests/

mockups/

openspec/
    changes/
    specs/

docs/

.github/
    workflows/

README.md
CONTRIBUTE.md
```

La carpeta `backend` contiene la lógica de la aplicación, los microservicios, las migraciones y las pruebas.

La carpeta `mockups` contiene las pantallas de la ticketera y su conexión con las APIs.

En `openspec` se encuentran las especificaciones, las propuestas, los diseños y las tareas correspondientes a los cambios realizados.

La carpeta `docs` contiene documentación complementaria del proyecto.

## 12. Configuración y ejecución local

Para ejecutar el proyecto se necesita tener instalado Python y PostgreSQL.

Los siguientes comandos corresponden a un entorno Windows utilizando PowerShell.

### Preparación del entorno

Desde la raíz del proyecto:

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Luego se debe configurar el archivo `.env` utilizando `.env.example` como referencia.

En este archivo se establecen las conexiones a las bases de datos, las direcciones de los servicios y la clave utilizada para la autenticación.

Las bases de datos PostgreSQL deben existir previamente.

Por seguridad, el archivo `.env` no debe subirse al repositorio.

### Migraciones

Las migraciones permiten crear y actualizar las estructuras de las bases de datos.

Desde la carpeta `backend`, se pueden ejecutar las migraciones de los microservicios con los siguientes comandos:

```powershell
python -c "from dotenv import load_dotenv; load_dotenv('.env', override=True); from alembic.config import Config; from alembic import command; command.upgrade(Config('gateway/alembic.ini'), 'head')"
```

```powershell
python -c "from dotenv import load_dotenv; load_dotenv('.env', override=True); from alembic.config import Config; from alembic import command; command.upgrade(Config('catalogo/alembic.ini'), 'head')"
```

```powershell
python -c "from dotenv import load_dotenv; load_dotenv('.env', override=True); from alembic.config import Config; from alembic import command; command.upgrade(Config('ventas/alembic.ini'), 'head')"
```

Antes de ejecutar las migraciones se debe verificar que las conexiones correspondan a las bases de datos deseadas.

### Inicio de los microservicios

Cada microservicio debe ejecutarse en una terminal independiente, desde la carpeta `backend` y con el entorno virtual activado.

**Terminal 1 – Gateway**

```powershell
python -m uvicorn gateway.main:app --reload --port 8000 --env-file .env
```

**Terminal 2 – Catálogo**

```powershell
python -m uvicorn catalogo.main:app --reload --port 8002 --env-file .env
```

**Terminal 3 – Ventas**

```powershell
python -m uvicorn ventas.main:app --reload --port 8003 --env-file .env
```

### Inicio del frontend

Desde la raíz del proyecto, abrir una cuarta terminal y ejecutar:

```powershell
cd mockups
python -m http.server 5500
```

Luego ingresar desde el navegador a:

http://localhost:5500/index.html

### Documentación de las APIs

FastAPI permite consultar la documentación de cada servicio mediante Swagger.

| Servicio | Dirección |
|---|---|
| Gateway | http://127.0.0.1:8000/docs |
| Catálogo | http://127.0.0.1:8002/docs |
| Ventas | http://127.0.0.1:8003/docs |

Desde estas direcciones se pueden consultar y probar los diferentes endpoints.

## 13. Pruebas realizadas

Durante el desarrollo se realizaron diferentes tipos de pruebas para verificar el funcionamiento del sistema.

- Pruebas unitarias.
- Pruebas de integración.
- Pruebas de autenticación.
- Pruebas de registro de usuarios.
- Pruebas de validación de roles.
- Pruebas de creación y publicación de eventos.
- Pruebas de compra de entradas numeradas y no numeradas.
- Pruebas de concurrencia.
- Pruebas de idempotencia.
- Pruebas de regresión.
- Pruebas manuales desde la interfaz y Swagger.

Para ejecutar las pruebas automatizadas, desde la carpeta `backend`:

```powershell
python -m pytest -q -rs
```

### Últimos resultados obtenidos

| Resultado | Cantidad |
|---|---:|
| Pruebas aprobadas | 156 |
| Pruebas fallidas | 0 |
| Pruebas omitidas | 7 |
| Advertencias | 1 |

Las siete pruebas omitidas corresponden a componentes heredados del monolito inicial que requieren una base de datos de pruebas específica.

La advertencia corresponde a una dependencia utilizada por las herramientas de testing.

### Aislamiento de las pruebas

Durante el desarrollo se detectó que algunas ejecuciones anteriores habían generado usuarios y eventos de prueba en las bases utilizadas por la aplicación.

Para solucionar este problema se realizaron respaldos y se eliminaron los registros identificados como datos de prueba.

Posteriormente se incorporó el archivo `tests/conftest.py`, que permite cargar y validar la configuración de las bases de pruebas desde `.env.test`.

Las bases utilizadas para las pruebas son:

- ticketera_gateway_test
- ticketera_catalogo_test
- ticketera_ventas_test

Después de ejecutar nuevamente las 156 pruebas, se verificó que los usuarios y eventos de prueba eliminados no volvieran a aparecer en las bases principales.

Esta separación permite realizar pruebas sin afectar los datos utilizados para demostrar el funcionamiento de la ticketera.

### Resultados de Etapa II: recomendaciones y caché

Las recomendaciones se generan en el Gateway a partir del historial de **compras activas** del cliente, el catálogo publicado y la disponibilidad que administra Ventas. Los resultados excluyen eventos con alguna compra activa; cuando una devolución total es aprobada y todas las compras asociadas quedan inactivas, el evento vuelve a ser elegible. Las devoluciones pendientes o rechazadas conservan la compra activa y, por lo tanto, la exclusión.

La caché utiliza únicamente memoria local del proceso Gateway y biblioteca estándar de Python. El catálogo utilizado por el recomendador tiene un TTL de 120 segundos y las recomendaciones por cliente/límite uno de 60 segundos. No se almacenan JWT, contraseñas ni historiales completos en claves o logs. Al ser una caché por proceso, no se comparte entre varias instancias; los TTL y la revalidación de disponibilidad reducen la obsolescencia ante cambios externos.

#### Pruebas automatizadas registradas

- **Pruebas nuevas o ampliadas de Etapa II:** cubren preferencias inferidas sólo desde compras activas, exclusión y reincorporación de eventos después de devoluciones, revalidación de entradas cacheadas e invalidaciones de caché tras compras y aprobación de devoluciones.
- **Pruebas repetidas de regresión:** el conjunto previamente aprobado se ejecutó sobre las bases aisladas `ticketera_gateway_test`, `ticketera_catalogo_test` y `ticketera_ventas_test`; el resultado registrado fue **57 aprobadas y 1 advertencia**. No se repitió durante la documentación posterior porque no hubo cambios funcionales después de esa aprobación.

#### Integración HTTP end-to-end aprobada

El 12 de diciembre de 2026 se ejecutó una validación HTTP contra un entorno temporal administrado por el proyecto, usando únicamente las tres bases `_test` y datos sintéticos con limpieza selectiva posterior. El informe de ejecución se conservó fuera del repositorio para no incorporar identificadores temporales ni información sensible.

La integración verificó:

- `GET /recomendaciones/mias?limite=51` autenticado devuelve `422`.
- La primera consulta válida registra un **MISS** y la consulta inmediata siguiente un **HIT** de recomendaciones.
- Una compra confirmada invalida la caché, cambia el asiento de `disponible` a `vendido`, recompone el resultado con **MISS** y excluye el evento comprado.
- Una devolución pendiente conserva la compra activa, mantiene el inventario vendido y conserva la exclusión.
- La aprobación de la devolución invalida la caché, deja la compra inactiva, restaura el inventario a `disponible`, fuerza una nueva recomposición con **MISS** y vuelve elegible el evento.

Los logs de observabilidad confirmaron eventos `hit`, `miss`, `stored` e `invalidated` de la caché sin registrar credenciales, JWT ni historiales completos. La limpieza eliminó solamente los usuarios, eventos, asientos, compra, operación y devolución sintéticos de la ejecución, y se verificó la identidad de las tres bases de prueba antes y después de limpiar.

## 14. Control de versiones e integración continua

Se utiliza Git para registrar los cambios realizados durante el desarrollo y GitHub para almacenar el repositorio.

El trabajo se organiza mediante ramas de desarrollo, lo que permite incorporar modificaciones sin afectar directamente la rama principal.

También se cuenta con un workflow de GitHub Actions para automatizar la ejecución de pruebas y la validación de migraciones.

Los cambios más recientes deberán verificarse nuevamente en GitHub Actions, una vez publicados en el repositorio.

El flujo de trabajo se encuentra documentado en el archivo `CONTRIBUTE.md`.

## 15. Entregables

De acuerdo con lo solicitado en el trabajo final, el proyecto contempla los siguientes entregables:

- Repositorio del proyecto.
- Archivo README.md.
- Archivo CONTRIBUTE.md.
- Especificaciones, diseños y tareas en OpenSpec.
- Changes archivados una vez completados y verificados.
- Mockups de la aplicación.
- APIs funcionales.
- Pruebas unitarias.
- Bitácora de documentación.

## 16. Consideraciones finales

El desarrollo de este proyecto me permitió aplicar diferentes conceptos trabajados durante la materia, relacionando la teoría con la implementación de una aplicación.

Durante el proceso fueron surgiendo nuevas necesidades y situaciones que llevaron a revisar algunas decisiones iniciales, modificar las especificaciones y realizar ajustes en la arquitectura y en las funcionalidades.

El uso de OpenSpec permitió organizar estos cambios y mantener un seguimiento de las tareas realizadas y pendientes.

También fue importante incorporar pruebas automatizadas, ya que permitieron detectar errores y comprobar que las modificaciones realizadas no afectaran funcionalidades que ya estaban implementadas.

La plataforma se desarrolla de manera incremental, priorizando primero el funcionamiento del núcleo principal para luego incorporar recomendaciones, caché y funcionalidades relacionadas con la escalabilidad del sistema.