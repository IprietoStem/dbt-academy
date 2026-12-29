# Semana 05 · Calidad, seeds y snapshots

**Duración:** 6 horas · **Objetivo:** validar los datos y la lógica de los modelos, y conservar el histórico de las entidades.

## Bloque 7. Testing (4 h)

!!! info "Qué vas a aprender"

    - Los tipos de prueba que ofrece dbt y para qué sirve cada uno.
    - Tests genéricos (`unique`, `not_null`, `accepted_values`, `relationships`), singulares y genéricos propios.
    - Unit tests: probar la lógica de un modelo con datos de ejemplo.
    - Configurar la severidad, los umbrales y el almacenamiento de fallos.
    - Comprobar la frescura de las sources.
    - Contratos de datos y constraints en Snowflake.
    - Depurar un test que falla y usar el package `dbt_expectations`.

### Resumen rápido

- Un test de datos es una consulta que devuelve las filas incorrectas: **cero filas significa que pasa**.
- Los genéricos se declaran en YAML; los singulares son ficheros `.sql` en `tests/`.
- Los unit tests prueban la lógica con datos inventados; se ejecutan en desarrollo y en CI.
- `severity`, `warn_if` y `error_if` distinguen avisos de errores; `store_failures` guarda las filas erróneas.
- Los contratos garantizan columnas y tipos; en Snowflake solo `not_null` se aplica realmente.
- Para depurar, ejecuta en Snowflake el SQL compilado del test.

!!! note "Fuentes"

    Contenido basado en los capítulos 4.3–4.4, 7 y 10 de la Guía de aprendizaje de dbt y en la guía interna de dbt Studio y Orchestration. Las plantillas de tests y snapshots están en la [chuleta](../referencia/comandos.md).

!!! note "Dónde se ejecutan los comandos en la formación"

    Todos los comandos de esta semana funcionan directamente desde la barra de comandos de **dbt Studio**, sin crear un job:

    | Comando | En Studio |
    |---|---|
    | `dbt test` | Barra de comandos o **Build > Test** |
    | `dbt build` | Barra de comandos o **Build** |
    | `dbt source freshness` | Barra de comandos |
    | `dbt seed` / `dbt snapshot` | Barra de comandos |
    | Revisar una ejecución anterior | **Invocation History** |

    Orchestration solo hace falta para ejecutar estos comandos de forma programada o desatendida (apartado 8.7).

---

### 7.1. Tipos de prueba en dbt

| Tipo | Qué comprueba | Dónde se define |
|---|---|---|
| Test genérico | Una regla reutilizable sobre una columna o modelo (unicidad, nulos…). | YAML, bajo `data_tests:` |
| Test singular | Una regla específica escrita como consulta SQL. | Fichero `.sql` en `tests/` |
| Unit test | Que la lógica de un modelo produce el resultado esperado con datos inventados. | YAML, bajo `unit_tests:` |
| Contrato | Que el modelo tiene exactamente las columnas y tipos declarados. | YAML, `contract: enforced: true` |
| Source freshness | Que los datos de origen son recientes. | YAML de la source |

La idea común a los tests de datos es sencilla: **un test es una consulta que devuelve las filas que incumplen la regla**. Si devuelve cero filas, pasa; si devuelve alguna, falla.

!!! abstract "Si vienes del ETL clásico"

    En muchos procesos ETL las validaciones son pasos aislados o informes que alguien revisa. En dbt, los tests se declaran junto al modelo, se ejecutan en cada `dbt build` y, si fallan, impiden que se construyan los modelos que dependen del dato erróneo.

---

### 7.2. Tests genéricos

dbt incluye cuatro tests genéricos. Se declaran en un fichero YAML de propiedades:

```yaml title="models/schema.yml (fragmento)"
version: 2

models:
  - name: dim_listings_cleansed
    columns:
      - name: listing_id
        data_tests:
          - unique
          - not_null

      - name: host_id
        data_tests:
          - not_null
          - relationships:
              arguments:
                to: ref('dim_hosts_cleansed')
                field: host_id

      - name: room_type
        data_tests:
          - accepted_values:
              arguments:
                values: ['Entire home/apt', 'Private room', 'Shared room', 'Hotel room']
```

| Test | Falla si… |
|---|---|
| `unique` | Hay valores repetidos en la columna. |
| `not_null` | Hay valores nulos en la columna. |
| `accepted_values` | Aparece un valor que no está en la lista `values`. |
| `relationships` | Hay valores que no existen en la columna `field` del modelo `to` (clave foránea huérfana). |

```bash
dbt test                              # todos los tests
dbt test -s dim_listings_cleansed     # los tests de un modelo
dbt test -s source:airbnb.listings    # los tests de una source
dbt build                             # modelos y tests, en orden
```

!!! note "La clave arguments"

    En las versiones recientes de dbt, los parámetros de un test genérico (`to`, `field`, `values`…) se escriben bajo `arguments:`, y las opciones como `severity` o `where` bajo `config:`. Verás proyectos antiguos que los ponen directamente bajo el nombre del test y que usan `tests:` en lugar de `data_tests:`. Siguen funcionando, pero generan avisos de deprecación: usa la forma nueva en código nuevo.

