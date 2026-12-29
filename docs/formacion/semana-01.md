# Semana 01 · Fundamentos y configuración

**Duración:** 6 horas · **Objetivo:** entender qué hace dbt y cómo funciona Snowflake, conectar dbt Studio y construir los primeros modelos del proyecto Airbnb.

!!! info "Qué vas a aprender"

    - Qué hace dbt y qué no hace, y dónde encaja en una arquitectura ELT.
    - Cómo convierte dbt tus ficheros en objetos de Snowflake.
    - Los conceptos de Snowflake que vas a usar a diario: warehouses, bases de datos y esquemas, roles y Time Travel.
    - Cómo se prepara Snowflake para el curso y cómo se cargan los datos de Airbnb.
    - Cómo se trabaja en dbt Studio y cómo se crea el primer modelo.

!!! note "Fuentes"

    Contenido basado en los capítulos 1, 2 y 3 de la Guía de aprendizaje de dbt y en la guía interna de dbt Studio y Orchestration. El curso hace la instalación con dbt Core en local; aquí se explica su equivalente en dbt Studio.

## Bloque 1. Fundamentos de dbt y Snowflake (3 h)

### 1.1. Qué es dbt

**dbt** (*data build tool*) es la herramienta con la que se escriben, prueban y documentan las transformaciones de datos dentro del warehouse. Escribes consultas `SELECT` y dbt se encarga de crear las tablas y vistas, en el orden correcto y en el entorno correcto.

dbt se ocupa solo de la **T** de **ELT**:

```mermaid
graph LR
    A[Sistemas origen] -->|Extract + Load<br>Fivetran, Airbyte, COPY INTO| B[(Snowflake RAW)]
    B -->|Transform<br>dbt| C[(Snowflake DEV / PROD)]
    C --> D[BI, análisis, ML]
```

En un **ETL** clásico los datos se transforman antes de cargarlos, en un servidor aparte. En **ELT** se cargan tal cual y se transforman dentro del warehouse, aprovechando su capacidad de cálculo. Por eso dbt no mueve datos: genera SQL y se lo envía a Snowflake.

| dbt sí hace | dbt no hace |
|---|---|
| Transformar datos que ya están en el warehouse | Extraer datos de los sistemas origen |
| Gestionar dependencias entre modelos | Cargar ficheros o APIs (ingesta) |
| Probar la calidad de los datos | Sustituir a la herramienta de BI |
| Documentar modelos y linaje | Ejecutar el cálculo (lo hace Snowflake) |
| Versionar la lógica con Git | Orquestar todo el pipeline de la empresa (en Core) |

!!! abstract "Si vienes del ETL clásico"

    Piensa en cada modelo de dbt como en un paso de tu flujo ETL, pero escrito como un `SELECT`. No escribes `CREATE`, `INSERT` ni `MERGE`: dbt los genera según la materialización que elijas.

### 1.2. Cómo funciona dbt

Cuando lanzas un comando, dbt sigue cuatro pasos:

1. **Compila:** lee los ficheros SQL, YAML y Jinja del proyecto y genera SQL puro.
2. **Construye el DAG:** a partir de `ref()` y `source()` deduce qué modelo depende de cuál.
3. **Materializa:** envuelve cada `SELECT` en la sentencia adecuada (`CREATE VIEW`, `CREATE TABLE`, `MERGE`…).
4. **Ejecuta:** envía ese SQL a Snowflake en el orden del DAG, en paralelo cuando puede.

El **DAG** (*Directed Acyclic Graph*) es el grafo de dependencias del proyecto. Es dirigido (las flechas van de origen a destino) y acíclico (no puede haber dependencias circulares). En dbt Studio lo ves en la pestaña **Lineage**.

### 1.3. Las piezas de un proyecto dbt

