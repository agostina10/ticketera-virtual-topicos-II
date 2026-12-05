# Guía de contribución – Ticketera Virtual

## 1. Metodología de desarrollo

Para el desarrollo de este proyecto decidí trabajar de manera incremental, dividiendo el trabajo en diferentes etapas.

Utilicé OpenSpec como herramienta para organizar los requerimientos, definir las funcionalidades y llevar un seguimiento de las tareas realizadas y pendientes.

Cada etapa del proyecto se gestiona como un change, siguiendo el siguiente flujo:

**Proposal → Specs → Design → Tasks → Implement → Archive.**

- **Proposal:** se define qué se quiere realizar y cuál es el objetivo del cambio.
- **Specs:** se especifican los requerimientos y el comportamiento esperado del sistema.
- **Design:** se toman las decisiones relacionadas con el diseño y la implementación.
- **Tasks:** se organizan las tareas necesarias para realizar el cambio.
- **Implement:** se lleva a cabo el desarrollo de las funcionalidades.
- **Archive:** una vez finalizado y verificado el cambio, se archiva.

Durante el desarrollo también utilicé GitHub Copilot como herramienta de asistencia para la implementación del código, tomando como referencia las especificaciones y las tareas definidas en OpenSpec.

A medida que fueron surgiendo nuevas necesidades, se actualizaron las especificaciones y se incorporaron nuevas tareas.

## 2. Control de versiones

Para el control de versiones utilicé Git y GitHub.

Git permite llevar un registro de los cambios realizados en el código, mientras que GitHub permite almacenar el proyecto en un repositorio remoto.

La rama `main` está destinada a contener las versiones integradas del proyecto.

Para desarrollar las funcionalidades se utilizan ramas independientes, conocidas como feature branches. Esto permite trabajar sobre diferentes cambios sin modificar directamente la rama principal.

El procedimiento de trabajo es el siguiente:

1. Crear una rama de desarrollo a partir de `main`.
2. Revisar las especificaciones y las tareas de OpenSpec.
3. Implementar las funcionalidades correspondientes.
4. Realizar las pruebas necesarias.
5. Corregir los errores encontrados.
6. Registrar los cambios mediante commits.
7. Subir los cambios al repositorio de GitHub.
8. Crear un Pull Request.
9. Revisar los resultados antes de integrar los cambios a la rama principal.

Para el desarrollo de la primera etapa se utilizó la rama:

`feature/etapa-1-core`

### Comandos de Git utilizados

| Comando | Función |
|---|---|
| `git status` | Consultar el estado de los archivos. |
| `git branch` | Consultar las ramas del proyecto. |
| `git diff` | Visualizar las modificaciones realizadas. |
| `git add -A` | Preparar los cambios para registrarlos. |
| `git commit -m "mensaje"` | Registrar los cambios realizados. |
| `git push` | Subir los cambios al repositorio remoto. |
| `git pull` | Obtener las actualizaciones del repositorio remoto. |

Los mensajes de los commits deben ser claros y representar los cambios realizados.

## 3. Pruebas del sistema

Durante el desarrollo se realizan pruebas para comprobar que las funcionalidades del sistema funcionen correctamente.

Para las pruebas automatizadas se utiliza pytest, una herramienta que permite ejecutar pruebas sobre el código desarrollado en Python.

También se realizan pruebas manuales utilizando Swagger y las pantallas de la ticketera.

Las pruebas se enfocan principalmente en:

- Registro e inicio de sesión.
- Autenticación y permisos de los usuarios.
- Creación y publicación de eventos.
- Compra de entradas numeradas y no numeradas.
- Disponibilidad de entradas.
- Prevención de la doble venta.
- Control de concurrencia.
- Idempotencia.
- Comunicación entre los microservicios.

Cada vez que se modifica una funcionalidad, se realizan las pruebas correspondientes para verificar que los cambios no afecten otras partes del sistema.

### Ejecución de las pruebas

Para ejecutar las pruebas automatizadas, desde la carpeta `backend`, se utiliza el siguiente comando:

```powershell
python -m pytest -q -rs
```

Los resultados permiten conocer la cantidad de pruebas aprobadas, fallidas y omitidas.

Si alguna prueba falla, se revisa el motivo del error, se realiza la corrección correspondiente y se vuelve a ejecutar.

### Bases de datos de pruebas

Para evitar que las pruebas modifiquen los datos utilizados por la aplicación, se decidió trabajar con bases de datos independientes.