!!! tip "Dbt build es más seguro que run + test"

    `dbt build` ejecuta cada modelo y, a continuación, sus tests. Si un test con severidad `error` falla, los modelos que dependen de él se omiten. Con `dbt run` seguido de `dbt test`, el dato erróneo ya habría llegado a los marts.

---

### 7.3. Tests singulares

Cuando una regla es específica de un caso, se escribe como un `SELECT` en un fichero de la carpeta `tests/`. El test devuelve las filas incorrectas:

```sql title="tests/dim_listings_minimum_nights.sql"
SELECT *
FROM {{ ref('dim_listings_cleansed') }}
WHERE minimum_nights < 1
LIMIT 10
```

```sql title="tests/consistent_created_at.sql"
-- Ninguna reseña puede ser anterior a la creación del alojamiento
SELECT *
FROM {{ ref('dim_listings_cleansed') }} l
INNER JOIN {{ ref('fct_reviews') }} r
    USING (listing_id)
WHERE l.created_at > r.review_date
```

```bash
dbt test -s dim_listings_minimum_nights   # un test concreto, por su nombre
```

---

### 7.4. Tests genéricos propios

Cuando una regla se repite en varios modelos, conviértela en un test genérico. Se escribe como una macro especial, con `{% test %}`, en `tests/generic/` (o en `macros/`). Recibe siempre `model` y, si se aplica a una columna, `column_name`:

```sql title="tests/generic/positive_values.sql"
{% test positive_values(model, column_name) %}
    SELECT *
    FROM {{ model }}
    WHERE {{ column_name }} <= 0
{% endtest %}
```

```yaml
      - name: minimum_nights
        data_tests:
          - positive_values
```

#### Tests con parámetros

Los argumentos adicionales se convierten en parámetros. Este test comprueba que un modelo tiene un mínimo de filas y, por defecto, solo avisa:

```sql title="tests/generic/minimum_row_count.sql"
{% test minimum_row_count(model, min_row_count) %}
    {{ config(severity = 'warn') }}
    SELECT COUNT(*) AS cnt
    FROM {{ model }}
    HAVING COUNT(*) < {{ min_row_count }}
{% endtest %}
```

Al usarlo, la configuración del YAML tiene prioridad sobre la del test:

```yaml title="models/schema.yml"
  - name: dim_listings_cleansed
    data_tests:
      - minimum_row_count:
          arguments:
            min_row_count: 1000
          config:
            severity: error
```

---

### 7.5. Unit tests

Los tests de datos comprueban los datos reales. Los **unit tests** comprueban otra cosa: que **la lógica del modelo** es correcta, usando unas pocas filas de entrada inventadas y el resultado esperado. Son ideales para lógica delicada: fechas, `CASE` complejos, expresiones regulares o funciones de ventana.

Este unit test del curso comprueba que `mart_fullmoon_reviews` marca como luna llena las reseñas del día siguiente a la luna llena:

```yaml title="models/mart/unit_tests.yml"
unit_tests:
  - name: unittest_fullmoon_matcher
    model: mart_fullmoon_reviews
    given:
      - input: ref('fct_reviews')
        rows:
          - {review_date: '2025-01-13'}
          - {review_date: '2025-01-14'}
          - {review_date: '2025-01-15'}
      - input: ref('seed_full_moon_dates')
        rows:
          - {full_moon_date: '2025-01-14'}
    expect:
      rows:
        - {review_date: '2025-01-13', is_full_moon: "not full moon"}
        - {review_date: '2025-01-14', is_full_moon: "not full moon"}
        - {review_date: '2025-01-15', is_full_moon: "full moon"}
```

| Elemento | Significado |
|---|---|
| `model` | El modelo cuya lógica se prueba. |
| `given` | Una entrada por cada `ref()` o `source()` del modelo, con sus filas de ejemplo. Solo hace falta indicar las columnas que importan. |
| `expect` | Las filas que debe producir el modelo (solo las columnas que se quieren comprobar). |
| `format` | `dict` (por defecto), `csv` o `sql`, para escribir las filas. |
| `overrides` | Valores fijos para macros o variables, por ejemplo `is_incremental`. |

```bash
dbt test -s test_type:unit           # solo los unit tests
dbt test -s mart_fullmoon_reviews    # tests de datos y unit tests del modelo
```

!!! warning "Los modelos de entrada deben existir"

    Para ejecutar un unit test, dbt necesita conocer las columnas de los modelos de entrada, así que deben existir en el warehouse. En un entorno nuevo, créalos antes, vacíos y rápido, con `dbt run -s +mart_fullmoon_reviews --empty`.

!!! tip "Unit tests en CI, no en producción"

    Los unit tests validan código, no datos, así que basta con ejecutarlos en desarrollo y en el job de CI de las pull requests. En el job de producción, exclúyelos con `dbt build --exclude-resource-type unit_test`.

---

### 7.6. Configurar los tests

