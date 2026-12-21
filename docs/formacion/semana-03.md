# Semana 03 · Materializaciones e incrementales

**Duración:** 6 horas · **Objetivo:** elegir materializaciones y procesar cambios sin duplicados ni pérdida de información.

## Bloque 4. Materializaciones (3 h)

> **ℹ️ Qué vas a aprender**
>
> - Qué es una materialización y cuáles se utilizan en Snowflake.
> - Cuándo elegir `view`, `table` o `ephemeral`.
> - Cómo funcionan los incrementales, sus estrategias y los cambios de esquema.
> - Qué aporta `microbatch` y cuándo usar `dynamic_table`.

### Resumen rápido

- La materialización determina si dbt genera una vista, tabla, operaciones incrementales o una CTE.
- `ephemeral` no crea un objeto consultable en Snowflake.
- Los incrementales utilizan `is_incremental()` y `{{ this }}` para filtrar datos, cuando se diseña un filtro explícito.
- Para `merge`, define una `unique_key` estable y comprueba su unicidad.
- `microbatch` permite trabajar por intervalos temporales.

## 4.1. Qué es una materialización

Una materialización indica **cómo convierte dbt el `SELECT` de un modelo en un resultado en Snowflake**. El SQL de negocio puede ser el mismo, pero cambia la forma de crearlo o actualizarlo.

| Materialización | Qué crea dbt | Operación simplificada |
|---|---|---|
| `view` | Vista | `CREATE VIEW ... AS SELECT ...` |
| `table` | Tabla física reconstruida en cada ejecución | `CREATE TABLE ... AS SELECT ...` |
| `incremental` | Tabla actualizada por lotes de filas | `MERGE` o `INSERT` |
| `ephemeral` | No crea objeto independiente | SQL incorporado como CTE |
| `dynamic_table` | Tabla con refresco gestionado por Snowflake | `CREATE DYNAMIC TABLE ...` |

## 4.2. View, table y ephemeral

### 4.2.1. View

Una **vista** almacena la consulta, no sus resultados. Cada lectura ejecuta el SQL subyacente. Es adecuada para modelos ligeros y staging, pero una cadena de vistas complejas puede encarecer las consultas.

```sql
{{ config(materialized='view') }}
SELECT * FROM {{ ref('stg_orders') }}
```

### 4.2.2. Table

Una **tabla** almacena físicamente el resultado. dbt la reconstruye en cada ejecución ordinaria. Conviene para dimensiones y marts consultados frecuentemente.

```sql
{{ config(materialized='table') }}
SELECT * FROM {{ ref('stg_orders') }}
```

> **📝 Nota: tablas transitorias en Snowflake**
>
> dbt-snowflake crea habitualmente tablas *transient* por defecto. No disponen de *Fail-safe* y tienen una retención de *Time Travel* más limitada. Si necesitas una tabla permanente, evalúa `transient: false` y las políticas de recuperación.

### 4.2.3. Ephemeral

Un modelo **ephemeral** no crea una tabla ni una vista. dbt inserta su SQL como una CTE dentro de los modelos que lo referencian.

```yaml
# dbt_project.yml
models:
  airbnb:
    src:
      +materialized: ephemeral
```

Por ejemplo, al compilar un modelo que depende de `src_listings`, puede aparecer:

```sql
WITH __dbt__cte__src_listings AS (
    SELECT id AS listing_id, name
    FROM AIRBNB.RAW.RAW_LISTINGS
),
src_listings AS (
    SELECT * FROM __dbt__cte__src_listings
)
SELECT * FROM src_listings
```

**Úsala** para pasos intermedios pequeños. **Evítala** cuando muchos modelos reutilizan lógica costosa o necesites consultar el resultado directamente.

> **⚠️ Atención: objetos antiguos**
>
> Al pasar de `view` a `ephemeral`, la vista anterior puede permanecer en Snowflake. Comprueba que no se usa antes de eliminarla. Ejemplo, solo en un entorno de pruebas: `DROP VIEW AIRBNB.DEV.SRC_LISTINGS;`.

## 4.3. Modelos incrementales

