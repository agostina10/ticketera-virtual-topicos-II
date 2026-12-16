# Tasks

## 1. Sistema de recomendaciones

- [x] 1.1 Definir los requisitos del sistema de
  recomendaciones y caché en memoria.

- [x] 1.2 Implementar las funciones para obtener
  las preferencias del cliente según las categorías
  y ciudades de los eventos comprados.

- [x] 1.3 Implementar la comunicación mediante HTTP
  entre Gateway, Catálogo y Ventas.

- [x] 1.4 Excluir eventos comprados con entradas
  activas, no publicados, agotados, eliminados
  o cuya fecha ya pasó.

- [x] 1.5 No generar recomendaciones para clientes
  sin compras activas que permitan conocer
  sus preferencias.

- [x] 1.6 Recomendar solamente eventos de las
  categorías compradas anteriormente por el cliente.

## 2. Caché en memoria

- [x] 2.1 Implementar la caché en memoria utilizando
  Python, con capacidad máxima, TTL y control
  de concurrencia.

- [x] 2.2 Implementar las claves de caché para
  identificar el catálogo y las recomendaciones
  de cada cliente, sin guardar datos sensibles.

- [x] 2.3 Guardar el catálogo en caché durante
  120 segundos.

- [x] 2.4 Guardar las recomendaciones de cada
  cliente en caché durante 60 segundos.

- [x] 2.5 Volver a generar las recomendaciones
  cuando la información de la caché haya vencido
  o no sea válida.

- [x] 2.6 Invalidar la caché del cliente después
  de una compra confirmada.

- [x] 2.7 Invalidar la caché del catálogo y las
  recomendaciones al publicar, modificar o
  eliminar eventos mediante el Gateway.

- [x] 2.8 Registrar los accesos, vencimientos,
  invalidaciones y tiempos de cálculo de la caché.

- [x] 2.9 Invalidar la caché del cliente cuando
  se aprueba una devolución.

## 3. API e interfaz de usuario

- [x] 3.1 Implementar la ruta GET /recomendaciones/mias
  para clientes autenticados.

- [x] 3.2 Verificar la disponibilidad de entradas,
  manteniendo la validación definitiva de las
  compras en Ventas.

- [x] 3.3 Incorporar la sección Recomendados para vos,
  manteniendo las tarjetas, imágenes, enlaces
  y estética del catálogo.

- [x] 3.4 Ocultar la sección de recomendaciones
  cuando no existan eventos para recomendar.

- [x] 3.5 Mantener el funcionamiento del catálogo
  independientemente de las recomendaciones.

## 4. Pruebas y validación

- [x] 4.1 Incorporar pruebas unitarias del sistema
  de recomendaciones.

- [x] 4.2 Incorporar pruebas de integración entre
  Gateway, Catálogo y Ventas.

- [x] 4.3 Utilizar solamente las compras activas
  para obtener las preferencias del cliente.

- [x] 4.4 Verificar que los clientes nuevos no
  reciban recomendaciones.

- [x] 4.5 Verificar que se recomienden solamente
  eventos de las categorías compradas anteriormente.

- [x] 4.6 Verificar que no se recomienden eventos
  comprados, agotados o cuya fecha ya pasó.

- [x] 4.7 Verificar el comportamiento de las
  recomendaciones después de una devolución
  total, parcial, pendiente o rechazada.

- [x] 4.8 Verificar el funcionamiento de la caché,
  sus tiempos de duración e invalidaciones.

- [x] 4.9 Verificar que la sección de recomendaciones
  se oculte cuando no existan resultados.

- [x] 4.10 Actualizar las pruebas automatizadas
  según las nuevas reglas de recomendaciones.

- [x] 4.11 Ejecutar las pruebas automatizadas.

- [x] 4.12 Ejecutar las pruebas de regresión para
  verificar que las funcionalidades anteriores
  continúen funcionando correctamente.

- [x] 4.13 Actualizar la documentación del proyecto.

- [x] 4.14 Validar OpenSpec.

## Workflow follow-up

- No instalar dependencias adicionales sin autorización.

- No modificar las bases de datos reales durante
  las pruebas.

- Realizar las pruebas en entornos aislados.

- Mantener las funcionalidades de la Etapa I.

- Documentar las demás funcionalidades en sus
  respectivos changes de OpenSpec.

- Archivar el change una vez completadas y
  verificadas todas las tareas.