Cualquier test admite configuración bajo `config:`:

```yaml
      - name: price
        data_tests:
          - dbt_expectations.expect_column_max_to_be_between:
              arguments:
                max_value: 5000
              config:
                severity: warn
```

| Opción | Para qué |
|---|---|
| `severity` | `error` (por defecto): el test falla y detiene los modelos dependientes. `warn`: solo avisa. |
| `warn_if`, `error_if` | Umbrales sobre el número de filas erróneas, por ejemplo `error_if: ">100"`, `warn_if: ">0"`. |
| `where` | Aplica el test solo a un subconjunto: `where: "created_at >= '2024-01-01'"`. |
| `limit` | Máximo de filas erróneas a devolver. |
| `store_failures` | Guarda las filas erróneas en una tabla para analizarlas. |
| `name` | Nombre personalizado para el test (útil para seleccionarlo). |
| `enabled`, `tags` | Desactivar o etiquetar tests, como cualquier recurso. |

#### Warning frente a error

Una buena regla práctica:

- **error** para todo lo que haría que los datos fueran incorrectos: claves duplicadas, claves huérfanas en hechos.
- **warning** para anomalías que conviene revisar, pero que no deben parar el proceso: un precio máximo inusual, una caída de volumen moderada.

Con `warn_if` y `error_if` se combinan ambos: avisar a partir de 1 fila y fallar a partir de 100.

#### Guardar los fallos

El proyecto del curso guarda los fallos de todos los tests en su propio esquema:

```yaml title="dbt_project.yml"
data_tests:
  +store_failures: true
  +schema: _test_failures
```

Cada test que falla deja sus filas en una tabla del esquema `DEV__TEST_FAILURES` (el esquema del target concatenado con `_test_failures`), que puedes consultar directamente en Snowflake.

!!! warning "Protección de datos"

    `store_failures` copia filas reales a otra tabla. Si el modelo contiene datos personales, revisa los permisos de ese esquema o limita la configuración a los tests que lo necesiten.

---

### 7.7. Source freshness

Construir el proyecto con datos de hace tres días porque la ingesta falló es un error silencioso clásico. La **source freshness** lo evita: dbt consulta la marca temporal más reciente de una tabla y la compara con unos umbrales.

```yaml title="models/sources.yml (tabla reviews)"
sources:
  - name: airbnb
    schema: raw
    tables:
      - name: reviews
        identifier: raw_reviews
        config:
          loaded_at_field: date      # columna con la fecha de carga
          freshness:
            warn_after: {count: 1, period: hour}
            error_after: {count: 24, period: hour}
```

```bash
dbt source freshness
```

| Estado | Significado |
|---|---|
| `PASS` | Los datos son más recientes que `warn_after`. |
| `WARN STALE` | Superan `warn_after` pero no `error_after`. El comando termina bien. |
| `ERROR STALE` | Superan `error_after`. El comando termina con error. |
| `RUNTIME ERROR` | No se pudo consultar, por ejemplo porque la columna no existe. |

Con los datos del curso el resultado será `ERROR STALE`, porque las reseñas son antiguas. Es lo esperado: en un proyecto real, el job ejecuta `dbt source freshness` antes de `dbt build` y, si falla, avisa al equipo en lugar de construir con datos viejos.

En un job de Orchestration, la comprobación se activa con la opción **Run source freshness** o añadiendo `dbt source freshness` como primer comando.

!!! note "Dónde va la configuración de frescura"

    En las versiones recientes, `freshness` y `loaded_at_field` se escriben dentro de `config:`, como en el ejemplo. En proyectos antiguos los verás directamente bajo la tabla; esa sintaxis sigue funcionando, pero genera avisos de deprecación. La frescura también puede declararse a nivel de source para que la hereden todas sus tablas.

---

### 7.8. Contratos y constraints

Un **contrato** garantiza la «forma» de un modelo: qué columnas tiene y de qué tipo. Si el SQL produce otras columnas o tipos distintos, dbt falla **antes** de crear el objeto. Es fundamental en los modelos que consumen otros equipos o herramientas.

```yaml title="models/schema.yml (fragmento)"
  - name: dim_hosts_cleansed
    config:
      contract:
        enforced: true
    columns:
      - name: host_id
        data_type: integer
        constraints:
          - type: not_null
        data_tests:
          - unique
      - name: host_name
        data_type: string
        constraints:
          - type: not_null
      - name: is_superhost
        data_type: string
      - name: created_at
        data_type: timestamp
      - name: updated_at
        data_type: timestamp
```

Las constraints se añaden al DDL de la tabla. Cada warehouse aplica las que soporta:

| Constraint | ¿La hace cumplir Snowflake? |
|---|---|
| `not_null` | **Sí.** La inserción falla si llega un nulo. |
| `primary_key`, `unique`, `foreign_key` | **No.** Se crean como metadatos, pero no impiden duplicados. Mantén los tests `unique` y `relationships`. |
| `check` | No está soportada en Snowflake. |

