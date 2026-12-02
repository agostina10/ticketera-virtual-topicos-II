# Design

## Context

Esta change parte del catálogo dinámico y ventas confirmado por la Etapa I. Redis y Ollama no estarán instalados ni iniciados por esta fase.

## Goals / Non-Goals

**Goals:**
- Mantener un recomendador FastAPI separado.
- Consultar Catálogo y Ventas por HTTP.
- Aplicar caché Redis opcional con degradación segura.
- Integrar Ollama con Tool Calling y fallback convencional.

**Non-Goals:**
- Acceso directo del recomendador a bases ajenas.
- Uso de Redis como disponibilidad de compra.
- Compras o modificaciones realizadas por el chatbot.
- Instalación automática de Docker, Redis u Ollama.
- Funcionalidades de la Etapa III.

## Decisions

- Crear un microservicio FastAPI independiente con clientes HTTP hacia Gateway interno, Catálogo o Ventas según el límite autorizado.
- Normalizar parámetros y construir claves Redis versionadas con TTL corto.
- Separar datos recomendables de confirmación de disponibilidad: una recomendación puede cachearse, pero Ventas debe confirmar antes de la compra.
- Redis fallará hacia cálculo convencional sin bloquear la recomendación.
- Ollama será opcional y se probará únicamente con modelos compatibles con Tool Calling.
- Las herramientas del chatbot delegarán consultas existentes y validarán enlaces e identificadores.
- El contexto conservará parámetros recientes con una ventana corta y sin datos sensibles.

## Risks / Trade-offs

- Redis obsoleto → TTL breve e invalidación por eventos publicados o cambios de inventario.
- Ollama no soporta Tool Calling → fallback convencional y prueba de disponibilidad.
- Modelo inventa resultados → restringir el prompt y exigir respuestas basadas exclusivamente en tool results.
- APIs lentas → timeout explícito y respuestas 504 o 503.
- Dependencias locales → Redis y Ollama permanecen no instalados; documentar comandos manuales posteriores.

## Migration Plan

No requiere migración de bases. Se agregará una aplicación separada y rutas de Gateway. Cualquier esquema futuro se preparará en migraciones sin ejecución automática.

## Open Questions

- Ninguna decisión pendiente requiere bloquear la especificación.