Un modelo **incremental** evita reconstruir siempre toda una tabla grande. En la primera ejecución crea el destino y en las siguientes puede seleccionar únicamente registros nuevos o modificados.

Ejemplo sencillo con `fct_reviews`:

```sql
-- models/fct/fct_reviews.sql
{{
  config(
    materialized='incremental',
    on_schema_change='fail'
  )
}}

WITH src_reviews AS (
    SELECT * FROM {{ ref('src_reviews') }}
)
SELECT *
FROM src_reviews
WHERE review_text IS NOT NULL

{% if is_incremental() %}
  AND review_date > (
      SELECT MAX(review_date) FROM {{ this }}
  )
{% endif %}
```

**Conceptos clave:**

1. `materialized='incremental'` activa esta materialización.
2. `is_incremental()` es verdadero cuando la tabla incremental ya existe y no se solicita una reconstrucción completa.
3. `{{ this }}` referencia el objeto de destino del modelo.

> **⚠️ Limitación del ejemplo**
>
> Este filtro solo detecta fechas posteriores al máximo cargado. No recoge registros tardíos ni cambios antiguos. Además, sin `unique_key`, la estrategia `merge` no identifica registros existentes para actualizarlos. En un caso real, utiliza una clave estable y una ventana de reprocesado.

### 4.3.1. Probar el incremental

En un entorno de formación, sin modificar RAW compartido:

1. Ejecuta `dbt run --select fct_reviews`.
2. Comprueba los datos: `SELECT * FROM AIRBNB.DEV.FCT_REVIEWS WHERE listing_id = 3176;`.
3. Inserta una reseña en una tabla RAW **de pruebas**, si tienes permisos:

```sql
INSERT INTO AIRBNB.RAW.RAW_REVIEWS
    (listing_id, date, reviewer_name, comments, sentiment)
VALUES
    (3176, CURRENT_TIMESTAMP(), 'Zoltan', 'excellent stay!', 'positive');
```

4. Repite `dbt run --select fct_reviews` y comprueba el resultado.
5. Para reconstruir desde cero: `dbt run --select fct_reviews --full-refresh`.

> **💡 Si vienes del ETL clásico**
>
> Es el patrón de *high-water mark*: se utiliza el valor máximo procesado como referencia para la siguiente carga. Si la fecha de negocio no refleja cuándo llega una modificación, conviene usar una fecha de actualización o de ingesta fiable.

### 4.3.2. Cambios de esquema

`on_schema_change` controla qué ocurre si cambia la estructura de columnas del modelo incremental.

| Valor | Comportamiento |
|---|---|
| `ignore` | Ignora las columnas nuevas en el destino. |
| `fail` | Detiene la ejecución ante cambios detectados. |
| `append_new_columns` | Añade columnas nuevas sin eliminar las anteriores. |
| `sync_all_columns` | Sincroniza las columnas añadidas y eliminadas. |

**Importante:** ninguna de estas opciones recalcula automáticamente los valores históricos. Si es necesario, planifica un `--full-refresh`.

## 4.4. Estrategias incrementales

La estrategia define cómo se incorporan los registros al destino.

| Estrategia | Cómo funciona | Uso habitual |
|---|---|---|
| `append` | Inserta nuevas filas sin comprobar claves. | Eventos inmutables. |
| `merge` | Actualiza filas coincidentes e inserta nuevas. | Registros que pueden modificarse. |
| `delete+insert` | Borra e inserta las claves recibidas. | Sustitución completa por clave. |
| `insert_overwrite` | En Snowflake puede sustituir todo el contenido de la tabla. | Casos específicos; depende del adaptador. |
| `microbatch` | Procesa lotes por intervalos de tiempo. | Datos voluminosos con columna temporal. |

Para `merge` necesitamos una clave estable. Podemos generarla con `dbt_utils` si no existe una clave natural:

```sql
-- models/fct/fct_reviews.sql (con merge)
{{
  config(
    materialized='incremental',
    incremental_strategy='merge',
    unique_key='review_id',
    on_schema_change='fail'
  )
}}

WITH src_reviews AS (
    SELECT * FROM {{ ref('src_reviews') }}
)
SELECT
    {{ dbt_utils.generate_surrogate_key(
        ['listing_id', 'review_date', 'reviewer_name', 'review_text']
    ) }} AS review_id,
    *
FROM src_reviews
WHERE review_text IS NOT NULL

{% if is_incremental() %}
  AND review_date >= (
      SELECT DATEADD(day, -3, MAX(review_date))
      FROM {{ this }}
  )
{% endif %}
```

