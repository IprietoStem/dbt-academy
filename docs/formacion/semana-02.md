# Semana 02 · Modelos, capas y configuración

**Duración:** 6 horas · **Objetivo:** construir un DAG mantenible, con fuentes declaradas, granularidad explícita y modelos organizados y configurados correctamente.

## Bloque 3. Modelos y arquitectura (6 h)

!!! info "Qué vas a aprender"

    - Qué es un modelo dbt y cómo se estructura su SQL.
    - Cómo declarar dependencias con `source()` y `ref()`.
    - Cómo organizar los modelos en capas (`src_`, `dim_`, `fct_`, `mart_`).
    - Cómo definir la granularidad y evitar que un join multiplique filas.
    - Cómo se configuran los modelos y qué configuración prevalece.
    - Cómo decide dbt en qué base de datos, esquema y con qué nombre se crea cada objeto.
    - Qué convenciones de nombres y estilo SQL seguimos.

!!! note "Fuentes"

    Contenido basado en los capítulos 4.1–4.2 y 5 de la Guía de aprendizaje de dbt. Los comandos están resumidos en [Comandos](../referencia/comandos.md).

### Resumen rápido

- Un modelo es un fichero `.sql` con un único `SELECT`; dbt genera el `CREATE`.
- `source()` para las tablas de origen y `ref()` para los modelos: nunca nombres físicos.
- Cada capa tiene una responsabilidad: `src_` renombra, `dim_`/`fct_` limpian y modelan, `mart_` responde a negocio.
- La granularidad se define **antes** de escribir el join.
- La configuración más específica gana: `config()` > YAML > `dbt_project.yml`.
- Por defecto, el esquema configurado se **concatena** al del target: `DEV` + `mart` = `DEV_MART`.

---

### 3.1. Cómo funciona un modelo dbt

Un modelo dbt es un fichero `.sql` dentro de `models/` que contiene una consulta `SELECT`. dbt la usa para crear un objeto en Snowflake según la materialización configurada: una vista si es `view`, una tabla si es `table`.

```sql title="models/src/src_listings.sql"
WITH raw_listings AS (
    SELECT * FROM {{ source('airbnb', 'listings') }}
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

#### Reglas principales

- **Nombre:** el nombre del fichero es el nombre del modelo. `src_listings.sql` crea por defecto un objeto `SRC_LISTINGS`.
- **SQL:** una única consulta `SELECT`. No escribas `CREATE`, `INSERT` ni `MERGE`: dbt los genera.
- **Dependencias:** se declaran con `ref()` (modelos y seeds) y `source()` (tablas de origen).
- **Punto y coma:** no se pone `;` al final, porque dbt envuelve la consulta dentro de otra sentencia.
- **Unicidad:** los nombres de modelo son únicos en todo el proyecto, aunque estén en carpetas distintas.

#### Estructura recomendada de un modelo

El SQL se organiza en CTE (*Common Table Expressions*), en tres partes:

1. **CTE de importación:** una por cada modelo del que depende, al principio.
2. **CTE de transformación:** filtros, joins, cálculos y reglas de negocio.
3. **SELECT final:** las columnas que devuelve el modelo.

```sql title="models/dim/dim_listings_w_hosts.sql"
WITH l AS (
    SELECT * FROM {{ ref('dim_listings_cleansed') }}
),
h AS (
    SELECT * FROM {{ ref('dim_hosts_cleansed') }}
)
SELECT
    l.listing_id,
    l.listing_name,
    l.room_type,
    l.minimum_nights,
    l.price,
    l.host_id,
    h.host_name,
    h.is_superhost AS host_is_superhost,
    l.created_at,
    GREATEST(l.updated_at, h.updated_at) AS updated_at
FROM l
LEFT JOIN h ON h.host_id = l.host_id
```

Así se ven las dependencias de un vistazo y la lógica queda separada del resultado.

!!! tip "`SELECT *`"

    `SELECT *` es cómodo en las CTE de importación, pero en el resultado final de los modelos de negocio conviene listar las columnas. Así un cambio en el origen no altera en silencio lo que ve el usuario.

---

### 3.2. `source()` y `ref()`: declarar dependencias

dbt usa dos funciones para saber de qué depende cada modelo:

- **`source()`** apunta a tablas que dbt no gestiona: las de `RAW`.
- **`ref()`** apunta a modelos, seeds y snapshots del proyecto.

Con ellas dbt construye el **DAG**, decide el orden de ejecución y dibuja el linaje.

#### `source()`: declarar las tablas de origen

Las fuentes se declaran en un fichero YAML:

```yaml title="models/sources.yml"
version: 2