Las bases de pruebas son:

- `ticketera_gateway_test`
- `ticketera_catalogo_test`
- `ticketera_ventas_test`

Durante el desarrollo se detectó que algunas pruebas habían generado registros en las bases principales. Para solucionar este problema se realizaron respaldos, se eliminaron los datos de prueba identificados y se incorporó una configuración específica para las pruebas.

El archivo `tests/conftest.py` permite cargar y validar las conexiones definidas en `.env.test` antes de ejecutar pytest.

De esta manera, se busca mantener separados los datos de funcionamiento de la ticketera y los datos utilizados durante las pruebas.

No se deben ejecutar pruebas que modifiquen información sobre las bases principales de la aplicación.

Antes de realizar migraciones o modificaciones importantes en las bases de datos, se debe verificar la conexión y realizar un respaldo cuando corresponda.

## 4. Integración continua (CI)

Para la integración continua se utiliza GitHub Actions.

Esta herramienta permite automatizar la ejecución de las pruebas cuando se realizan cambios en el repositorio.

La configuración se encuentra en el archivo:

`.github/workflows/backend.yml`

El proceso está preparado para:

1. Configurar el entorno de trabajo.
2. Instalar las dependencias del proyecto.
3. Crear bases de datos PostgreSQL temporales.
4. Ejecutar las migraciones correspondientes.
5. Ejecutar las pruebas automatizadas.
6. Informar los resultados obtenidos.

Las bases de datos utilizadas por GitHub Actions son independientes de las bases locales y se descartan cuando finaliza la ejecución.

Si alguna prueba o migración falla, se debe revisar el error y realizar las correcciones necesarias antes de integrar los cambios a la rama principal.

## 5. Documentación del proyecto

La documentación se mantiene actualizada a medida que avanza el desarrollo.

Para esto se utilizan diferentes archivos y herramientas:

- **README.md:** contiene la descripción general del proyecto, las funcionalidades, las tecnologías utilizadas y los pasos para ejecutar la aplicación.
- **CONTRIBUTE.md:** explica la metodología y el flujo de trabajo utilizado durante el desarrollo.
- **OpenSpec:** permite documentar los requerimientos, las decisiones de diseño y las tareas.
- **Bitácora:** permite registrar los avances, las decisiones tomadas, los problemas encontrados y las soluciones implementadas.
- **Swagger:** permite consultar y probar los endpoints de las APIs.

Cuando se incorpora una nueva funcionalidad o se modifica una existente, también se debe revisar y actualizar la documentación correspondiente.

Las tareas de OpenSpec se marcan como completadas solamente después de comprobar que fueron implementadas y verificadas.

Si una tarea no puede finalizarse, se deja pendiente y se registra el motivo.

Una vez completado y verificado un change, se procede a su archivo en OpenSpec.

## 6. Buenas prácticas de desarrollo

Durante el desarrollo del proyecto se tienen en cuenta las siguientes prácticas:

- Mantener el código organizado.
- Separar las responsabilidades de cada microservicio.
- Utilizar nombres claros para los archivos, funciones y variables.
- Revisar las especificaciones antes de implementar cambios.
- Realizar pruebas antes de dar por finalizada una funcionalidad.
- Mantener actualizada la documentación.
- Realizar respaldos antes de modificar información importante.
- No subir contraseñas, tokens ni claves privadas al repositorio.
- No compartir los archivos `.env` con las credenciales reales.
- Utilizar bases de datos independientes para las pruebas.
- No ejecutar importaciones de datos históricos que estén fuera del alcance definido para la Etapa I.
- No eliminar información sin verificar previamente sus relaciones con otros datos del sistema.

## 7. Flujo de trabajo general

El flujo de trabajo utilizado durante el desarrollo de la Ticketera Virtual se puede resumir de la siguiente manera:

**Analizar el requerimiento → Actualizar OpenSpec → Implementar → Realizar pruebas → Corregir errores → Documentar → Registrar los cambios en Git → Subir a GitHub.**

Este procedimiento permite llevar un seguimiento del proyecto, mantener un orden durante el desarrollo y verificar que las funcionalidades implementadas coincidan con los requerimientos.

Aunque el trabajo se realiza de manera individual, decidí utilizar esta metodología para mantener una organización similar a la que se utiliza en proyectos de desarrollo de software donde participan diferentes integrantes de un equipo.