> **⚠️ Atención: claves y duplicados**
>
> `unique_key` no impone una restricción de unicidad en Snowflake. Añade tests `unique` y `not_null` y deduplica la fuente antes del `merge`. La clave generada a partir del texto de una reseña cambia si ese texto se corrige; para gestionar actualizaciones, es preferible un identificador estable de la reseña.

## 4.5. Microbatch

`microbatch` divide el procesamiento en intervalos temporales. En lugar de escribir manualmente un filtro con `is_incremental()`, se configura una columna temporal y el tamaño del lote.

```sql
-- models/mart/mart_fullmoon_reviews.sql (configuración)
{{ config(
    materialized='incremental',
    incremental_strategy='microbatch',
    event_time='review_date',
    begin='2009-06-20',
    batch_size='year',
    full_refresh=false
) }}
```

En los modelos de origen compatibles también puede declararse la columna temporal:

```sql
-- models/fct/fct_reviews.sql (configuración)
{{ config(
    materialized='incremental',
    on_schema_change='fail',
    event_time='review_date'
) }}
```

| Parámetro | Significado |
|---|---|
| `event_time` | Columna que determina a qué lote pertenece cada fila. |
| `begin` | Fecha inicial del procesamiento histórico. |
| `batch_size` | Tamaño del lote: `hour`, `day`, `month` o `year`. |
| `lookback` | Número de lotes anteriores que se vuelven a procesar. |
| `full_refresh` | Con `false`, impide la reconstrucción completa mediante el flag. |
| `concurrent_batches` | Controla la posibilidad de ejecutar lotes en paralelo. |

Ejemplo de recarga por periodo:

```bash
dbt run --select mart_fullmoon_reviews \
  --event-time-start "2020-01-01" \
  --event-time-end "2030-01-01"
```

> **📝 Nota:** comprueba la versión de dbt y del adaptador Snowflake antes de usar `microbatch`, así como la configuración de concurrencia. La disponibilidad y el comportamiento pueden variar.

## 4.6. Dynamic tables

Las *dynamic tables* de Snowflake mantienen sus resultados actualizados mediante un objetivo de retraso (`target_lag`). dbt puede definirlas así:

```sql
{{ config(
    materialized='dynamic_table',
    target_lag='1 hour',
    snowflake_warehouse='COMPUTE_WH'
) }}

SELECT * FROM {{ ref('stg_orders') }}
```

Son útiles cuando se necesita refresco gestionado por Snowflake sin programar ejecuciones periódicas de ese modelo en dbt. Deben evaluarse sus restricciones y su coste de cómputo.

## 4.7. Cómo elegir la materialización

| Situación | Materialización recomendada | Motivo |
|---|---|---|
| Paso intermedio ligero | `ephemeral` | No crea objetos adicionales. |
| Modelo sencillo de staging | `view` | Fácil de mantener. |
| Dimensión consultada frecuentemente | `table` | Evita recalcular el SQL en cada lectura. |
| Hechos grandes con correcciones | `incremental` con `merge` | Inserta y actualiza por clave. |
| Hechos grandes con recargas temporales | `incremental` con `microbatch` | Permite procesar periodos. |
| Datos con necesidad de refresco frecuente | `dynamic_table` | Snowflake gestiona el refresco. |

> **💡 Consejo:** empieza por `view` o `table` y adopta incrementales cuando exista una necesidad clara de rendimiento. Su complejidad adicional exige controlar retrasos, duplicados, borrados y reconstrucciones.

---

## Bloque 5. Práctica de incrementales (3 h)

### 5.1. Ejercicio: analiza un modelo ephemeral

Ejecuta:

```bash
dbt compile --select dim_hosts_cleansed
```

**Preguntas:** ¿cómo se llama la CTE de `src_hosts`? ¿Por qué no aparece `src_hosts` como objeto en Snowflake?