sources:
  - name: airbnb
    schema: raw
    tables:
      - name: listings
        identifier: raw_listings

      - name: hosts
        identifier: raw_hosts

      - name: reviews
        identifier: raw_reviews
```

- `airbnb` es el nombre lógico de la fuente.
- `raw` es el esquema donde están las tablas. Si no se indica `database`, se usa la de la conexión (`AIRBNB`).
- `listings`, `hosts` y `reviews` son los nombres que se usan dentro de dbt.
- `identifier` es el nombre físico de la tabla.

```sql
SELECT * FROM {{ source('airbnb', 'listings') }}
```

dbt lo resuelve como:

```sql
SELECT * FROM AIRBNB.raw.raw_listings
```

Como Snowflake no distingue mayúsculas sin comillas, es la misma tabla que `AIRBNB.RAW.RAW_LISTINGS`.

!!! tip "Por qué declarar las fuentes"

    Si mañana las tablas de origen cambian de esquema, se cambia una línea del YAML y no cada modelo. Además, las fuentes aparecen en el linaje y se les pueden poner tests y controles de frescura (semana 05).

#### `ref()`: dependencias entre modelos

```sql
SELECT * FROM {{ ref('src_listings') }}
```

Con `ref()`, dbt:

- Resuelve la base de datos y el esquema del entorno en el que estás (tu `DEV_<USUARIO>`, el de CI, el de producción).
- Registra la dependencia en el DAG.
- Ejecuta los modelos en el orden correcto.

!!! warning "Nunca nombres físicos"

    Si un modelo lee `AIRBNB.DEV.SRC_LISTINGS` escrito a mano, en producción seguirá leyendo de desarrollo, dbt no sabrá que existe esa dependencia y el orden de ejecución puede fallar. Usa siempre `ref()` o `source()`.

---

### 3.3. Capas del proyecto

El curso organiza los modelos en cuatro capas:

| Capa | Prefijo | Carpeta | Responsabilidad | Materialización en el curso |
|---|---|---|---|---|
| Sources | `source()` | `models/sources.yml` | Declarar las tablas de origen | No aplica |
| Source models | `src_` | `models/src/` | Renombrar columnas, sin lógica | `ephemeral` |
| Dimensiones y hechos | `dim_`, `fct_` | `models/dim/`, `models/fct/` | Limpiar, tipar y modelar entidades y eventos | `table` / `incremental` |
| Marts | `mart_` | `models/mart/` | Responder a una pregunta de negocio | `table` |

```mermaid
graph LR
    RL[RAW_LISTINGS] --> SL[src_listings]
    RH[RAW_HOSTS] --> SH[src_hosts]
    RR[RAW_REVIEWS] --> SR[src_reviews]
    SL --> DL[dim_listings_cleansed]
    SH --> DH[dim_hosts_cleansed]
    DL --> DLH[dim_listings_w_hosts]
    DH --> DLH
    SR --> FR[fct_reviews]
    FR --> MF[mart_fullmoon_reviews]
