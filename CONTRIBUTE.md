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

## 4. Integración continua (CI)

Se utilizará GitHub Actions para automatizar la ejecución de las pruebas.

El flujo de integración continua se ejecutará ante cambios enviados al repositorio y Pull Requests hacia la rama principal.

El objetivo será detectar errores antes de integrar nuevas funcionalidades.

## 5. Documentación

La documentación del proyecto se mantendrá actualizada durante el desarrollo.

Se utilizará OpenSpec para registrar las especificaciones, diseños, tareas y cambios archivados.

También se mantendrá una bitácora de documentación para registrar las decisiones y los avances del proyecto.