<details>
<summary><strong>✅ Ver solución</strong></summary>

La CTE suele llamarse `__dbt__cte__src_hosts`. El modelo `ephemeral` se incorpora al SQL del modelo dependiente y no crea una tabla ni vista propia. Si aparece una vista antigua, revísala antes de eliminarla.

</details>

### 5.2. Ejercicio: comprueba un registro tardío

Tras cargar una reseña con fecha de hoy, añade en el entorno de pruebas otra con fecha de ayer y vuelve a ejecutar `fct_reviews`.

**Pregunta:** ¿se carga con el filtro `review_date > MAX(review_date)`?

<details>
<summary><strong>✅ Ver solución</strong></summary>

**No**, si el máximo del destino ya es hoy. La fecha de ayer no supera ese valor.

Posibles soluciones:

- Ampliar la ventana temporal y usar `merge` con clave estable.
- Utilizar `microbatch` y `lookback`.
- Filtrar por una fecha de actualización o ingesta fiable.
- Reconstruir el modelo cuando sea necesario.

</details>

### 5.3. Ejercicio: cambia a merge

Modifica `fct_reviews` para utilizar `incremental_strategy='merge'` y `unique_key='review_id'`, generado mediante `dbt_utils.generate_surrogate_key`.

**Pregunta:** si la tabla ya existe sin `review_id` y `on_schema_change='fail'`, ¿qué necesitas hacer?

<details>
<summary><strong>✅ Ver solución</strong></summary>

Instala `dbt_utils` mediante la configuración de dependencias del proyecto y ejecuta `dbt deps` si corresponde. Tras modificar el modelo, reconstruye la tabla en DEV:

```bash
dbt run --select fct_reviews --full-refresh
```

Antes de usarlo en producción, comprueba que `review_id` sea estable y único. Una clave que incluya columnas editables puede no servir para reconocer actualizaciones.

</details>

### 5.4. Ejercicio: elige la materialización

Propón una materialización para estos modelos:

1. `src_payments`: solo renombra columnas y lo utiliza `fct_payments`.
2. `fct_payments`: 2.000 millones de filas, 3 millones nuevas al día y correcciones hasta 3 días después.
3. `dim_customers`: 500.000 clientes y cientos de consultas diarias de BI.
4. `mart_kpis_diarios`: agregados diarios que deben poder recargarse por meses.

<details>
<summary><strong>✅ Ver solución</strong></summary>

1. **`ephemeral` o `view`**: transformación ligera.
2. **`incremental` con `merge`**: clave de pago estable y ventana que cubra las correcciones; también puede evaluarse `microbatch`.
3. **`table`**: lecturas frecuentes y volumen moderado.
4. **`incremental` con `microbatch`**: facilita la recarga de periodos. Si el volumen es pequeño, `table` también puede ser suficiente.

</details>

### 5.5. Validaciones finales

En el esquema de desarrollo, comprueba que no haya claves duplicadas ni nulas:

```sql
SELECT review_id, COUNT(*) AS total
FROM AIRBNB.DEV.FCT_REVIEWS
GROUP BY review_id
HAVING COUNT(*) > 1;

SELECT COUNT(*) AS claves_nulas
FROM AIRBNB.DEV.FCT_REVIEWS
WHERE review_id IS NULL;
```

Compara una ejecución incremental repetida con una reconstrucción completa **en un destino de control separado**. Documenta también qué ocurre con los registros eliminados en RAW: un `merge` normal no elimina automáticamente del destino las filas que han desaparecido de la fuente.

- [ ] Sé elegir entre `view`, `table`, `ephemeral` e `incremental`.
- [ ] He probado una carga inicial y otra incremental.
- [ ] He comprobado las actualizaciones y los registros tardíos.
- [ ] No hay claves duplicadas ni nulas.
- [ ] Repetir la ejecución no altera incorrectamente el resultado.
- [ ] He documentado los cambios de esquema, los borrados y el procedimiento de `--full-refresh`.

> **✅ Resultado esperado**
>
> Modelo incremental probado en DEV, con clave estable, control de duplicados y una estrategia documentada para datos tardíos, cambios de esquema y reconstrucciones completas.
