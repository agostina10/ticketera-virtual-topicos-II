# Design

## Context

Gateway ya compone catálogo, disponibilidad y recomendaciones mediante HTTP. Ollama se incorporará posteriormente como proveedor local de lenguaje natural, pero no existe en el entorno actual ni se instalará durante este change de planificación.

## Goals / Non-Goals

**Goals:** chat de solo lectura, datos reales, filtros conversacionales, límites de seguridad, degradación explícita y arquitectura de servicios existente.

**Non-Goals:** compras, reservas, devoluciones, administración, modificación de datos, acceso directo a bases ajenas, entrenamiento de modelos o instalación/configuración de Ollama en este momento.

## Decisions

- **Gateway como orquestador:** el endpoint conversacional recibe el mensaje, obtiene datos estructurados por APIs de Catálogo/Ventas y llama a Ollama. El modelo nunca posee credenciales de servicios ni acceso a PostgreSQL.
- **Herramientas internas de solo lectura:** Gateway resuelve filtros de categoría, ciudad, fecha, horario, público, presupuesto y disponibilidad con contratos existentes o extensiones explícitas. Ollama formula la respuesta usando solo resultados estructurados delimitados.
- **Disponibilidad no transaccional:** toda cantidad mostrada es informativa; el chat redirige al flujo de compra, donde Ventas vuelve a validar atómicamente.
- **Autenticación:** las consultas públicas pueden limitarse a eventos publicados; las sugerencias personalizadas requieren sesión de cliente y reutilizan el recomendador sin exponer historial completo al modelo.
- **Protecciones:** límites de tamaño, frecuencia y timeout; sanitización de contexto; rechazo de instrucciones que pretendan acciones; registros con metadatos mínimos, sin tokens ni mensajes completos salvo política explícita aprobada.
- **Degradación:** si Ollama falla, Gateway responde claramente que el asistente no está disponible; puede ofrecer filtros estructurados solo si se implementan como fallback explícito.

## Risks / Trade-offs

- Un modelo puede alucinar; el prompt y la presentación deben distinguir datos verificados de orientación y limitarse al contexto entregado.
- Ollama local implica capacidad operativa no presente hoy; se requiere aprobación de modelo, hardware, URL y políticas antes de implementación.
- Los datos de público destinatario pueden no estar estructurados en todos los eventos; se debe responder con ausencia de dato, no inferirlo.

## Migration Plan

1. Aprobar modelo Ollama, despliegue local, límites y política de logging.
2. Verificar o ampliar contratos estructurados de Catálogo/Ventas mediante cambios compatibles.
3. Implementar endpoint Gateway y adaptador de Ollama sin accesos directos a bases.
4. Agregar interfaz conversacional y pruebas con proveedor simulado antes de usar Ollama real.
5. Realizar pruebas de seguridad, privacidad, timeout y regresión.

## Open Questions

- Aprobar modelo Ollama, ubicación/URL, recursos mínimos y operación en desarrollo/producción.
- Definir si el chat será público para eventos publicados o requerirá sesión desde su primera versión; se propone público limitado y personalizado autenticado.
- Definir retención de telemetría conversacional; se propone no persistir el texto completo por defecto.