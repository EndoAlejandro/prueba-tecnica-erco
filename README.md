# Facturación de energía (Python + PostgreSQL)

API para calcular y analizar la facturación de energía de clientes que consumen e inyectan energía a la red. Calcula los cuatro conceptos de la factura de un mes (EA, EC, EE1 y EE2) a partir de las mediciones horarias guardadas en PostgreSQL, y da estadísticas de consumo por cliente y de carga del sistema.

Es la solución a la prueba técnica para Desarrollador Backend Middle (Python/PostgreSQL). El enunciado completo está en [docs/enunciado.md](docs/enunciado.md).

## Índice

1. [Requerimientos y entregables](#requerimientos-y-entregables)
2. [Tecnologías](#tecnologías)
3. [Inicio rápido con Docker](#inicio-rápido-con-docker)
4. [Instalación local](#instalación-local)
5. [API](#api)
6. [Errores](#errores)
7. [Convenciones](#convenciones)
8. [Estructura del proyecto](#estructura-del-proyecto)
9. [Tests](#tests)
10. [Decisiones de diseño](#decisiones-de-diseño)
11. [Mejoras futuras](#mejoras-futuras)

## Requerimientos y entregables

Resumen del [enunciado](docs/enunciado.md) y dónde se cumple cada punto:

| Requerimiento | Dónde |
|---|---|
| Esquema de base de datos en PostgreSQL | [db/schema.sql](db/schema.sql) |
| Cálculo de EA, EC, EE1 y EE2 de un mes con datos de PostgreSQL | `app/domain/calculations.py` y `app/repositories/billing_repository.py` |
| `POST /calculate-invoice` | [Factura completa](#post-calculate-invoice) |
| `GET /client-statistics/{service_id}` | [Estadísticas de un servicio](#get-client-statisticsservice_id) |
| `GET /system-load` | [Carga del sistema](#get-system-load) |
| Endpoint para calcular cada concepto por separado | [Un solo concepto](#post-calculate-conceptconcept) |

| Entregable | Dónde |
|---|---|
| Código fuente en un repositorio Git | Este repositorio |
| Archivo SQL con el esquema | [db/schema.sql](db/schema.sql) |
| Documentación de la API | Sección [API](#api) y Swagger en `/docs` |
| Instrucciones para configurar y ejecutar | [Inicio rápido](#inicio-rápido-con-docker) e [instalación local](#instalación-local) |
| Decisiones de diseño y mejoras futuras | [Decisiones](#decisiones-de-diseño) y [mejoras](#mejoras-futuras) |

## Tecnologías

- Python 3.13
- FastAPI y Uvicorn
- PostgreSQL 16
- psycopg 3 con pool de conexiones (`psycopg-pool`), sin ORM
- Pydantic y pydantic-settings
- pytest y ruff
- Docker Compose

## Inicio rápido con Docker

Solo necesita Docker. Levanta la base de datos y la API en contenedores.

1. Crear el archivo `.env` a partir del ejemplo y cambiar la contraseña:

   ```bash
   cp .env.example .env              # Linux / macOS
   Copy-Item .env.example .env       # Windows PowerShell
   ```

2. Construir y levantar los contenedores. La base de datos crea las tablas de `db/schema.sql` la primera vez que arranca:

   ```bash
   docker compose up -d --build
   ```

3. Cargar los datos de `data/`:

   ```bash
   docker compose exec api python -m scripts.load_data
   ```

4. Abrir la documentación interactiva en <http://localhost:8000/docs>.

El esquema solo se ejecuta cuando se crea el volumen de la base de datos. Para empezar de cero (por ejemplo, después de cambiar `db/schema.sql`), hay que borrar el volumen y volver a cargar los datos:

```bash
docker compose down -v
docker compose up -d --build
docker compose exec api python -m scripts.load_data
```

## Instalación local

Para correr la API y los tests fuera de Docker. La base de datos sigue en Docker.

1. Crear y activar un entorno virtual e instalar las dependencias de desarrollo:

   ```bash
   python -m venv .venv
   source .venv/bin/activate         # Linux / macOS
   .venv\Scripts\Activate.ps1        # Windows PowerShell
   pip install -r requirements-dev.txt
   ```

2. Crear el `.env` como en el inicio rápido. `POSTGRES_HOST=localhost` y `POSTGRES_PORT=5433` apuntan al puerto que el contenedor expone en la máquina.

3. Levantar solo la base de datos y cargar los datos:

   ```bash
   docker compose up -d db
   python -m scripts.load_data
   ```

4. Levantar la API:

   ```bash
   uvicorn app.main:app --reload
   ```

### Variables de entorno

| Variable | Descripción | Ejemplo |
|---|---|---|
| `POSTGRES_USER` | Usuario de la base de datos | `billing_erco` |
| `POSTGRES_PASSWORD` | Contraseña | `change_me` |
| `POSTGRES_DB` | Nombre de la base de datos | `billing` |
| `POSTGRES_PORT` | Puerto expuesto en la máquina | `5433` |
| `POSTGRES_HOST` | Host, solo para correr fuera de Docker | `localhost` |

Dentro de Docker, la API usa `POSTGRES_HOST=db` y el puerto interno `5432`. Eso ya está en `docker-compose.yml`.

## API

La documentación interactiva (Swagger) está en `/docs` y el esquema OpenAPI en `/openapi.json`. Todos los ejemplos usan los datos de septiembre de 2023.

Los ejemplos usan `curl`. En Windows PowerShell hay que escribir `curl.exe`, porque `curl` es un alias de `Invoke-WebRequest`. También se pueden probar todos desde `/docs`.

| Método | Ruta | Descripción |
|---|---|---|
| POST | `/calculate-invoice` | Factura completa de un servicio en un mes |
| POST | `/calculate-concept/{concept}` | Un solo concepto: `ea`, `ec`, `ee1` o `ee2` |
| GET | `/client-statistics/{service_id}` | Estadísticas de consumo e inyección de un servicio |
| GET | `/system-load` | Consumo de todos los servicios, hora por hora |
| GET | `/system-load/by-hour` | Consumo promedio del sistema por hora del día (0 a 23) |

### POST /calculate-invoice

Calcula los cuatro conceptos de la factura de un mes.

```bash
curl -X POST http://localhost:8000/calculate-invoice \
  -H "Content-Type: application/json" \
  -d '{"service_id": 2478, "year": 2023, "month": 9}'
```

| Campo | Tipo | Regla |
|---|---|---|
| `service_id` | entero | mayor que 0 |
| `year` | entero | entre 2000 y 2100 |
| `month` | entero | entre 1 y 12 |

```json
{
  "service_id": 2478,
  "year": 2023,
  "month": 9,
  "concepts": [
    {"name": "EA", "quantity": "562.97", "rate": "711.62000000", "value": "400620.71"},
    {"name": "EC", "quantity": "727.88", "rate": "23.94000000", "value": "17425.45"},
    {"name": "EE1", "quantity": "562.97", "rate": "-711.62000000", "value": "-400620.71"},
    {"name": "EE2", "quantity": "164.91", "rate": null, "value": "-174350.73"}
  ],
  "total": "-156925.28"
}
```

- `quantity` está en kWh y `rate` en $/kWh.
- EE1 y EE2 son negativos porque se le devuelven al cliente.
- El `rate` de EE2 es `null` porque cambia hora a hora (ver el endpoint por concepto).
- `total` es la suma de los cuatro valores sin redondear, redondeada al final.

### POST /calculate-concept/{concept}

Calcula un solo concepto. Recibe el mismo cuerpo que `/calculate-invoice`, y `concept` puede ser `ea`, `ec`, `ee1` o `ee2`. Solo consulta los datos que el concepto necesita: EE2 no usa la tarifa, y los otros conceptos no usan los precios de XM.

```bash
curl -X POST http://localhost:8000/calculate-concept/ee2 \
  -H "Content-Type: application/json" \
  -d '{"service_id": 2478, "year": 2023, "month": 9}'
```

Para EE2, la respuesta trae además `excess_hours`: las horas en las que la inyección acumulada superó el consumo del mes, con los kWh y el precio de XM de cada una. Para los otros conceptos, `excess_hours` es `null`.

```json
{
  "service_id": 2478,
  "year": 2023,
  "month": 9,
  "concept": {"name": "EE2", "quantity": "164.91", "rate": null, "value": "-174350.73"},
  "excess_hours": [
    {"timestamp": "2023-09-22T11:00:00", "quantity": "1.4800", "price": "1060.6209244287", "value": "-1569.72"},
    {"timestamp": "2023-09-22T12:00:00", "quantity": "5.8900", "price": "1061.0509244287", "value": "-6249.59"}
  ]
}
```

(La lista real tiene 205 horas; aquí se muestran las dos primeras.)

### GET /client-statistics/{service_id}

Estadísticas de consumo e inyección de un servicio: total, promedio por hora, máximo, mínimo y hora pico de cada medida, más el balance neto (consumo menos inyección).

Parámetros opcionales:

| Parámetro | Descripción |
|---|---|
| `start` | Primera hora incluida, sin zona horaria. Ej. `2023-09-01T00:00:00` o `2023-09-01` |
| `end` | Primera hora excluida, sin zona horaria |

```bash
curl http://localhost:8000/client-statistics/2478
```

```json
{
  "service_id": 2478,
  "first_hour": "2023-09-01T00:00:00",
  "last_hour": "2023-09-30T23:00:00",
  "hours": 720,
  "consumption": {
    "total": "562.97", "average": "0.78", "max": "7.1500", "min": "0.0000",
    "peak_hour": "2023-09-25T15:00:00"
  },
  "injection": {
    "total": "727.88", "average": "1.01", "max": "6.2600", "min": "0.0000",
    "peak_hour": "2023-09-16T14:00:00"
  },
  "net_balance": "-164.91"
}
```

Un `net_balance` negativo significa que el cliente inyectó más energía de la que consumió.

### GET /system-load

Consumo de todos los servicios sumados, hora por hora, y la hora con más carga. Acepta los mismos `start` y `end`. Si no hay datos en el rango, la lista sale vacía y `peak_hour` es `null`.

```bash
curl "http://localhost:8000/system-load?start=2023-09-12T15:00:00&end=2023-09-12T17:00:00"
```

```json
{
  "hours": [
    {"timestamp": "2023-09-12T15:00:00", "consumption": "65.6110", "services": 3},
    {"timestamp": "2023-09-12T16:00:00", "consumption": "77.9120", "services": 3}
  ],
  "peak_hour": {"timestamp": "2023-09-12T16:00:00", "consumption": "77.9120", "services": 3}
}
```

`services` es el número de servicios con datos en esa hora.

### GET /system-load/by-hour

Perfil de carga del sistema: para cada hora del día, el promedio del consumo total del sistema en todos los días del rango. Sirve para ver a qué hora suele haber más carga. Acepta los mismos `start` y `end`.

```bash
curl http://localhost:8000/system-load/by-hour
```

```json
{
  "hours": [
    {"hour": 0, "average_consumption": "49.33", "days": 30},
    {"hour": 1, "average_consumption": "47.96", "days": 30}
  ],
  "peak_hour": {"hour": 17, "average_consumption": "54.06", "days": 30}
}
```

(La lista real tiene las 24 horas.)

## Errores

Todos los errores responden con un JSON que tiene un campo `detail`.

| Código | Cuándo | Ejemplo de `detail` |
|---|---|---|
| 404 | El servicio no existe | `Service 9999 not found` |
| 404 | El servicio no tiene datos en ese mes o rango | `Service 2478 has no data for 2024-01` |
| 409 | No hay tarifa para el mercado, nivel de tensión y cdi del servicio | `No tariff for market 1, voltage level 1 and cdi 0` |
| 409 | Falta el precio de XM de una hora con excedente (EE2) | `Missing XM price for 2023-09-22 11:00:00` |
| 422 | Cuerpo o parámetros inválidos (mes 13, concepto desconocido, etc.) | Lista de errores de validación de FastAPI |
| 422 | `start` no es anterior a `end` | `start must be before end` |
| 422 | Una fecha trae zona horaria | `start must not include a time zone` |

Los 409 indican que faltan datos de referencia en la base de datos (tarifas o precios), no un error de la petición.

## Convenciones

- **Números como texto.** Los valores decimales se envían como string en el JSON (`"400620.71"`) para no perder precisión en el cliente.
- **Redondeo solo al final.** Los cálculos usan `Decimal` con toda la precisión. Las cantidades y los valores se redondean a 2 decimales (mitad hacia arriba) solo en la respuesta. El total de la factura se calcula con los valores sin redondear. Las tarifas y los precios se devuelven tal cual.
- **Signo.** EE1 y EE2 son negativos: son energía que se le reconoce al cliente.
- **Fechas sin zona horaria.** Las mediciones se guardan como `TIMESTAMP` sin zona, así que los filtros también van sin zona.
- **Rangos.** `start` se incluye y `end` no. Un mes va del día 1 a las 00:00 hasta el día 1 del mes siguiente, sin incluirlo.

## Estructura del proyecto

```
app/
  main.py              crea la app, el pool de conexiones y registra los routers
  config.py            configuración leída del .env
  db.py                conexión y dependencia get_db
  domain/              reglas de negocio puras, sin base de datos ni FastAPI
    models.py          dataclasses (Service, Tariff, Concept, Invoice, ...)
    calculations.py    cálculo de EA, EC, EE1 y EE2
    periods.py         rango de fechas de un mes
    exceptions.py      errores de negocio
  repositories/        consultas SQL
    billing_repository.py
    statistics_repository.py
  services/            casos de uso: piden datos al repositorio y aplican el dominio
    invoice_service.py
    statistics_service.py
  api/                 capa HTTP
    invoices.py        POST /calculate-invoice
    concepts.py        POST /calculate-concept/{concept}
    statistics.py      GET /client-statistics y /system-load
    schemas.py         modelos de entrada y salida
    errors.py          traducción de errores de negocio a códigos HTTP
db/schema.sql          esquema de la base de datos
scripts/load_data.py   carga de los CSV
data/                  datos de la prueba (CSV)
tests/
  unit/                sin base de datos
  integration/         contra la base de datos local
docs/                  enunciado y material entregado con la prueba
```

## Tests

Con el entorno local instalado:

```bash
pytest -v
ruff check .
ruff format --check .
```

- **Unitarios** (`tests/unit`, 14 tests): cálculos del dominio, rangos de meses y el servicio de facturación con un repositorio falso en memoria. No necesitan base de datos.
- **Integración** (`tests/integration`, 61 tests): repositorios, servicios y endpoints contra la base de datos local con los datos cargados. Comprueban los valores de la factura de los tres servicios, las horas de excedente de EE2 (con el ejemplo del enunciado y casos de borde) y todos los errores. Los tests que insertan datos de prueba lo hacen dentro de una transacción que se deshace al final.

Si la base de datos no está corriendo, los tests de integración se saltan (aparecen como `skipped`) en vez de fallar.

## Decisiones de diseño

### Arquitectura por capas

El código está separado en dominio, repositorios, servicios y API. El dominio no sabe nada de la base de datos ni de HTTP, así que los cálculos se pueden probar con datos en memoria. Los repositorios solo hacen consultas, los servicios coordinan y la API solo traduce entre HTTP y los servicios. Cambiar el framework web o la forma de guardar los datos no toca las reglas de negocio.

### SQL escrito a mano, sin ORM

Las consultas usan psycopg 3 directamente. La parte importante del proyecto está en SQL: agregaciones, una función ventana para EE2, `COPY` para la carga. Con SQL explícito se ve exactamente qué se ejecuta y se puede revisar con `EXPLAIN`. Todos los valores van como parámetros, nunca concatenados en el texto de la consulta. Las conexiones salen de un pool que se abre al arrancar la API y se cierra al apagarla.

Los endpoints son funciones normales (`def`), no `async`, porque psycopg se usa en modo síncrono. FastAPI las ejecuta en un pool de hilos, así que una consulta lenta no bloquea a las demás peticiones.

### NUMERIC y Decimal para energía y dinero

Los valores se guardan como `NUMERIC` en PostgreSQL y se manejan como `Decimal` en Python, no como `float`. Con `float`, operaciones como `0.1 + 0.2` no dan exacto, y en una factura esos errores se acumulan. Por la misma razón, el redondeo se hace una sola vez, al armar la respuesta.

### Esquema de la base de datos

- **`consumption` e `injection`** tienen como llave primaria `id_record`, que a la vez es llave foránea a `records`. Así cada hora tiene como máximo una medición de cada tipo, y la relación queda 1 a 1.
- **`records`** tiene `UNIQUE (id_service, record_timestamp)`: un servicio no puede tener dos registros de la misma hora. Ese índice también sirve para las consultas de un servicio en un rango de fechas.
- **`tariffs`** usa un id propio (`id_tariff`) como llave primaria. La combinación `(id_market, voltage_level, cdi)` es única con `NULLS NOT DISTINCT`, para que tampoco se repitan las tarifas de nivel 2 y 3, que tienen cdi vacío. Un `CHECK` obliga a que el cdi exista solo en el nivel 1.
- **`CHECK`** en los niveles de tensión (1, 2 o 3) y en las mediciones (no negativas), para que los datos inválidos se rechacen al insertar.

### Relaciones del diagrama que no son llaves foráneas

El diagrama del enunciado muestra dos relaciones más que en el esquema no se crearon como llaves foráneas.

**`services` → `tariffs` por `(id_market, cdi, voltage_level)`.** No se puede crear con los datos de la prueba. Las tarifas de nivel 2 y 3 tienen cdi vacío, porque ahí el cdi no importa, pero los servicios sí tienen cdi. Por ejemplo, el servicio 3222 es de nivel 2 con cdi 101, y no existe ninguna tarifa con cdi 101. Una llave foránea exigiría esa fila y el servicio no se podría guardar. En su lugar, la tarifa se busca con la regla del enunciado (el cdi solo se compara en el nivel 1, usando `IS NOT DISTINCT FROM` para que NULL coincida con NULL), y si no aparece, la API responde 409.

**`records` → `xm_data_hourly_per_agent` por `record_timestamp`.** Con los datos de la prueba sí se podría crear, porque todas las horas tienen precio. Pero obligaría a tener el precio de XM antes de poder guardar la medición de esa hora, y en la práctica las mediciones llegan primero y los precios se publican después. Se prefirió no perder mediciones: si al calcular EE2 falta el precio de una hora con excedente, la API responde 409 y dice cuál hora es.

### Cálculo de EE2 con una función ventana

Para EE2 hay que recorrer las horas del mes en orden, acumulando la inyección, y tomar lo que pasa del consumo total. Eso se hace en PostgreSQL con `sum(value) OVER (ORDER BY record_timestamp)`, que da el acumulado hasta cada hora sin traer las 720 horas del mes a Python. La base de datos devuelve solo las horas con excedente, y el precio de XM se busca solo para esas horas. En la hora en la que se cruza el consumo, cuenta únicamente la parte que sobra (en el ejemplo del enunciado, 5 kWh en la hora 7).

### Índice por hora en `records`

`/system-load` y `/system-load/by-hour` filtran solo por fecha, sin servicio. El índice único `(id_service, record_timestamp)` no sirve para eso, porque un índice compuesto se usa de izquierda a derecha. Por eso hay un índice aparte sobre `record_timestamp`. Con `EXPLAIN`, la consulta de carga en un rango pasa de recorrer toda la tabla (`Seq Scan`) a usar el índice (`Index Scan`).

### Carga de datos con COPY

`scripts/load_data.py` usa `COPY ... FROM STDIN`, el mecanismo de PostgreSQL para cargas masivas, en vez de un `INSERT` por fila. El archivo se envía por bloques, así que no se carga completo en memoria. En una prueba con 200 000 filas, `COPY` tardó 0.07 s y los `INSERT` por lotes (`executemany`) 3.89 s. Toda la carga va en una sola transacción y empieza vaciando las tablas, así que se puede repetir sin duplicar datos, y si algo falla no queda nada a medias.

### Estadísticas en una sola consulta

Las estadísticas de un servicio (totales, promedios, máximos, mínimos y horas pico de consumo e inyección) salen de una sola consulta. La hora pico se obtiene con `array_agg(... ORDER BY value DESC)` en el mismo recorrido. Si dos horas empatan, gana la primera. Los filtros de fecha solo se agregan cuando vienen en la petición, para que PostgreSQL pueda usar los índices.

### Un solo endpoint parametrizado para los conceptos

El cálculo independiente de cada concepto se hizo como `/calculate-concept/{concept}` con los valores permitidos en un enum, en vez de cuatro endpoints casi iguales. FastAPI valida el nombre del concepto y lo muestra como lista de opciones en `/docs`.

### Manejo de errores centralizado

Los servicios lanzan excepciones de negocio (`ServiceNotFoundError`, `NoDataError`, `TariffNotFoundError`, `MissingPriceError`). Un único manejador las traduce a 404 o 409, así que los endpoints no tienen `if` para cada error. Las validaciones de entrada (rangos de mes y año, ids positivos, fechas) las hacen Pydantic y FastAPI, y responden 422.

### Fechas sin zona horaria

Los datos vienen sin zona horaria y se guardan como `TIMESTAMP`. Si la API aceptara fechas con zona (`2023-09-01T00:00:00Z`), el resultado dependería de la zona configurada en PostgreSQL, y mezclar una fecha con zona y otra sin zona ni siquiera se puede comparar. Por eso se rechazan con 422.

## Mejoras futuras

- **Tarifas por periodo.** La tabla de tarifas no tiene fechas, así que se usa la misma tarifa para cualquier mes. En un sistema real, las tarifas cambian cada mes y deberían tener una fecha de vigencia.
- **Particionar `records` por mes.** Con años de mediciones horarias de muchos servicios, particionar la tabla por mes haría que cada factura lea solo su partición y facilitaría archivar datos viejos. Un índice BRIN sobre la fecha también ocuparía mucho menos que el B-tree actual en una tabla tan grande.
- **Agregados precalculados.** Para estadísticas sobre rangos largos se podrían usar vistas materializadas con totales diarios o mensuales.
- **Guardar las facturas.** Hoy se calculan en cada petición. Guardarlas en una tabla permitiría auditar lo facturado aunque después se corrijan los datos.
- **Migraciones.** El esquema se aplica una sola vez al crear la base de datos. Una herramienta de migraciones (por ejemplo, Alembic) permitiría cambiarlo sin borrar los datos.
- **Integración continua.** Correr ruff y los tests en cada push, con un PostgreSQL de servicio.
- **Paginación** en `/system-load` para rangos de muchos meses.
- **Autenticación** de la API.
- **Despliegue en la nube.** La imagen de la API ya está lista para una plataforma de contenedores, junto con un PostgreSQL administrado.

---

La redacción de este README y los docstrings del código se hicieron con asistencia de IA. Revisé todo el contenido y verifiqué que coincida con el código, los resultados y los datos del proyecto.