!!! warning "Contratos y materialización"

    Los contratos no funcionan con modelos `ephemeral`, y las constraints solo se aplican a tablas e incrementales. Por eso el curso cambia `dim_hosts_cleansed` a `materialized='table'` al añadirle el contrato.

---

### 7.9. Tests con dbt_expectations

El package `dbt_expectations` traslada a dbt el catálogo de reglas de la librería Great Expectations. Se instala como cualquier package (semana 04):

```yaml title="packages.yml"
packages:
  - package: metaplane/dbt_expectations
    version: 0.10.10
```

Estos son los tests que usa el proyecto del curso:

```yaml title="models/schema.yml (fragmento)"
  - name: dim_listings_w_hosts
    data_tests:
      - dbt_expectations.expect_table_row_count_to_equal_other_table:
          arguments:
            compare_model: source('airbnb', 'listings')
    columns:
      - name: price
        data_tests:
          - dbt_expectations.expect_column_values_to_be_of_type:
              arguments:
                column_type: number
          - dbt_expectations.expect_column_quantile_values_to_be_between:
              arguments:
                quantile: .99
                min_value: 50
                max_value: 500
```

| Test | Comprueba |
|---|---|
| `expect_table_row_count_to_equal_other_table` | Que un join no ha perdido ni duplicado filas. |
| `expect_column_values_to_be_between` | Rangos válidos (edades, precios, porcentajes). |
| `expect_column_values_to_match_regex` | Formatos (correos, códigos, importes como texto). |
| `expect_column_distinct_count_to_equal` | Número esperado de valores distintos. |
| `expect_row_values_to_have_recent_data` | Que hay datos recientes en un modelo. |
| `expect_compound_columns_to_be_unique` | Unicidad de una combinación de columnas. |

!!! note "Más allá de los tests"

    Para ver la evolución de los tests en el tiempo, detectar anomalías de volumen y recibir alertas existen herramientas de observabilidad como Elementary.

---

### 7.10. Depurar un test y estrategia de testing

#### Depurar un test que falla

1. **Lee el mensaje.** dbt indica el nombre del test, el número de filas erróneas y la ruta del SQL compilado.
2. **Abre el SQL compilado** del test. En dbt Studio, búscalo en el detalle de la ejecución dentro de **Invocation History**; en dbt Core, en `target/compiled/airbnb/models/schema.yml/<nombre_del_test>.sql`.
3. **Ejecútalo en Snowflake** y analiza las filas que devuelve. Es la forma más directa de entender el fallo.
4. Si usas `store_failures`, **consulta la tabla de fallos** en lugar de reejecutar.
5. **Corrige el dato o la regla.** No relajes un test (ni lo pases a `warn`) sin entender por qué falla.

```text
Failure in test unique_dim_listings_cleansed_listing_id
  Got 2 results, configured to fail if != 0
  compiled code at target/compiled/airbnb/models/schema.yml/unique_dim_lis...
```

#### Qué probar en cada capa

| Capa | Tests recomendados |
|---|---|
| Sources | Freshness; `unique` y `not_null` en la clave; tests de formato si el origen es poco fiable. |
| src | Normalmente ninguno adicional: heredan la calidad de las sources. |
| dim / fct | `unique` y `not_null` en la clave primaria (siempre); `relationships` hacia las dimensiones; `accepted_values` en códigos. |
| mart | Reglas de negocio (tests singulares); contratos si los consume otro equipo o la BI. |
| Lógica compleja | Unit tests en los modelos con `CASE`, fechas o expresiones regulares delicadas. |

!!! note "Nota"

    `dbt build` coordina construcción y validación según el DAG, pero **no revierte** automáticamente lo que ya se ha construido si un test falla después.

---

## Bloque 8. Seeds y snapshots (2 h)

### 8.1. Seeds

Un **seed** es un fichero CSV dentro de la carpeta `seeds/` que dbt carga como tabla con el comando `dbt seed`. Al estar en el repositorio, queda versionado y revisado como el resto del código.

En el proyecto del curso se usa un seed con las fechas de luna llena:

```text title="seeds/seed_full_moon_dates.csv (primeras líneas)"
full_moon_date
2009-01-11
2009-02-09
2009-03-11
```

```bash
dbt seed
```

dbt crea la tabla `AIRBNB.DEV.SEED_FULL_MOON_DATES` deduciendo el tipo de cada columna. Si la inferencia no es la que quieres, fija los tipos en `dbt_project.yml`:

```yaml title="dbt_project.yml"
seeds:
  airbnb:
    seed_full_moon_dates:
      +column_types:
        full_moon_date: date
```

Los seeds se referencian como cualquier modelo, con `ref()`:

```sql title="models/mart/mart_fullmoon_reviews.sql"
{{ config(materialized = 'table') }}

WITH fct_reviews AS (
    SELECT * FROM {{ ref('fct_reviews') }}
),
full_moon_dates AS (
    SELECT * FROM {{ ref('seed_full_moon_dates') }}
)
SELECT
    r.*,
    CASE
        WHEN fm.full_moon_date IS NULL THEN 'not full moon'
        ELSE 'full moon'
    END AS is_full_moon
FROM fct_reviews r
LEFT JOIN full_moon_dates fm
    ON TO_DATE(r.review_date) = DATEADD(DAY, 1, fm.full_moon_date)
```

