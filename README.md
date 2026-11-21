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