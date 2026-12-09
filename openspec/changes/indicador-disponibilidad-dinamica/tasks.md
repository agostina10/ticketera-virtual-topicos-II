# Tasks

## 1. Contrato e inventario de Ventas

- [x] 1.1 Implementar la agregación batch de asientos y zonas vendibles por evento en `backend/ventas/database.py`; verificar con pruebas de inventario numerado, general, multizona, mixto, agotado y sin precio vendible.
- [x] 1.2 Extender `GET /eventos/disponibilidad` en `backend/ventas/main.py` para devolver `entradas_disponibles` y mantener `disponibilidad` derivada de la cantidad; verificar la compatibilidad de la respuesta en `backend/tests/test_ventas_service.py`.

## 2. Composición y caché del Gateway

- [x] 2.1 Actualizar la composición de catálogo en `backend/gateway/main.py` para validar y propagar cantidades de Ventas sin inventarlas; verificar propagación y fallo explícito en `backend/tests/test_gateway_eventos_proxy.py`.
- [x] 2.2 Actualizar `backend/gateway/recommendations.py` para revalidar cantidades de Ventas en recomposición y aciertos de caché, sobrescribir valores obsoletos y filtrar agotados; verificarlo en las pruebas de recomendaciones y caché existentes.
- [x] 2.3 Adaptar los endpoints de recomendaciones de Gateway al contrato cuantitativo y verificar propagación, cache-hit, agotamiento y cambios posteriores a compra en `backend/tests/test_gateway_recommendations*.py` y `backend/tests/test_recommendation_cache.py`.

## 3. Indicador compartido del frontend

- [x] 3.1 Actualizar el renderer compartido `tarjetaEvento(...)` en `mockups/index.html` para renderizar el badge solo para cantidades enteras no negativas; verificar manualmente o con la prueba frontend disponible los textos para `>5`, `2..5`, `1`, `0` y cantidad desconocida.
- [x] 3.2 Agregar en `mockups/styles.css` las clases de estado verde, advertencia y agotado sin alterar la estructura de las tarjetas; verificar visualmente que catálogo y recomendaciones comparten los estilos.

## 4. Verificación integrada

- [x] 4.1 Ejecutar las suites focalizadas de Ventas, Gateway, recomendaciones y caché contra las bases de prueba configuradas, y corregir regresiones detectadas.
- [x] 4.2 Ejecutar la regresión completa aplicable, `openspec validate indicador-disponibilidad-dinamica --strict` y `git diff --check`; verificar que no haya cambios de esquema, dependencias, commits ni archivos fuera del alcance.

## Workflow follow-up

- Revisar el change y archivar `indicador-disponibilidad-dinamica` después de completar todas las tareas y cumplir los requisitos de revisión del proyecto.