| Pieza | Dónde está | Para qué sirve |
|---|---|---|
| `dbt_project.yml` | Raíz del proyecto | Nombre del proyecto, rutas y configuración general |
| Models | `models/` | Ficheros `.sql` con un `SELECT` cada uno |
| Sources | `models/sources.yml` | Declaran las tablas de origen (RAW) |
| Seeds | `seeds/` | CSV pequeños que dbt carga como tablas |
| Tests | `tests/` y ficheros YAML | Comprueban la calidad de los datos |
| Snapshots | `snapshots/` | Guardan el histórico de cambios |
| Macros | `macros/` | Funciones Jinja reutilizables |
| Analyses | `analyses/` | SQL que se compila pero no se materializa |
| Packages | `packages.yml` | Librerías externas (`dbt_utils`…) |
| Conexión | `profiles.yml` en Core; configuración de dbt en Studio | Cómo conectarse a Snowflake |

### 1.4. dbt Core, plataforma dbt y Fusion

| Producto | Qué es | Dónde lo encuentras |
|---|---|---|
| **dbt Core** | Motor de código abierto que se usa desde la terminal | El curso y la guía |
| **Plataforma dbt** (dbt Cloud) | Servicio gestionado: IDE en el navegador (Studio), entornos, jobs, documentación | **Lo que usa el equipo** |
| **dbt Fusion** | Motor nuevo, más rápido, que entiende el SQL en lugar de tratarlo como texto | Nuestro entorno de desarrollo (*v2 Stable*) |

Los conceptos son los mismos en los tres: modelos, `ref()`, tests, materializaciones. Cambia dónde se ejecutan los comandos y cómo se configura la conexión.

### 1.5. Fundamentos de Snowflake

#### Arquitectura

Snowflake separa tres capas que escalan de forma independiente:

| Capa | Qué hace | Qué implica para ti |
|---|---|---|
| **Almacenamiento** | Guarda los datos en formato columnar y comprimido | Pagas por lo que ocupa; se puede clonar sin copiar |
| **Cómputo** (virtual warehouses) | Ejecuta las consultas | Pagas por el tiempo que está encendido |
| **Servicios** | Metadatos, seguridad, optimizador, caché de resultados | Transparente; hace posible Time Travel y el clonado |

#### Virtual warehouses

Un **warehouse** es un clúster de cómputo. No guarda datos: solo ejecuta consultas. dbt lo usa para lanzar cada modelo.

- **Tamaño:** XS, S, M, L… Cada salto dobla la potencia y el consumo de créditos por hora.
- **Auto-suspend:** el warehouse se apaga tras unos minutos sin uso. Para formación, 60 segundos basta.
- **Auto-resume:** se enciende solo cuando llega una consulta.
- **Coste:** se paga por segundo de encendido (con un mínimo de 60 s). Un warehouse grande y encendido sin hacer nada es el error de coste más habitual.

#### Bases de datos, esquemas y objetos

Snowflake organiza los objetos en tres niveles: `BASE_DE_DATOS.ESQUEMA.OBJETO`. En el curso:

| Nivel | Ejemplo | Uso |
|---|---|---|
| Base de datos | `AIRBNB` | Agrupa todo el proyecto |
| Esquema | `AIRBNB.RAW` | Datos de origen, solo lectura |
| Esquema | `AIRBNB.DEV` / `DEV_<USUARIO>` | Donde dbt crea tus modelos |
| Objeto | `AIRBNB.RAW.RAW_LISTINGS` | Tabla, vista, stage… |

!!! warning "Mayúsculas en Snowflake"

    Snowflake guarda en **mayúsculas** los identificadores que no van entre comillas: `raw_listings` y `RAW_LISTINGS` son la misma tabla. Si alguien crea un objeto con comillas (`"raw_listings"`), solo se podrá consultar escribiendo exactamente esas comillas y minúsculas. Evita las comillas.

#### Roles y permisos

Snowflake da permisos a **roles**, no a personas. Los usuarios reciben roles y heredan sus permisos.

| Rol | Uso |
|---|---|
| `ACCOUNTADMIN` | Administración de la cuenta. Solo para la preparación inicial. |
| `TRANSFORM` | Rol con el que trabaja dbt: lee RAW y crea objetos en los esquemas de desarrollo. |
| `REPORTER` (en el curso) | Rol de lectura para la herramienta de BI. |