#### Cuándo usar un seed y cuándo no

| Buen uso de un seed | Mal uso de un seed |
|---|---|
| Listas de códigos y descripciones (países, canales, motivos de baja). | Datos de negocio o grandes volúmenes (más de unos miles de filas). |
| Mapeos que define el equipo (tipo de habitación a categoría). | Datos que cambian a diario o que vienen de un sistema origen. |
| Calendarios pequeños o fechas especiales. | Datos sensibles o personales: quedarían en Git. |
| Datos de ejemplo para tests y demostraciones. | Sustituir un proceso de ingesta. |

---

### 8.2. Snapshots: guardar el histórico

Muchos sistemas origen solo guardan el **estado actual** de cada registro. Si un anfitrión cambia el mínimo de noches de su alojamiento de 2 a 30, la tabla `raw_listings` pasa a tener 30 y el valor anterior se pierde.

La solución clásica es una dimensión lentamente cambiante de tipo 2 (**SCD2**): cada vez que un registro cambia, se cierra la versión anterior y se inserta una nueva, con fechas de validez. dbt la implementa con los **snapshots**.

```yaml title="snapshots/raw_listings_snapshot.yml"
snapshots:
  - name: scd_raw_listings
    relation: source('airbnb', 'listings')
    config:
      unique_key: id
      strategy: timestamp
      updated_at: updated_at
      hard_deletes: invalidate
```

| Opción | Significado |
|---|---|
| `name` | Nombre de la tabla de snapshot que creará dbt. |
| `relation` | De dónde se toman los datos: una `source()` o un `ref()`. |
| `unique_key` | Clave que identifica cada registro (puede ser una lista de columnas). |
| `strategy` | Cómo se detectan los cambios: `timestamp` o `check`. |
| `updated_at` | Con `timestamp`: columna con la fecha de última modificación. |
| `check_cols` | Con `check`: columnas a comparar, o `all`. |
| `hard_deletes` | Qué hacer con los registros que desaparecen del origen. |

```bash
dbt snapshot
```

La primera ejecución crea la tabla `AIRBNB.DEV.SCD_RAW_LISTINGS` con una copia de todos los registros. Las siguientes comparan el origen con la tabla y registran los cambios. `dbt build` también ejecuta los snapshots.

!!! abstract "Si vienes del ETL clásico"

    Casi todas las herramientas ETL tienen un componente de SCD tipo 2 que compara origen y destino y genera los `UPDATE` e `INSERT`. Un snapshot hace exactamente eso, con unas pocas líneas de YAML.

!!! note "La sintaxis antigua"

    En proyectos anteriores a dbt 1.9 verás snapshots definidos como ficheros `.sql` con un bloque `{% snapshot %} ... {% endsnapshot %}`. Siguen funcionando, pero la sintaxis YAML es la recomendada para proyectos nuevos.

---

### 8.3. Estrategias para detectar cambios

| Estrategia | Cómo detecta el cambio | Cuándo usarla |
|---|---|---|
| `timestamp` | El valor de `updated_at` es más reciente que el guardado. | El origen tiene una columna fiable de última modificación. **Preferible.** |
| `check` | Compara los valores de las columnas de `check_cols`. | No hay columna de modificación fiable. Más costosa. |

```yaml title="Ejemplo con la estrategia check"
snapshots:
  - name: scd_raw_hosts_check
    relation: source('airbnb', 'hosts')
    config:
      unique_key: id
      strategy: check
      check_cols: ['name', 'is_superhost']
```

---

### 8.4. Las columnas del snapshot

Además de las columnas del origen, dbt añade estas:

| Columna | Significado |
|---|---|
| `dbt_scd_id` | Identificador único de cada versión del registro. |
| `dbt_updated_at` | Valor de `updated_at` (o momento de la detección) de esa versión. |
| `dbt_valid_from` | Desde cuándo es válida la versión. |
| `dbt_valid_to` | Hasta cuándo fue válida. **Nulo en la versión vigente.** |
| `dbt_is_deleted` | Solo con `hard_deletes: new_record`: indica si el registro se borró. |

#### Ejemplo: un cambio de noches mínimas

En un entorno de pruebas, simula un cambio en el origen y vuelve a ejecutar el snapshot:

```sql
UPDATE AIRBNB.RAW.RAW_LISTINGS
SET minimum_nights = 30,
    updated_at = CURRENT_TIMESTAMP()
WHERE id = 3176;
```

```bash
dbt snapshot
```

```sql
SELECT id, minimum_nights, dbt_valid_from, dbt_valid_to
FROM AIRBNB.DEV.SCD_RAW_LISTINGS
WHERE id = 3176;
```

| id | minimum_nights | dbt_valid_from | dbt_valid_to |
|---|---|---|---|
| 3176 | 62 | 2009-06-05 21:34:42 | 2026-12-04 10:15:03 |
| 3176 | 30 | 2026-12-04 10:15:03 | *(nulo)* |