```

Las capas son una convención de diseño, no algo que dbt obligue.

#### Source models (`src_`)

Primera capa sobre RAW. Solo renombra columnas para que todo el proyecto use los mismos nombres (`id` → `listing_id`). No filtra ni calcula: si los datos de origen están mal, aquí siguen igual.

#### Dimensiones (`dim_`) y hechos (`fct_`)

- **Dimensiones:** entidades que describen el negocio, una fila por entidad. `dim_listings_cleansed` limpia los anuncios:

    ```sql title="models/dim/dim_listings_cleansed.sql"
    WITH src_listings AS (
        SELECT * FROM {{ ref('src_listings') }}
    )
    SELECT
        listing_id,
        listing_name,
        room_type,
        CASE
            WHEN minimum_nights = 0 THEN 1
            ELSE minimum_nights
        END AS minimum_nights,
        host_id,
        REPLACE(price_str, '$')::NUMBER(10, 2) AS price,
        created_at,
        updated_at
    FROM src_listings
    ```

- **Hechos:** eventos o transacciones, una fila por evento. `fct_reviews` tiene una fila por reseña; en la semana 03 se convierte en incremental.

#### Marts (`mart_`)

Modelos que responden a una pregunta concreta. `mart_fullmoon_reviews` cruza las reseñas con las fechas de luna llena para saber si las reseñas son peores esas noches. Lo construirás en la semana 05, cuando veas los seeds.

#### Otras convenciones

La guía de estilo de dbt Labs usa otros prefijos. Los conceptos son los mismos:

| Curso | dbt Labs | Función |
|---|---|---|
| `src_` | `stg_` | Primera capa sobre las fuentes |
| — | `int_` | Lógica intermedia reutilizable (joins, agregaciones) |
| `dim_`, `fct_` | `dim_`, `fct_` | Entidades y eventos |
| `mart_` | Carpetas por dominio (`finance/`, `marketing/`) | Modelos para negocio |

En el equipo seguimos la convención del curso ([Estándares](../referencia/estandares.md)). Lo importante es ser consistente.

!!! abstract "Si vienes del ETL clásico"

    En un ETL es habitual concentrar muchas transformaciones en un único proceso. En dbt se reparten en modelos pequeños: así se reutilizan, se prueban por separado y un error se localiza enseguida. Pero tampoco hay que pasarse: separa por responsabilidades, no crees un modelo por cada CTE.

---

### 3.4. Granularidad

La **granularidad** dice qué representa cada fila de un modelo.

| Modelo | Una fila por… | Clave |
|---|---|---|
| `dim_listings_cleansed` | anuncio | `listing_id` |
| `dim_hosts_cleansed` | anfitrión | `host_id` |
| `dim_listings_w_hosts` | anuncio | `listing_id` |
| `fct_reviews` | reseña | no hay clave natural; se genera en la semana 03 |

Hay que definirla **antes** de escribir el join, porque un join puede multiplicar filas sin dar ningún error.

- **Anuncios + anfitriones:** cada anuncio tiene un solo anfitrión, así que `dim_listings_w_hosts` mantiene una fila por anuncio, siempre que `host_id` sea único en `dim_hosts_cleansed`.
- **Anuncios + reseñas:** un anuncio tiene muchas reseñas. Si se unen directamente, cada anuncio aparece tantas veces como reseñas tenga y cualquier `SUM(price)` sale multiplicado.

Para añadir datos de reseñas a un modelo de anuncios, primero se agregan las reseñas al nivel del anuncio:

```sql
WITH reviews_por_listing AS (
    SELECT
        listing_id,
        COUNT(*) AS num_reviews,
        MAX(review_date) AS last_review_date
    FROM {{ ref('fct_reviews') }}
    GROUP BY listing_id
)
SELECT
    l.listing_id,
    l.listing_name,
    COALESCE(r.num_reviews, 0) AS num_reviews,
    r.last_review_date
FROM {{ ref('dim_listings_cleansed') }} AS l
LEFT JOIN reviews_por_listing AS r ON r.listing_id = l.listing_id
```

El resultado mantiene una fila por anuncio.

!!! tip "Comprobación rápida"

    Después de un join, compara `COUNT(*)` con `COUNT(DISTINCT clave)`. Si no coinciden, el join ha multiplicado filas. En la semana 05 esto se automatiza con el test `unique`.

---

### 3.5. Configuración de modelos y herencia

Un modelo se puede configurar en tres sitios:

| Prioridad | Dónde | Uso |
|---|---|---|
| 1 (menor) | `dbt_project.yml` | Todo el proyecto o una carpeta |
| 2 | Fichero YAML de propiedades | Un modelo concreto |
| 3 (mayor) | `{{ config(...) }}` en el SQL | Un modelo concreto |

**Regla:** si la misma configuración aparece en varios sitios, gana la más específica.

#### Desde `dbt_project.yml`

Esta es la configuración del curso:

```yaml title="dbt_project.yml"
models:
  airbnb:
    +materialized: view
    dim:
      +materialized: table
    src:
      +materialized: ephemeral
    fct:
      +tags: ['fact']
