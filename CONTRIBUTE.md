# Guía de contribución – Ticketera Virtual

## 1. Metodología de desarrollo

El proyecto se desarrollará mediante un enfoque incremental, utilizando OpenSpec para gestionar los cambios a partir de especificaciones.

Cada etapa del trabajo práctico se gestionará como un change, siguiendo el flujo:

Proposal → Specs → Design → Tasks → Implement → Archive.

## 2. Control de versiones

Se utilizará Git para el control de versiones y GitHub como repositorio remoto.

La rama `main` contendrá las versiones integradas del proyecto.

Para desarrollar nuevas funcionalidades se utilizarán ramas independientes (*feature branches*).

El procedimiento será:

1. Crear una rama a partir de `main`.
2. Realizar los cambios correspondientes.
3. Ejecutar las pruebas.
4. Registrar los cambios mediante commits.
5. Crear un Pull Request en GitHub.
6. Revisar los cambios e integrarlos a `main`.

## 3. Pruebas

Se implementarán pruebas unitarias para verificar el funcionamiento de los componentes del sistema.

Se utilizará `pytest` como herramienta de pruebas para Python.

Las pruebas contemplarán las funcionalidades desarrolladas en cada etapa, especialmente las reglas de negocio relacionadas con la compra de entradas y la prevención de ventas duplicadas.

Antes de abrir un Pull Request:

1. Revisar la especificación y las tareas del change OpenSpec relacionado.
2. Ejecutar las pruebas focalizadas del cambio y, cuando corresponda, la suite completa desde `backend`.
3. Ejecutar pruebas que escriben en PostgreSQL únicamente contra bases de prueba aisladas; algunas dejan filas sintéticas persistentes. No apuntarlas a las bases utilizadas por la aplicación.
4. Informar el comando y los resultados, distinguiendo pruebas PostgreSQL de SQLite en memoria y de dobles.

La configuración local, los comandos de pruebas, la ejecución de los servicios y el estado de las verificaciones PostgreSQL están detallados en [README.md](./README.md) y en el reporte [baseline.md](./openspec/changes/migracion-postgresql-servicios-core/baseline.md).

No ejecutar `alembic upgrade`, importadores con `--apply` ni operaciones de escritura sobre bases compartidas o existentes como parte de una prueba rutinaria. Verificar primero el destino; las migraciones limpias locales requieren bases temporales aisladas provisionadas para ese fin. GitHub Actions provisiona sus propias bases efímeras.

## 4. Integración continua (CI)

GitHub Actions ejecuta automáticamente la suite del backend mediante `.github/workflows/backend.yml` en cada push y Pull Request.

Cada job crea un PostgreSQL efímero, provisiona bases vacías independientes para Core, Gateway, Catálogo y Ventas, e instala las dependencias de `backend/requirements.txt`. Después ejecuta `upgrade head` con las cuatro configuraciones Alembic y corre `pytest` en Core. El resultado exitoso del job es la evidencia requerida para marcar verificadas las migraciones desde bases vacías. No reutiliza ni altera bases locales o compartidas.

Antes de abrir un Pull Request, revisar el resultado del job y resolver fallos de pruebas o de migración.

## 5. Documentación

La documentación del proyecto se mantendrá actualizada durante el desarrollo.

Se utilizará OpenSpec para registrar las especificaciones, diseños, tareas y cambios archivados.

También se mantendrá una bitácora de documentación para registrar las decisiones y los avances del proyecto.

Al actualizar un change:

- Conservar la trazabilidad entre propuesta, especificaciones, diseño y tareas; registrar las decisiones nuevas sin borrar el contexto anterior.
- Reutilizar migraciones y configuraciones existentes; no repetir una operación de datos ya ejecutada.
- En Etapa I no importar historia desde SQLite o `ticketera_db`, ni ejecutar los importadores existentes ni un cutover histórico. Conservar los respaldos y las bases PostgreSQL actuales.
- Marcar una tarea como completada solamente después de verificar la evidencia correspondiente. Documentar explícitamente los bloqueos y dejar la tarea pendiente cuando falte la verificación.
- No incluir contraseñas, tokens, datos personales ni valores reales en `.env.example`, documentación, capturas o registros.
- No archivar un change ni realizar commits o pushes hasta que el responsable lo solicite.