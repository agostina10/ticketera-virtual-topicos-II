# Tasks

## 1. Política de roles y Gateway

- [x] 1.1 Centralizar la detección de dominios institucionales y la validación correo–rol, incluyendo la excepción de degradación a `cliente`; verificar con pruebas unitarias/API focalizadas de combinaciones válidas e inválidas.
- [x] 1.2 Restringir `POST /usuarios` a clientes no institucionales y rechazar correos institucionales antes de persistir; verificar `201`, `403`, rol ignorado, correo duplicado y ausencia de registros parciales en la suite Gateway aislada.
- [x] 1.3 Validar `POST /administrador/usuarios` y `PATCH /administrador/usuarios/{id}/rol` con la política centralizada, preservando JWT, `401`/`403`, auto-cambio y último administrador; verificar con pruebas Gateway aisladas.

## 2. Interfaces y documentación

- [x] 2.1 Actualizar `mockups/acceso.html` para informar el alta administrativa de correos institucionales y no anunciar privilegios automáticos; verificar que el formulario conserve sus mensajes de backend y envío de registro.
- [x] 2.2 Incorporar en `mockups/usuarios.html` el formulario administrativo de alta y ayuda visual dominio–rol, manteniendo los estilos y el listado/cambio de roles existentes; verificar sintaxis y presencia de las rutas administrativas usadas.
- [x] 2.3 Actualizar `docs/ETAPA1_API_FRONTEND.md` y `README.md` con el flujo público y administrativo vigente; verificar que describan `403`, `422`, compatibilidad de usuarios existentes y ausencia de migración.

## 3. Verificación focalizada

- [x] 3.1 Ejecutar únicamente las pruebas automatizadas focalizadas de Gateway con la base efímera aislada, `openspec validate restringir-registro-roles-privilegiados --strict --type change` y `git diff --check`; registrar resultados sin ejecutar regresión completa, pruebas manuales o de estrés.

## Workflow follow-up

- No archivar el change, realizar commit ni push hasta recibir autorización explícita.