*Valores ilustrativos.*

- Versión vigente de cada alojamiento: `WHERE dbt_valid_to IS NULL`.
- Estado en una fecha concreta: `WHERE '2024-01-01' >= dbt_valid_from AND ('2024-01-01' < dbt_valid_to OR dbt_valid_to IS NULL)`.

!!! tip "Consejo"

    Si prefieres una fecha lejana en lugar de nulo para la versión vigente (útil para filtrar con `BETWEEN`), configura `dbt_valid_to_current: "to_date('9999-12-31')"`.

---

### 8.5. Registros borrados en el origen

¿Qué pasa si un alojamiento desaparece de `raw_listings`? Lo decide `hard_deletes`:

| Valor | Comportamiento |
|---|---|
| `ignore` (por defecto) | No hace nada: la última versión sigue vigente para siempre. |
| `invalidate` | Cierra la versión vigente rellenando `dbt_valid_to`. Es lo que usa el curso. |
| `new_record` | Cierra la versión y añade una nueva fila con `dbt_is_deleted = 'True'`, para dejar constancia explícita del borrado. |

!!! warning "Los borrados solo se detectan con cargas completas"

    Para detectar que un registro ha desaparecido, el origen debe contener **todos** los registros vigentes. Si la tabla raw solo recibe los cambios del día (carga incremental), cualquier opción distinta de `ignore` cerraría por error todos los registros que no han cambiado.

---

### 8.6. Buenas prácticas con snapshots

- **Hazlo sobre las sources**, lo más cerca posible del dato original y con la relación completa. Si haces el snapshot de un modelo transformado y cambias la transformación, el histórico quedará inconsistente.
- **Ejecútalo con frecuencia**, al menos con la misma frecuencia con la que cambian los datos. Los cambios intermedios entre dos ejecuciones se pierden.
- **No se puede regenerar.** Un snapshot es la única copia de la historia: no hay `--full-refresh`. Protege su esquema, evita borrarlo y considera `transient: false` para que tenga Time Travel y Fail-safe en Snowflake.
- **Construye modelos encima.** Los usuarios no deberían consultar el snapshot directamente, sino una dimensión (por ejemplo, `dim_listings_history`) construida con `ref('scd_raw_listings')`.

---

### 8.7. Automatizar la calidad con Orchestration

Desde Studio ejecutamos tests, seeds y snapshots a mano mientras desarrollamos. Para que la frescura, los snapshots y los tests se ejecuten solos cada día, se crea un **Deploy job** en Orchestration con los comandos en orden:

```bash
dbt source freshness
dbt snapshot
dbt run
dbt test
```

Los comandos se ejecutan de forma secuencial, en el orden del job. También se puede limitar el job a modelos concretos:

```bash
dbt run --select dim_hosts_cleansed
dbt test --select dim_hosts_cleansed
```

| Característica | Studio | Orchestration |
|---|---|---|
| Ejecución manual | Sí | Sí |
| Programación automática | No | Sí |
| Ejecución desatendida | No | Sí |
| Código utilizado | Ficheros guardados en el IDE | Código de la rama Git configurada |

!!! warning "El job no ve tus cambios locales"

    Un job usa el entorno de *Deployment* y el código de la rama Git configurada. Un test o un snapshot que solo existe en tu IDE no se ejecutará hasta que se haga commit y push a esa rama.

!!! tip "Coste en Snowflake"

    Crear entornos y jobs no consume créditos por sí mismo, pero cada ejecución sí. Ajusta la frecuencia del job a la frecuencia real de los datos y evita reconstrucciones que no aporten valor. Recuerda que un snapshot debe ejecutarse al menos con la misma frecuencia con la que cambia el origen.

Los jobs, los entornos de despliegue y el CI se ven en detalle en la [semana 07](semana-07.md) y en [Jobs y CI/CD en dbt Cloud](../dbt-cloud/jobs.md).

---

## Práctica y aceptación

### Objetivo

Añadir controles de calidad al proyecto, cargar un seed y conservar el histórico de una entidad con un snapshot.

### Práctica guiada

Implementa en tu esquema de desarrollo:

1. Los cuatro tests genéricos básicos.
2. Un test singular.
3. Un test genérico propio.
4. Dos unit tests.
5. La frescura de una source.
6. Un contrato.
7. Un seed.
8. Un snapshot.

Después, **en un entorno de pruebas**, introduce duplicados y cambios en los datos de origen. Comprueba que los tests fallan cuando corresponde y que el snapshot conserva las versiones observadas.

### 7.11. Ejercicio: tests de los anfitriones

Añade a `dim_hosts_cleansed` estos tests: `host_id` único y no nulo, `host_name` no nulo e `is_superhost` con valores aceptados `t` y `f`. Ejecuta solo los tests de ese modelo.