La regla es el **mínimo privilegio**: dbt no necesita `ACCOUNTADMIN` y no debe usarlo.

#### Time Travel y clonado

- **Time Travel** permite consultar o recuperar un objeto tal como estaba hace un tiempo (por defecto, 1 día): `SELECT * FROM tabla AT(OFFSET => -3600)` o `UNDROP TABLE tabla`.
- **Zero-copy cloning** crea una copia de una tabla, esquema o base de datos al instante y sin duplicar el almacenamiento: `CREATE DATABASE AIRBNB_PRUEBA CLONE AIRBNB`. Es la base de `dbt clone`, que verás en la semana 07.

!!! note "Tablas transitorias"

    dbt crea por defecto tablas *transient* en Snowflake: tienen menos Time Travel y no tienen Fail-safe. Lo verás en la semana 03.

### 1.6. El ciclo de desarrollo

```mermaid
graph LR
    A[Crear rama] --> B[Cambiar modelos]
    B --> C[Build en tu esquema DEV]
    C --> D[Tests]
    D --> E[Commit y PR]
    E --> F[CI]
    F --> G[Merge a main]
    G --> H[Job de producción]
```

Nadie trabaja directamente en `main` ni en producción. Cada persona construye en su propio esquema de desarrollo, y los cambios llegan a producción solo a través de una PR revisada.

---

## Bloque 2. Configuración y primer modelo (3 h)

### 2.1. Preparar Snowflake

En el curso, cada alumno prepara su cuenta de Snowflake con este script (capítulo 3.3 de la guía). En la cuenta del equipo lo hace la persona administradora; aquí sirve para entender qué objetos y permisos necesita dbt.

```sql
USE ROLE ACCOUNTADMIN;

-- Cómputo y almacenamiento
CREATE WAREHOUSE IF NOT EXISTS COMPUTE_WH
    WAREHOUSE_SIZE = 'XSMALL' AUTO_SUSPEND = 60 AUTO_RESUME = TRUE;
CREATE DATABASE IF NOT EXISTS AIRBNB;
CREATE SCHEMA IF NOT EXISTS AIRBNB.RAW;
CREATE SCHEMA IF NOT EXISTS AIRBNB.DEV;

-- Rol de transformación
CREATE ROLE IF NOT EXISTS TRANSFORM;
GRANT ROLE TRANSFORM TO ROLE ACCOUNTADMIN;
GRANT OPERATE ON WAREHOUSE COMPUTE_WH TO ROLE TRANSFORM;

-- Usuario de servicio para dbt, con autenticación por par de claves
CREATE USER IF NOT EXISTS dbt
    LOGIN_NAME = 'dbt'
    TYPE = SERVICE
    RSA_PUBLIC_KEY = '<clave pública>'
    DEFAULT_ROLE = TRANSFORM
    DEFAULT_WAREHOUSE = 'COMPUTE_WH'
    DEFAULT_NAMESPACE = 'AIRBNB.RAW';
GRANT ROLE TRANSFORM TO USER dbt;

-- Permisos del rol
GRANT ALL ON WAREHOUSE COMPUTE_WH TO ROLE TRANSFORM;
GRANT ALL ON DATABASE AIRBNB TO ROLE TRANSFORM;
GRANT ALL ON ALL SCHEMAS IN DATABASE AIRBNB TO ROLE TRANSFORM;
GRANT ALL ON FUTURE SCHEMAS IN DATABASE AIRBNB TO ROLE TRANSFORM;
GRANT ALL ON ALL TABLES IN SCHEMA AIRBNB.RAW TO ROLE TRANSFORM;
GRANT ALL ON FUTURE TABLES IN SCHEMA AIRBNB.RAW TO ROLE TRANSFORM;
```

!!! warning "Credenciales"

    La clave privada nunca se sube a Git ni se pega en un documento compartido. En dbt se guarda en la configuración de la conexión o de tus credenciales de desarrollo.

### 2.2. Cargar los datos de Airbnb

Los datos del curso están en un bucket público de S3. Se cargan con `COPY INTO`:

```sql
USE WAREHOUSE COMPUTE_WH;
USE SCHEMA AIRBNB.RAW;

CREATE OR REPLACE TABLE RAW_LISTINGS (
    id INTEGER,
    listing_url STRING,
    name STRING,
    room_type STRING,
    minimum_nights INTEGER,
    host_id INTEGER,
    price STRING,
    created_at DATETIME,
    updated_at DATETIME
);

COPY INTO RAW_LISTINGS (id, listing_url, name, room_type, minimum_nights,
                        host_id, price, created_at, updated_at)
FROM 's3://dbt-datasets/listings.csv'
FILE_FORMAT = (TYPE = 'CSV' SKIP_HEADER = 1 FIELD_OPTIONALLY_ENCLOSED_BY = '"');
```

`RAW_HOSTS` (`hosts.csv`) y `RAW_REVIEWS` (`reviews.csv`) se cargan igual, con las columnas de la tabla del [caso común](index.md#caso-comun-airbnb).

Fíjate en que `price` se carga como texto (`'$45.00'`): limpiarlo es trabajo de dbt, no de la carga.

!!! tip "Si `COPY INTO` carga 0 filas"

    Snowflake recuerda qué ficheros ya ha cargado en esa tabla y no los repite. Si necesitas recargar, vacía la tabla o usa `FORCE = TRUE`.

Comprueba la carga:

```sql
SELECT COUNT(*) FROM AIRBNB.RAW.RAW_LISTINGS;
SELECT COUNT(*) FROM AIRBNB.RAW.RAW_HOSTS;
SELECT COUNT(*) FROM AIRBNB.RAW.RAW_REVIEWS;
```

### 2.3. Conectar dbt Studio con Snowflake

En el curso, la conexión se define en `profiles.yml`. En dbt se configura en dos sitios ([guía de configuración](../dbt-cloud/configuracion.md)):

| Dónde | Qué se configura | Quién |
|---|---|---|
| **Connection** (Account settings) | Cuenta de Snowflake, base de datos, warehouse, rol | Administración |
| **Credenciales de desarrollo** (Your profile) | Usuario, método de autenticación y **tu esquema** `DEV_<USUARIO>` | Cada persona |

Los parámetros equivalentes a los del curso son:

| Parámetro | Valor en el curso |
|---|---|
| Account | Identificador de la cuenta de Snowflake (`<organización>-<cuenta>`) |
| Database | `AIRBNB` |
| Warehouse | `COMPUTE_WH` |
| Role | `TRANSFORM` |
| Schema | `DEV` en el curso; `DEV_<USUARIO>` en el equipo |
| Threads | 4 |

Para comprobar la conexión, abre Studio y ejecuta `dbt debug` en la barra de comandos, o usa **Test connection** en la configuración de credenciales.

### 2.4. Recorrido por dbt Studio

| Zona | Para qué sirve |
|---|---|
| Explorador de ficheros | Crear y editar modelos, YAML y macros |
| Barra de comandos | Escribir comandos `dbt ...` |
| **Build / Run / Test** | Botones para construir el modelo abierto |
| **Compile** | Ver el SQL que genera dbt, sin ejecutarlo |
| **Preview** | Ver una muestra del resultado sin crear el objeto |
| **Lineage** | Ver el DAG del modelo abierto |
| Control de versiones | Crear la rama, hacer commit y abrir la PR |
| Invocation History | Revisar logs y SQL de ejecuciones anteriores |

Las equivalencias completas con el terminal del curso están en [Equivalencias Core → Studio](../dbt-cloud/equivalencias.md).

### 2.5. El proyecto Airbnb

Si el repositorio está vacío, Studio ofrece **Initialize dbt project**. Después, ajusta `dbt_project.yml` como en el curso:

```yaml title="dbt_project.yml"
name: 'airbnb'
version: '1.0.0'
profile: 'airbnb'

model-paths: ["models"]
seed-paths: ["seeds"]
test-paths: ["tests"]
snapshot-paths: ["snapshots"]
macro-paths: ["macros"]

models:
  airbnb:
    +materialized: view
```

- `name` es el nombre del proyecto y es el que se usa bajo `models:` para configurar carpetas.
- `profile` solo se usa en Core. En Studio la conexión viene de la configuración de dbt.
- Borra la carpeta `models/example`, que crea la inicialización.

### 2.6. Tu primer modelo: `src_listings`

Un modelo es un fichero `.sql` con un único `SELECT`. El nombre del fichero es el nombre del modelo.

```sql title="models/src/src_listings.sql"
WITH raw_listings AS (
    SELECT * FROM AIRBNB.RAW.RAW_LISTINGS
)
SELECT
    id AS listing_id,
    name AS listing_name,
    listing_url,
    room_type,
    minimum_nights,
    host_id,
    price AS price_str,
    created_at,
    updated_at
FROM raw_listings
```

Este modelo solo **renombra** columnas: es la primera capa del proyecto (`src_`). La limpieza (precio, noches mínimas) llega en la semana 02.

!!! warning "Nombre físico escrito a mano"

    `AIRBNB.RAW.RAW_LISTINGS` está escrito a mano a propósito, como en el curso. En la semana 02 lo cambiarás por `{{ source('airbnb', 'listings') }}`, que es la forma correcta: así dbt conoce la dependencia y el linaje.

Constrúyelo:

```bash
dbt run --select src_listings
```

Comprueba en Snowflake que existe la vista `SRC_LISTINGS` en tu esquema de desarrollo y que `RAW` no ha cambiado.

### 2.7. Comandos de la semana

| Comando | Qué hace |
|---|---|
| `dbt debug` | Comprueba la conexión (en Studio, **Test connection**) |
| `dbt parse` | Valida la estructura del proyecto sin conectarse |
| `dbt compile --select src_listings` | Genera el SQL sin ejecutarlo |
| `dbt run --select src_listings` | Crea el objeto en Snowflake |
| `dbt show --select src_listings` | Muestra una muestra del resultado (en Studio, **Preview**) |
| `dbt build` | Construye y prueba todo el proyecto |

### 2.8. Errores frecuentes

| Error | Causa probable | Solución |
|---|---|---|
| `JWT token is invalid` | La clave pública en Snowflake no corresponde a la privada | Vuelve a asignar `RSA_PUBLIC_KEY` al usuario |
| `Object does not exist or not authorized` | Nombre mal escrito o el rol no tiene permisos | Revisa el nombre completo y los `GRANT` |
| `Insufficient privileges to operate on schema` | El rol no puede crear objetos en tu esquema | `GRANT ALL ON SCHEMA ... TO ROLE TRANSFORM` |
| `No active warehouse selected` | La conexión no tiene warehouse o el rol no puede usarlo | Revisa el warehouse de la conexión y `GRANT USAGE` |
| `COPY INTO` carga 0 filas | El fichero ya se cargó en esa tabla | Vacía la tabla o usa `FORCE = TRUE` |

Tienes más errores y soluciones en [Resolución de problemas](../referencia/troubleshooting.md).

---

## Práctica guiada

1. Crea una rama de trabajo desde Studio, por ejemplo `feature/semana-01-<usuario>`.
2. Comprueba en Snowflake que las tres tablas de `AIRBNB.RAW` tienen datos.
3. Ejecuta `dbt debug` (o **Test connection**) y confirma que la conexión funciona.
4. Crea `models/src/src_listings.sql` y ejecútalo.
5. Crea `src_hosts` y `src_reviews` (ejercicio 2.10).
6. Abre **Lineage** y comprueba qué aparece.
7. Haz commit de tus cambios en tu rama.

### 2.9. Ejercicio: ¿lo hace dbt?

Indica si estas tareas las hace dbt:

1. Leer cada noche un fichero CSV de un servidor SFTP y cargarlo en `RAW`.
2. Calcular el precio medio por tipo de habitación a partir de `RAW_LISTINGS`.
3. Comprobar que `listing_id` no tiene duplicados.
4. Enviar un correo al responsable de un dashboard cuando cambia un modelo.

??? success "Ver solución"

    1. **No.** Es ingesta: la hace una herramienta como Fivetran, Airbyte o un `COPY INTO` programado.
    2. **Sí.** Es una transformación dentro del warehouse.
    3. **Sí.** Es un test (`unique`), que verás en la semana 05.
    4. **No** directamente. dbt puede documentar quién consume el modelo (exposures) y la plataforma puede enviar avisos de jobs, pero no es su función principal.

### 2.10. Ejercicio: `src_hosts` y `src_reviews`

Crea los dos modelos renombrando columnas como en `src_listings`:

- `src_hosts`: `id` → `host_id`, `name` → `host_name`.
- `src_reviews`: `date` → `review_date`, `comments` → `review_text`, `sentiment` → `review_sentiment`.

??? success "Ver solución"

    ```sql title="models/src/src_hosts.sql"
    WITH raw_hosts AS (
        SELECT * FROM AIRBNB.RAW.RAW_HOSTS
    )
    SELECT
        id AS host_id,
        name AS host_name,
        is_superhost,
        created_at,
        updated_at
    FROM raw_hosts
    ```

    ```sql title="models/src/src_reviews.sql"
    WITH raw_reviews AS (
        SELECT * FROM AIRBNB.RAW.RAW_REVIEWS
    )
    SELECT
        listing_id,
        date AS review_date,
        reviewer_name,
        comments AS review_text,
        sentiment AS review_sentiment
    FROM raw_reviews
    ```

    ```bash
    dbt run --select src_hosts src_reviews
    ```

### 2.11. Ejercicio: ¿por qué falla?

Al ejecutar `dbt run`, un compañero recibe `Object 'AIRBNB.RAW.RAW_LISTING' does not exist or not authorized`. ¿Qué dos causas comprobarías primero?

??? success "Ver solución"

    1. **El nombre:** falta la `S` final (`RAW_LISTINGS`).
    2. **Los permisos:** si el nombre es correcto, el rol de la conexión no tiene `SELECT` sobre la tabla. Snowflake usa el mismo mensaje para «no existe» y «no tienes permiso», precisamente para no revelar qué objetos existen.

### 2.12. Ejercicio: coste del warehouse

Un compañero deja un warehouse `LARGE` con `AUTO_SUSPEND = 3600` para la formación. ¿Qué cambiarías y por qué?

??? success "Ver solución"

    - **Tamaño `XSMALL`:** los datos del curso son pequeños; un `LARGE` consume 8 veces más créditos por hora.
    - **`AUTO_SUSPEND = 60`:** con 3600, el warehouse sigue encendido (y cobrando) una hora después de la última consulta.

## Criterios de aceptación

- [ ] Explicas qué hace dbt y qué no hace, con un ejemplo de cada.
- [ ] Explicas la diferencia entre almacenamiento y cómputo en Snowflake.
- [ ] Las tablas `RAW_LISTINGS`, `RAW_HOSTS` y `RAW_REVIEWS` tienen datos.
- [ ] La conexión de dbt Studio funciona con tus credenciales de desarrollo.
- [ ] `src_listings`, `src_hosts` y `src_reviews` existen como vistas en tu esquema de desarrollo.
- [ ] `RAW` no se ha modificado.
- [ ] Ninguna credencial está en Git.
- [ ] Tus cambios están en una rama propia, no en `main`.

## Resumen de conceptos clave

| Concepto | Descripción |
|---|---|
| ELT | Cargar primero y transformar dentro del warehouse; dbt hace la T |
| Modelo | Fichero `.sql` con un `SELECT`; dbt lo convierte en vista o tabla |
| DAG | Grafo de dependencias que decide el orden de ejecución |
| `dbt_project.yml` | Configuración general del proyecto |
| Virtual warehouse | Clúster de cómputo de Snowflake; se paga mientras está encendido |
| Auto-suspend | Apaga el warehouse tras un tiempo sin uso |
| Rol | Conjunto de permisos; dbt trabaja con `TRANSFORM` |
| Time Travel | Consultar o recuperar datos de un momento anterior |
| Zero-copy cloning | Copia instantánea sin duplicar almacenamiento |
| Esquema de desarrollo | `DEV_<USUARIO>`: donde cada persona construye sin pisar a nadie |
