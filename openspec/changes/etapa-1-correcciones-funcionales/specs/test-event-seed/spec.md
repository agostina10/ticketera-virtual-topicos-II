# Spec Delta

## Purpose

Proporcionar eventos ficticios seguros y reproducibles para validar el catálogo y las compras sin eliminar datos existentes.

## ADDED Requirements

### Requirement: Carga idempotente de eventos de prueba
El sistema MUST conservar los 15 eventos de demostración existentes e incorporar los 20 afiches nuevos sin duplicar ni eliminar eventos, compras o inventario.

#### Scenario: Primera carga
- **GIVEN** las bases están disponibles y el seed aún no fue aplicado
- **WHEN** se ejecuta el mecanismo de carga
- **THEN** crea únicamente los registros de demostración faltantes y prepara su inventario

#### Scenario: Segunda carga
- **GIVEN** los eventos de prueba ya existen
- **WHEN** se ejecuta nuevamente el mecanismo
- **THEN** conserva los registros existentes sin duplicarlos ni eliminarlos

#### Scenario: Evento con compras o inventario previo
- **GIVEN** un evento de demostración existente tiene compras o inventario persistido
- **WHEN** vuelve a ejecutarse el seed
- **THEN** conserva el identificador, las compras, el estado de disponibilidad y la modalidad, y no elimina ni renombra asientos existentes

### Requirement: Cobertura geográfica y de categorías
Los 35 eventos de demostración MUST conservar los 15 eventos previos e incluir los 20 eventos nuevos con ciudad, categoría y fecha exactas del afiche asociado.

#### Scenario: Datos creados
- **GIVEN** el seed fue aplicado
- **WHEN** se cotejan Catálogo y los archivos PNG
- **THEN** los 20 eventos nuevos tienen estos datos y los 15 eventos anteriores se conservan:

| Archivo PNG | Evento | Ciudad | Categoría del afiche | Fecha | Precio base ARS | Modalidad |
|---|---|---|---|---|---:|---|
| `ritmos-de-buenos-aires.png` | Ritmos de Buenos Aires | CABA | Música en vivo | 2027-03-20 | 390 | Numerada |
| `jazz-en-la-ciudad.png` | Jazz en la ciudad | CABA | Jazz | 2027-03-27 | 350 | Numerada |
| `rock-urbano.png` | Rock urbano | CABA | Rock | 2027-04-03 | 450 | Numerada |
| `festival-de-las-luces.png` | Festival de las luces | CABA | Festivales | 2027-04-10 | 480 | General |
| `entre-acordes.png` | Entre acordes | La Plata | Música en vivo | 2027-04-17 | 320 | Numerada |
| `noches-de-jazz.png` | Noches de jazz | La Plata | Jazz | 2027-04-24 | 280 | Numerada |
| `rock-bajo-el-cielo.png` | Rock bajo el cielo | La Plata | Rock | 2027-05-01 | 420 | General |
| `festival-de-primavera.png` | Festival de primavera | La Plata | Festivales | 2027-05-08 | 350 | Numerada |
| `melodias-serranas.png` | Melodías serranas | Córdoba | Música en vivo | 2027-05-15 | 300 | Numerada |
| `jazz-entre-montanas.png` | Jazz entre montañas | Córdoba | Jazz | 2027-05-22 | 380 | Numerada |
| `ecos-del-rock.png` | Ecos del rock | Córdoba | Rock | 2027-05-29 | 450 | General |
| `festival-de-las-sierras.png` | Festival de las sierras | Córdoba | Festivales | 2027-06-05 | 490 | Numerada |
| `canciones-frente-al-mar.png` | Canciones frente al mar | Mar del Plata | Música en vivo | 2027-06-12 | 350 | Numerada |
| `jazz-al-atardecer.png` | Jazz al atardecer | Mar del Plata | Jazz | 2027-06-19 | 320 | Numerada |
| `rock-en-la-costa.png` | Rock en la costa | Mar del Plata | Rock | 2027-06-26 | 430 | Numerada |
| `festival-del-mar.png` | Festival del mar | Mar del Plata | Festivales | 2027-07-03 | 500 | General |
| `una-noche-de-canciones.png` | Una noche de canciones | Villa Carlos Paz | Música en vivo | 2027-07-10 | 250 | Numerada |
| `jazz-junto-al-lago.png` | Jazz junto al lago | Villa Carlos Paz | Jazz | 2027-07-17 | 290 | General |
| `guitarras-en-vivo.png` | Guitarras en vivo | Villa Carlos Paz | Rock | 2027-07-24 | 400 | Numerada |
| `festival-de-verano.png` | Festival de verano | Villa Carlos Paz | Festivales | 2027-07-31 | 450 | Numerada |

#### Scenario: Lugar y horario de demostración
- **GIVEN** un evento nuevo tiene nombre, ciudad y fecha tomados de su afiche
- **WHEN** se prepara para publicación
- **THEN** se asignan un lugar y un horario local de demostración coherentes y el afiche se muestra completo, sin recorte ni deformación

### Requirement: Precios ficticios válidos
Cada evento del seed MUST tener un precio base en pesos argentinos entre ARS 150 y ARS 500; en eventos numerados, el precio cobrado corresponde al de su fila.

#### Scenario: Validación de precios
- **GIVEN** existen eventos cargados por el seed
- **WHEN** se valida su información
- **THEN** todos los precios están dentro del rango permitido

#### Scenario: Precio por fila para eventos numerados
- **GIVEN** un evento usa la distribución numerada de demostración
- **WHEN** se consulta el inventario o se compra una butaca
- **THEN** prevalecen los precios persistidos de ARS 500 para A1-A8, ARS 390 para B1-B8 y ARS 150 para C1-C8 sobre el precio base del evento

#### Scenario: Modalidades de acceso general
- **GIVEN** se prepara el inventario de los eventos nuevos
- **WHEN** se procesa el seed
- **THEN** Festival de las luces, Rock bajo el cielo, Ecos del rock, Festival del mar y Jazz junto al lago reciben acceso general, y los otros 15 reciben ubicación numerada

#### Scenario: Seed solo en entorno autorizado
- **GIVEN** el seed se ejecuta durante las pruebas de esta change
- **WHEN** se comprueba su configuración de base de datos
- **THEN** apunta a la base aislada correspondiente y no modifica bases actuales sin autorización expresa

### Requirement: Limpieza autorizada de registros de prueba
El sistema MUST preservar los 35 eventos de demostración previstos y las compras existentes durante la limpieza de registros de prueba.

#### Scenario: Limpieza controlada
- **GIVEN** se identifican IDs de prueba ajenos al seed y se cuenta con respaldos y autorización expresa
- **WHEN** se verifica ausencia de compras y se coordina la eliminación
- **THEN** se eliminan solo los IDs autorizados y su inventario sin referencias huérfanas

#### Scenario: Registro protegido
- **GIVEN** un evento tiene compras o pertenece al seed previsto
- **WHEN** se intenta incluirlo en la limpieza
- **THEN** se conserva sin cambios