??? success "Ver solución"

    ```yaml title="models/schema.yml"
      - name: dim_hosts_cleansed
        columns:
          - name: host_id
            data_tests: [unique, not_null]
          - name: host_name
            data_tests: [not_null]
          - name: is_superhost
            data_tests:
              - accepted_values:
                  arguments:
                    values: ['t', 'f']
    ```

    ```bash
    dbt test -s dim_hosts_cleansed
    ```

### 7.12. Ejercicio: un test singular

Escribe un test singular que falle si algún alojamiento de `dim_listings_w_hosts` tiene un precio mayor que 10 veces el precio medio de su tipo de habitación.

??? success "Ver solución"

    ```sql title="tests/price_outliers_by_room_type.sql"
    WITH stats AS (
        SELECT room_type, AVG(price) AS avg_price
        FROM {{ ref('dim_listings_w_hosts') }}
        GROUP BY room_type
    )
    SELECT l.listing_id, l.room_type, l.price, s.avg_price
    FROM {{ ref('dim_listings_w_hosts') }} l
    INNER JOIN stats s
        USING (room_type)
    WHERE l.price > 10 * s.avg_price
    ```

    Devuelve los alojamientos que incumplen la regla. Si la regla es una anomalía a revisar y no un error, configura el test con `severity: warn`.

### 7.13. Ejercicio: unit test de la limpieza de noches

Escribe un unit test para `dim_listings_cleansed` con dos alojamientos de entrada: uno con `minimum_nights = 0` y precio `'$100.00'`, y otro con `minimum_nights = 3` y precio `'$75.50'`. Comprueba que las noches mínimas quedan en 1 y 3 y que los precios se convierten en 100.00 y 75.50.

**Pregunta extra:** ¿qué pasaría con un precio `'$1,250.00'`?

??? success "Ver solución"

    ```yaml title="models/dim/unit_tests.yml"
    unit_tests:
      - name: unittest_listings_cleansing
        model: dim_listings_cleansed
        given:
          - input: ref('src_listings')
            rows:
              - {listing_id: 1, minimum_nights: 0, price_str: '$100.00'}
              - {listing_id: 2, minimum_nights: 3, price_str: '$75.50'}
        expect:
          rows:
            - {listing_id: 1, minimum_nights: 1, price: 100.00}
            - {listing_id: 2, minimum_nights: 3, price: 75.50}
    ```

    Con `'$1,250.00'`, quitar solo el `$` deja `1,250.00`, y la conversión a número falla por la coma. Habría que eliminarla también: `REPLACE(REPLACE(price_str, '$'), ',')`. Este caso es exactamente el tipo de error que un unit test ayuda a descubrir.

### 7.14. Ejercicio: avisar antes de fallar

Configura el test `not_null` de `reviewer_name` en `fct_reviews` para que avise si hay alguna fila con nulo y solo falle si hay más de 50.

??? success "Ver solución"

    ```yaml title="models/schema.yml"
      - name: fct_reviews
        columns:
          - name: reviewer_name
            data_tests:
              - not_null:
                  config:
                    warn_if: ">0"
                    error_if: ">50"
    ```

### 7.15. Ejercicio: un test genérico con parámetro

Crea un test genérico `not_older_than(model, column_name, days)` que falle si el valor máximo de la columna tiene más de `days` días de antigüedad. Aplícalo a `review_date` en `fct_reviews` con 30 días y severidad `warn`.

??? success "Ver solución"

    ```sql title="tests/generic/not_older_than.sql"
    {% test not_older_than(model, column_name, days) %}
        SELECT MAX({{ column_name }}) AS ultimo_valor
        FROM {{ model }}
        HAVING MAX({{ column_name }}) < DATEADD(day, -{{ days }}, CURRENT_TIMESTAMP())
    {% endtest %}
    ```

    ```yaml title="models/schema.yml"
          - name: review_date
            data_tests:
              - not_older_than:
                  arguments:
                    days: 30
                  config:
                    severity: warn
    ```

    Ojo: si la tabla está vacía, `MAX` devuelve nulo y el test pasa. Para detectar tablas vacías, combínalo con `minimum_row_count`.

### 8.8. Ejercicio: frescura y seed

1. Configura la frescura de la tabla `listings` usando `updated_at`: aviso si los datos tienen más de 1 día y error si tienen más de 7. ¿Qué comando usarías para comprobar solo esa tabla?
2. Crea un seed `seed_room_types.csv` con las columnas `room_type` y `room_type_es` para los cuatro tipos de habitación y escribe la consulta que lo uniría con `src_listings`.

??? success "Ver solución"

    ```yaml title="models/sources.yml"
          - name: listings
            identifier: raw_listings
            config:
              loaded_at_field: updated_at
              freshness:
                warn_after: {count: 1, period: day}
                error_after: {count: 7, period: day}
    ```

    ```bash
    dbt source freshness -s source:airbnb.listings
    ```

    ```text title="seeds/seed_room_types.csv"
    room_type,room_type_es
    Entire home/apt,Alojamiento entero
    Private room,Habitación privada
    Shared room,Habitación compartida
    Hotel room,Habitación de hotel
    ```

    ```sql
    SELECT
        l.*,
        rt.room_type_es
    FROM {{ ref('src_listings') }} l
    LEFT JOIN {{ ref('seed_room_types') }} rt
        USING (room_type)
    ```