```

- `airbnb` es el nombre del proyecto (el `name:` de `dbt_project.yml`).
- `dim`, `src` y `fct` son carpetas dentro de `models/`.
- El `+` indica que es una configuración que se hereda hacia abajo.

Con ella, los modelos de `src/` son `ephemeral`, los de `dim/` son tablas y el resto son vistas.

#### Desde un fichero YAML

```yaml title="models/schema.yml"
version: 2

models:
  - name: dim_listings_w_hosts
    description: "Anuncios limpios con los datos de su anfitrión"
    config:
      materialized: table
```

#### Desde el SQL

```sql title="models/dim/dim_hosts_cleansed.sql"
{{ config(materialized='view') }}

WITH src_hosts AS (
    SELECT * FROM {{ ref('src_hosts') }}
)
SELECT
    host_id,
    NVL(host_name, 'Anonymous') AS host_name,
    is_superhost,
    created_at,
    updated_at
FROM src_hosts
```

Aunque la carpeta `dim/` está configurada como `table`, este modelo se crea como **vista**, porque `config()` tiene más prioridad. Así lo hace el curso.

#### Configuraciones más utilizadas

| Configuración | Qué hace |
|---|---|
| `materialized` | Cómo se construye: `view`, `table`, `incremental`, `ephemeral` |
| `schema` | Esquema de destino (se concatena, ver 3.6) |
| `database` | Base de datos de destino |
| `alias` | Nombre físico del objeto |
| `tags` | Etiquetas para seleccionar modelos |
| `enabled` | Activa o desactiva el modelo |
| `grants` | Permisos sobre el objeto creado (semana 04) |
| `pre_hook` / `post_hook` | SQL antes o después de construir (semana 04) |
| `contract` | Obliga a respetar columnas y tipos (semana 05) |
| `persist_docs` | Copia las descripciones a Snowflake (semana 06) |
| `snowflake_warehouse` | Usa otro warehouse para ese modelo |

!!! note "Incremental no es solo una línea de configuración"

    Poner `materialized='incremental'` no basta para que la carga sea correcta: hay que diseñar cómo se detectan los registros nuevos o modificados. Lo verás en la semana 03.

---

### 3.6. Database, schema y alias

Por defecto, dbt crea cada modelo en:

- **Database:** la de la conexión (`AIRBNB`).
- **Schema:** el del target, es decir, tu esquema de desarrollo (`DEV` en el curso, `DEV_<USUARIO>` en el equipo).
- **Nombre:** el del fichero.

Las tres cosas se pueden cambiar con `config()`:

```sql title="models/mart/mart_fullmoon_reviews.sql"
{{ config(schema='mart', alias='fullmoon_reviews') }}
```

#### Cómo se calcula el esquema

Con la macro por defecto `generate_schema_name`, el esquema configurado se **añade** al del target:

| Schema del target | Schema configurado | Schema resultante |
|---|---|---|
| `DEV` | ninguno | `DEV` |
| `DEV` | `mart` | `DEV_MART` |
| `DEV_ANA` | `mart` | `DEV_ANA_MART` |
| `PROD` | `mart` | `PROD_MART` |

Con el ejemplo anterior, el objeto se crea como `AIRBNB.DEV_MART.FULLMOON_REVIEWS`.

Así cada persona y cada entorno tienen sus propios esquemas y nadie pisa los objetos de otro.

!!! warning "No es un error, es el comportamiento por defecto"

    Es muy habitual esperar `MART` y encontrar `DEV_MART`. Si en producción se quiere `MART` a secas, hay que personalizar la macro `generate_schema_name` (semana 04). Antes de hacerlo, acuerda con el equipo cómo se separan los entornos.

#### `alias` frente al nombre del modelo

Con `alias='fullmoon_reviews'`:

- El fichero sigue siendo `mart_fullmoon_reviews.sql`.
- Dentro de dbt se sigue llamando `mart_fullmoon_reviews`: los demás modelos usan `{{ ref('mart_fullmoon_reviews') }}`.
- En Snowflake el objeto se llama `FULLMOON_REVIEWS`.

El alias cambia el nombre **físico**, no el lógico.

---

### 3.7. Convenciones de nombres y estilo SQL

#### Nombres

| Elemento | Convención | Ejemplo |
|---|---|---|
| Source models | `src_` | `src_listings` |
| Dimensiones | `dim_` | `dim_listings_cleansed` |
| Hechos | `fct_` | `fct_reviews` |
| Marts | `mart_` | `mart_fullmoon_reviews` |
| Seeds | `seed_` | `seed_full_moon_dates` |
| Snapshots | `scd_` | `scd_raw_listings` |
| Claves | `_id` | `listing_id` |
| Fechas | `_date` | `review_date` |
| Timestamps | `_at` | `updated_at` |
| Booleanos | `is_`, `has_` | `is_superhost` |

#### Estilo SQL

- Nombres descriptivos en `snake_case`.
- Palabras clave de SQL en mayúsculas, como en el curso.
- Dependencias al principio, en CTE de importación.
- Columnas explícitas en el `SELECT` final de los modelos de negocio.
- Nunca referencias físicas entre modelos.
- Un modelo, una responsabilidad.

En dbt Studio, **Lint** y **Format** aplican SQLFluff para mantener un estilo común. Las normas completas están en [Estándares](../referencia/estandares.md).

---

### 3.8. Ejecutar y seleccionar modelos

| Comando | Qué ejecuta |
|---|---|
| `dbt run --select dim_listings_cleansed` | Solo ese modelo |
| `dbt run --select +dim_listings_w_hosts` | El modelo y todo lo que necesita (ancestros) |
| `dbt run --select src_listings+` | El modelo y todo lo que depende de él (descendientes) |
| `dbt run --select path:models/dim` | Los modelos de una carpeta |
| `dbt run --select tag:fact` | Los modelos con una etiqueta |
| `dbt build --select +dim_listings_w_hosts` | Construye y prueba la selección |
| `dbt show --select dim_listings_w_hosts` | Muestra un resultado sin crear el objeto (**Preview**) |
| `dbt ls --select +dim_listings_w_hosts` | Lista lo que se ejecutaría, sin ejecutarlo |

!!! tip "`dbt ls` antes de ejecutar"

    Antes de lanzar una selección grande, compruébala con `dbt ls`. En Studio también puedes verla en **Lineage**. La sintaxis completa de selección se ve en la semana 06.

---

## Práctica guiada

1. Crea `models/sources.yml` con las tres tablas de `AIRBNB.RAW`.
2. Cambia `src_listings`, `src_hosts` y `src_reviews` para que usen `source()` en lugar de nombres físicos.
3. Abre **Lineage** y comprueba que las fuentes aparecen a la izquierda del DAG.
4. Crea `dim_listings_cleansed`, `dim_hosts_cleansed` y `dim_listings_w_hosts`.
5. Aplica en `dbt_project.yml` la configuración del curso (apartado 3.5).
6. Ejecuta `dbt ls --select +dim_listings_w_hosts` y después `dbt build --select +dim_listings_w_hosts`.
7. Comprueba en Snowflake qué objetos se han creado: los `src_` no aparecen, porque son `ephemeral`; las `dim_` son tablas, salvo `dim_hosts_cleansed`, que es una vista.
8. Comprueba que `dim_listings_w_hosts` tiene una fila por `listing_id`.

### 3.9. Ejercicio: ¿qué materialización tiene cada modelo?

Con la configuración del curso (apartado 3.5), indica la materialización de:

1. `src_reviews`, sin configuración propia.
2. `dim_listings_cleansed`, sin configuración propia.
3. `dim_hosts_cleansed`, con `{{ config(materialized='view') }}`.
4. Un modelo nuevo en `models/mart/`, sin configuración propia.

??? success "Ver solución"

    1. **`ephemeral`:** hereda la configuración de la carpeta `src/`.
    2. **`table`:** hereda la configuración de la carpeta `dim/`.
    3. **`view`:** `config()` en el SQL tiene más prioridad que la carpeta.
    4. **`view`:** la carpeta `mart/` no tiene configuración propia, así que hereda la general del proyecto.

### 3.10. Ejercicio: ¿dónde se crea?

`mart_fullmoon_reviews.sql` contiene `{{ config(schema='reporting', alias='fullmoon') }}`. La conexión usa la base de datos `AIRBNB` y tu esquema de desarrollo es `DEV_ANA`. ¿Dónde se crea el objeto y cómo lo referencia otro modelo?

??? success "Ver solución"

    - Se crea en `AIRBNB.DEV_ANA_REPORTING.FULLMOON`: el esquema se concatena al del target y el alias cambia el nombre físico.
    - Otro modelo lo referencia con `{{ ref('mart_fullmoon_reviews') }}`, porque el alias no cambia el nombre lógico.

### 3.11. Ejercicio: refactoriza las dependencias

Este modelo funciona, pero tiene dos problemas. Corrígelo.

```sql
SELECT *
FROM AIRBNB.DEV.DIM_LISTINGS_CLEANSED
WHERE room_type = 'Entire home/apt'
```

??? success "Ver solución"

    ```sql
    SELECT
        listing_id,
        listing_name,
        price
    FROM {{ ref('dim_listings_cleansed') }}
    WHERE room_type = 'Entire home/apt'
    ```

    1. **Nombre físico:** con `ref()` dbt registra la dependencia y lee del esquema del entorno correcto. Escrito a mano, en producción seguiría leyendo de `DEV`.
    2. **`SELECT *` en el resultado:** listar las columnas evita que un cambio en el modelo anterior altere este sin que nadie se entere.

### 3.12. Ejercicio: granularidad

Un compañero quiere calcular el precio medio de los anuncios con este SQL, y le sale mucho más alto de lo esperado. ¿Por qué? ¿Cómo lo arreglarías?

```sql
SELECT AVG(l.price) AS precio_medio
FROM {{ ref('dim_listings_cleansed') }} AS l
JOIN {{ ref('fct_reviews') }} AS r ON r.listing_id = l.listing_id
```

??? success "Ver solución"

    Cada anuncio aparece una vez por cada reseña, así que los anuncios con muchas reseñas pesan más en la media (y los que no tienen reseñas desaparecen por el `JOIN`). Las reseñas no hacen falta para calcular el precio medio:

    ```sql
    SELECT AVG(price) AS precio_medio
    FROM {{ ref('dim_listings_cleansed') }}
    ```

    Si se necesitara algún dato de las reseñas, primero se agregan por `listing_id` (apartado 3.4) y después se unen con un `LEFT JOIN`.

### 3.13. Ejercicio: el linaje

Sin ejecutar nada, ¿qué modelos ejecuta `dbt run --select src_hosts+`? Compruébalo después con `dbt ls`.

??? success "Ver solución"

    `src_hosts`, `dim_hosts_cleansed` y `dim_listings_w_hosts`. Si `src_hosts` es `ephemeral`, no se crea ningún objeto para él: su SQL se incorpora como CTE en `dim_hosts_cleansed`.

## Criterios de aceptación

- [ ] Las tres tablas de origen están declaradas en `sources.yml`.
- [ ] Ningún modelo usa nombres físicos: todos usan `source()` o `ref()`.
- [ ] Los modelos están organizados en las carpetas `src/`, `dim/` y `fct/`.
- [ ] Cada modelo tiene una granularidad definida.
- [ ] `dim_listings_w_hosts` tiene una fila por `listing_id`.
- [ ] Las materializaciones son las esperadas según `dbt_project.yml` y `config()`.
- [ ] Sabes explicar dónde se crea un modelo con `schema` y `alias`.
- [ ] `dbt build --select +dim_listings_w_hosts` termina sin errores.
- [ ] El DAG de **Lineage** muestra las fuentes y los modelos en el orden correcto.

## Resumen de conceptos clave

| Concepto | Descripción |
|---|---|
| Modelo | Fichero `.sql` con un `SELECT` que dbt materializa |
| `source()` | Referencia una tabla de origen declarada en YAML |
| `ref()` | Referencia un modelo, seed o snapshot del proyecto |
| DAG | Grafo de dependencias que construye dbt a partir de `ref()` y `source()` |
| Capas | `src_` → `dim_`/`fct_` → `mart_`, cada una con su responsabilidad |
| Granularidad | Qué representa cada fila; se define antes del join |
| Herencia | La configuración general se aplica a carpetas y modelos; gana la más específica |
| `config()` | Configura un modelo desde su SQL, con la máxima prioridad |
| `schema` | Esquema de destino; por defecto se concatena al del target |
| `alias` | Nombre físico del objeto; no cambia el nombre lógico |
| `generate_schema_name` | Macro que decide el esquema final |