### 8.9. Ejercicio: snapshot de los anfitriones

Crea un snapshot `scd_raw_hosts` sobre la source `hosts`, con la estrategia `timestamp` y `hard_deletes: invalidate`. Ejecútalo, cambia a `t` el valor `is_superhost` de un anfitrión que no lo sea (actualizando también `updated_at`) y comprueba el resultado.

??? success "Ver solución"

    ```yaml title="snapshots/raw_hosts_snapshot.yml"
    snapshots:
      - name: scd_raw_hosts
        relation: source('airbnb', 'hosts')
        config:
          unique_key: id
          strategy: timestamp
          updated_at: updated_at
          hard_deletes: invalidate
    ```

    En un entorno de pruebas:

    ```sql
    UPDATE AIRBNB.RAW.RAW_HOSTS
    SET is_superhost = 't', updated_at = CURRENT_TIMESTAMP()
    WHERE id = <id_de_un_anfitrion_con_f>;
    ```

    Tras `dbt snapshot`, ese anfitrión tiene dos filas en `SCD_RAW_HOSTS`: la antigua con `is_superhost = 'f'` y `dbt_valid_to` relleno, y la nueva con `'t'` y `dbt_valid_to` nulo.

### 8.10. Ejercicio: el estado en una fecha

Escribe una consulta sobre `scd_raw_listings` que devuelva el precio que tenía cada alojamiento el 1 de enero de 2025.

??? success "Ver solución"

    ```sql
    SELECT id, price
    FROM {{ ref('scd_raw_listings') }}
    WHERE '2025-01-01' >= dbt_valid_from
      AND ('2025-01-01' < dbt_valid_to OR dbt_valid_to IS NULL)
    ```

    Fuera de un modelo dbt, sustituye el `ref()` por el nombre completo: `AIRBNB.DEV.SCD_RAW_LISTINGS`.

### 8.11. Ejercicio: ¿qué opción de borrado?

Elige el valor de `hard_deletes` para cada caso:

1. La tabla raw de alojamientos se recarga entera cada noche, y negocio quiere saber cuándo se dio de baja cada alojamiento.
2. La tabla raw de reviews solo recibe las reviews nuevas o modificadas en el día.
3. La tabla raw de anfitriones se recarga entera; basta con que los dados de baja dejen de aparecer como vigentes.

??? success "Ver solución"

    1. **`new_record`**: la carga es completa y se quiere una fila explícita que indique el borrado.
    2. **`ignore`**: la carga es incremental. Cualquier otra opción cerraría por error todas las reviews que no cambiaron ese día.
    3. **`invalidate`**: la carga es completa y basta con cerrar la versión vigente.

---

## Criterios de aceptación

La práctica se considera completada cuando:

- [ ] Las claves primarias tienen los tests `unique` y `not_null`.
- [ ] Hay tests `relationships` y `accepted_values` donde corresponde.
- [ ] Existe al menos un test singular y un test genérico propio.
- [ ] Hay dos unit tests que se ejecutan con `dbt test -s test_type:unit`.
- [ ] Sé configurar `severity`, `warn_if` y `error_if`.
- [ ] La frescura de al menos una source está configurada y comprobada.
- [ ] Un modelo tiene un contrato y sé qué constraints aplica Snowflake.
- [ ] He cargado un seed y lo uso con `ref()`.
- [ ] Un snapshot conserva las versiones de un registro modificado.
- [ ] Sé depurar un test que falla a partir de su SQL compilado.

---

## Resumen de conceptos clave

| Concepto | Descripción |
|---|---|
| Test de datos | Consulta que devuelve las filas que incumplen una regla. |
| Test genérico | Regla reutilizable declarada en YAML (`unique`, `not_null`…). |
| Test singular | Consulta SQL específica en la carpeta `tests/`. |
| Test genérico propio | Macro `{% test %}` reutilizable con parámetros. |
| Unit test | Prueba de la lógica de un modelo con datos inventados. |
| `severity` | `error` detiene los modelos dependientes; `warn` solo avisa. |
| `store_failures` | Guarda las filas erróneas en una tabla. |
| Source freshness | Comprueba que los datos de origen son recientes. |
| Contrato | Garantiza las columnas y tipos de un modelo. |
| Constraint | Restricción en el DDL; en Snowflake solo se aplica `not_null`. |
| `dbt_expectations` | Package con tests avanzados de calidad. |
| Seed | CSV pequeño y versionado que se carga con `dbt seed`. |
| Snapshot | Tabla con el histórico de cambios (SCD tipo 2). |
| `hard_deletes` | Qué hacer con los registros que desaparecen del origen. |

**Idea principal:** que un modelo se construya sin errores no significa que el dato sea correcto. Los tests, la frescura y los contratos lo comprueban en cada ejecución, y los snapshots conservan una historia que, si no se guarda, se pierde para siempre.
