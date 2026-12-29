# Semana 04 · Jinja, macros y parametrización

**Duración:** 6 horas · **Objetivo:** generar SQL reutilizable y parametrizable sin convertir el proyecto en código difícil de mantener.

## Bloque 6. Jinja, macros y parametrización (6 h)

!!! info "Qué vas a aprender"

    - La sintaxis básica de Jinja: expresiones, sentencias, variables, condiciones y bucles.
    - Las variables y funciones que dbt pone a tu disposición: `target`, `this`, `var()`, `env_var()`, `adapter`…
    - Escribir macros para no repetir SQL y ejecutarlas con `run-operation`.
    - Parametrizar el proyecto con variables y adaptar el comportamiento a cada entorno.
    - Usar hooks y `grants` con criterio.
    - Instalar y usar packages de la comunidad: `dbt_utils` y `codegen`.

### Resumen rápido

- Jinja genera SQL **antes** de enviarlo a Snowflake: `{{ }}` escribe un valor, `{% %}` contiene lógica y `{# #}` es un comentario.
- Las macros son funciones que devuelven SQL. Se guardan en `macros/` y se usan desde cualquier modelo, test u otra macro.
- `var()` lee variables del proyecto y `env_var()` variables de entorno. Los secretos se leen siempre con `env_var()`.
- `target.name` permite adaptar la lógica al entorno, pero conviene no abusar.
- Los packages se declaran en `packages.yml` y se instalan con `dbt deps`.
- **Regla de oro:** si algo no funciona, lee el SQL compilado.

!!! note "Fuentes"

    Contenido basado en los capítulos 8, 9 y 12.2 de la Guía de aprendizaje de dbt y en la guía interna de dbt Studio y Orchestration. Los comandos y plantillas están resumidos en la [chuleta](../referencia/comandos.md).

!!! note "Dónde se ejecutan los comandos en la formación"

    Trabajamos en **dbt Studio**, sin terminal externa. Los comandos de esta semana (`dbt compile`, `dbt show`, `dbt run`, `dbt run-operation`…) se escriben en la barra de comandos de Studio. Algunos tienen además un botón equivalente:

    | Comando | Alternativa en Studio |
    |---|---|
    | `dbt show` | **Preview** (resultados en la pestaña *Results*, sin materializar) |
    | `dbt compile` | **Compile** |
    | `dbt run` / `dbt build` | **Build** |
    | Estilo y formato del SQL | **Lint** y **Format** |
    | Logs de ejecuciones anteriores | **Invocation History** |

    `dbt deps` puede estar disponible o no según la versión y el motor de dbt.

---

### 6.1. Qué es Jinja y cómo se evalúa

Jinja es el lenguaje de plantillas que dbt evalúa antes de enviar el SQL al warehouse. Ya lo has usado con `ref()` y `source()`.

Tiene tres tipos de bloques:

| Delimitador | Para qué | Ejemplo |
|---|---|---|
| `{{ ... }}` | **Expresión:** escribe un valor en el SQL. | `{{ ref('src_listings') }}` |
| `{% ... %}` | **Sentencia:** lógica (variables, bucles, condiciones). No escribe nada. | `{% if is_incremental() %}` |
| `{# ... #}` | **Comentario de Jinja:** desaparece al compilar. | `{# pendiente de revisar #}` |

El proceso siempre es el mismo:

```mermaid
graph LR
    A[SQL + Jinja] --> B[Compilación]
    B --> C[SQL puro]
    C --> D[Snowflake]
```

Puedes probar Jinja sin crear ficheros con `dbt compile --inline`:

```bash
dbt compile --inline "{% set my_name = 'Ana' %}Hola {{ my_name }}"
```

En dbt Studio también puedes escribir el código en un fichero y pulsar **Compile** para ver el SQL generado, o **Preview** para ejecutarlo y ver los resultados sin crear nada en Snowflake.

!!! abstract "Si vienes del ETL clásico"

    Jinja cumple el papel del SQL dinámico de los procedimientos almacenados, pero sin `EXECUTE IMMEDIATE`: el resultado es un SQL que puedes leer antes de ejecutarlo.

---

### 6.2. Variables y filtros

Con `{% set %}` se crean variables de Jinja, locales al fichero o la macro donde se definen.

```sql
{% set dias = 7 %}
{% set sentimientos = ['positive', 'neutral', 'negative'] %}
```

Otros elementos que se usan a menudo:

| Elemento | Ejemplo | Resultado |
|---|---|---|
| Concatenar texto | `{{ 'Hola ' ~ nombre }}` | `Hola Ana` |
| Filtros | `upper`, `lower`, `trim`, `length`, `replace` | Transforman un valor (ver ejemplo) |
| Control de espacios | `{%- ... -%}` | Elimina los saltos de línea alrededor del bloque |

Los filtros se aplican con una barra vertical:

```sql
{{ nombre | upper }}
{{ lista | length }}
{{ 'Entire home/apt' | lower | replace(' ', '_') }}
```

!!! note "Nota"

    `set` crea una variable de Jinja. No es lo mismo que `var()`, que lee una variable del proyecto (apartado 6.8).

---

### 6.3. Condicionales

`{% if %}` permite generar un SQL u otro según una condición.

```sql
SELECT *
FROM {{ ref('fct_reviews') }}
{% if target.name == 'dev' %}
WHERE review_date >= DATEADD(day, -30, CURRENT_DATE)
{% endif %}
```

En desarrollo se filtran los últimos 30 días; en el resto de entornos, el `WHERE` no aparece en el SQL compilado.

Ya conoces otro condicional muy habitual: `{% if is_incremental() %}`, de los modelos incrementales de la semana 03.

---

### 6.4. Bucles

`{% for %}` repite un fragmento de SQL por cada elemento de una lista. Es útil para pivotar columnas:

```sql
{% set sentimientos = ['positive', 'neutral', 'negative'] %}

SELECT
    listing_id,
    {% for s in sentimientos %}
    SUM(CASE WHEN review_sentiment = '{{ s }}' THEN 1 ELSE 0 END)
        AS reviews_{{ s }}
    {%- if not loop.last %},{% endif %}
    {% endfor %}
FROM {{ ref('fct_reviews') }}
GROUP BY listing_id
```

Al compilar, el bucle genera tres columnas: `reviews_positive`, `reviews_neutral` y `reviews_negative`.

`loop.last` es verdadero en la última vuelta y evita la coma final, que haría fallar el SQL.

!!! warning "Bucles y legibilidad"

    Un bucle ahorra líneas, pero dificulta la lectura. Úsalo cuando la lista sea larga o cambie a menudo, no para ahorrar tres líneas de SQL.

---

### 6.5. El contexto de dbt

Dentro de Jinja, dbt ofrece variables y funciones propias:

| Nombre | Qué devuelve o hace |
|---|---|
| `ref()`, `source()` | Referencias a modelos y sources. |
| `this` | El objeto que construye el modelo actual. |
| `target` | El target en uso: `target.name`, `target.schema`, `target.database`… |
| `var('nombre', defecto)` | Una variable del proyecto. |
| `env_var('NOMBRE', defecto)` | Una variable de entorno. |
| `is_incremental()` | Si el modelo se está ejecutando en modo incremental. |
| `run_query(sql)` | Ejecuta una consulta y devuelve el resultado como tabla. |
| `execute` | `False` durante el análisis del proyecto y `True` durante la ejecución. |
| `adapter` | Funciones del adaptador, como `adapter.get_columns_in_relation()`. |
| `log(msg, info=True)` | Escribe un mensaje en el log (y en pantalla con `info=True`). |
| `exceptions.raise_compiler_error(msg)` | Detiene la ejecución con un error propio. |

---

### 6.6. Macros

Una **macro** es una función de Jinja que devuelve SQL. Se guarda en un fichero `.sql` de la carpeta `macros/` y se puede usar desde cualquier modelo, test u otra macro.

```sql title="macros/select_positive_values.sql"
{% macro select_positive_values(model, column_name) %}
    SELECT *
    FROM {{ model }}
    WHERE {{ column_name }} > 0
{% endmacro %}
```

Para ver el SQL que genera y probarlo:

```bash
# Ver el SQL que genera
dbt compile --inline "{{ select_positive_values(ref('dim_listings_cleansed'), 'price') }}"

# Ejecutarlo y ver las primeras filas
dbt show --inline "{{ select_positive_values(ref('dim_listings_cleansed'), 'price') }}"
```

Una macro también puede tener argumentos con valor por defecto:

```sql title="macros/normalize_text.sql"
{% macro normalize_text(column_name) %}
    LOWER(TRIM({{ column_name }}))
{% endmacro %}
```

```sql
SELECT {{ normalize_text('host_name') }} AS host_name
FROM {{ ref('src_hosts') }}
```

#### Cuándo crear una macro

- La misma lógica aparece en **varios** modelos.
- La lógica tiene un nombre claro de negocio (`to_euros`, `limit_in_dev`).
- No existe ya una función de Snowflake ni una macro de `dbt_utils` que haga lo mismo.

!!! tip "Consejo"

    Una macro debe tener argumentos claros y hacer una sola cosa. Si nadie del equipo entiende lo que genera sin leer el SQL compilado, conviene simplificarla.

---

### 6.7. Macros que inspeccionan el warehouse

Las macros pueden consultar los metadatos de Snowflake. Esta macro del curso genera una condición que descarta filas con textos vacíos en todas las columnas de texto de un modelo:

```sql title="macros/no_empty_strings.sql"
{% macro no_empty_strings(model) %}
    {%- for col in adapter.get_columns_in_relation(model) -%}
        {%- if col.is_string() %}
        {{ col.name }} IS NOT NULL AND {{ col.name }} <> '' AND
        {%- endif %}
    {%- endfor %}
    TRUE
{% endmacro %}
```

```sql
SELECT *
FROM {{ ref('dim_listings_cleansed') }}
WHERE {{ no_empty_strings(ref('dim_listings_cleansed')) }}
```

- `adapter.get_columns_in_relation()` lee las columnas de la tabla en Snowflake.
- `col.is_string()` indica si una columna es de texto.
- El `TRUE` final cierra la cadena de `AND`.

#### Sobrescribir macros de dbt

Si creas en tu proyecto una macro con el mismo nombre que una de dbt, la tuya tiene prioridad. Así se personaliza, por ejemplo, `generate_schema_name`, que vimos en la semana 02 (apartado 3.6). Por defecto concatena los esquemas (`DEV` + `mart` = `DEV_MART`). Esta versión usa el esquema configurado tal cual solo en producción:

```sql title="macros/generate_schema_name.sql"
{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- set default_schema = target.schema -%}
    {%- if custom_schema_name is none -%}
        {{ default_schema }}
    {%- elif target.name == 'prod' -%}
        {{ custom_schema_name | trim }}
    {%- else -%}
        {{ default_schema }}_{{ custom_schema_name | trim }}
    {%- endif -%}
{%- endmacro %}
```

Con ella, en desarrollo sigues obteniendo `DEV_<USUARIO>_MART` y en producción `MART`.

!!! warning "Comprueba `target.name` antes de usarla"

    La condición depende de cómo se llame el target en cada entorno. En dbt Cloud no tiene por qué valer `prod` (apartado 6.9). Compila `{{ target.name }}` en cada entorno antes de dar la macro por buena, y acuerda el cambio con el equipo: afecta a dónde se crean todos los modelos.

---

### 6.8. Variables del proyecto y de entorno

#### var(): variables del proyecto

Las variables permiten cambiar el comportamiento de dbt sin tocar el código: una fecha de inicio, un umbral, una lista de países… Se definen en `dbt_project.yml` con su valor por defecto:

```yaml title="dbt_project.yml"
vars:
  user_name: default_user_name_for_this_project
  dias_historico: 30
```

Se pueden sobrescribir en la línea de comandos con `--vars`:

```bash
dbt run --vars '{dias_historico: 90}'
```

Y se usan con `var('nombre', valor_por_defecto)`:

```sql
WHERE review_date >= DATEADD(day, -{{ var('dias_historico', 30) }}, CURRENT_DATE)
```

| Prioridad | Origen |
|---|---|
| 1. Mayor | `--vars` en la línea de comandos. |
| 2. Intermedia | `vars:` en `dbt_project.yml`. |
| 3. Menor | El valor por defecto del segundo argumento de `var()`. |

Si una variable no está definida en ningún sitio y `var()` no tiene valor por defecto, dbt falla con el error `Required var 'nombre' not found`. Es útil para variables obligatorias.

#### Un caso real: recargar un rango de fechas

El curso usa variables para recargar un periodo concreto de `fct_reviews`. Si se pasan `start_date` y `end_date`, se carga ese rango; si no, se aplica el comportamiento incremental normal:

```sql title="models/fct/fct_reviews.sql (filtro incremental)"
{% if is_incremental() %}
  {% if var("start_date", False) and var("end_date", False) %}
    AND review_date >= '{{ var("start_date") }}'
    AND review_date < '{{ var("end_date") }}'
  {% else %}
    AND review_date > (SELECT MAX(review_date) FROM {{ this }})
  {% endif %}
{% endif %}
```

```bash
dbt run -s fct_reviews \
  --vars '{start_date: "2024-02-15 00:00:00", end_date: "2024-03-15 23:59:59"}'
```

!!! abstract "Si vienes del ETL clásico"

    Las variables son los parámetros de ejecución de toda la vida (la fecha de proceso, el modo de carga). La diferencia es que tienen un valor por defecto en el propio proyecto y que cualquier modelo o macro puede leerlas.

#### env_var(): variables de entorno

`env_var()` lee una variable del sistema o de la plataforma. Es la forma correcta de introducir credenciales y datos que dependen del entorno:

```yaml title="profiles.yml (fragmento, dbt Core)"
account: "{{ env_var('SNOWFLAKE_ACCOUNT') }}"
user: "{{ env_var('DBT_USER') }}"
private_key_passphrase: "{{ env_var('DBT_ENV_SECRET_PRIVATE_KEY_PASSPHRASE') }}"
```

| Prefijo | Efecto |
|---|---|
| `DBT_ENV_SECRET_` | dbt oculta su valor en los logs. Solo se puede usar en `profiles.yml` y `packages.yml`, no en modelos. Úsalo para contraseñas y tokens. |
| `DBT_ENV_CUSTOM_ENV_` | dbt guarda su nombre y valor en los metadatos de los artefactos. |

!!! warning "Nunca escribas un secreto en un fichero versionado"

    Ni en `profiles.yml` si está en el repositorio, ni en `dbt_project.yml`, ni en un modelo. Lee los secretos siempre con `env_var()` y defínelos en un gestor de secretos o en la configuración de la plataforma.

!!! note "En dbt Cloud"

    No hay `profiles.yml`. Las variables de entorno se definen en la configuración de *Environment variables* del proyecto, con valores distintos por entorno, y su nombre debe empezar por `DBT_`. Consulta la [guía de configuración](../dbt-cloud/configuracion.md).

---

### 6.9. Lógica según el target

La variable `target` contiene la información de la conexión en uso. La más útil es `target.name`:

| Atributo | Ejemplo de valor |
|---|---|
| `target.name` | `dev`, `staging`, `prod` |
| `target.database` | `AIRBNB` |
| `target.schema` | `DEV`, `DBT_ANA`, `PROD` |
| `target.role`, `target.warehouse` | `TRANSFORM`, `COMPUTE_WH` |
| `target.threads` | `4` |

#### Un esquema por desarrollador

El curso construye el esquema de desarrollo a partir de una variable de entorno, para que cada persona trabaje en su propio esquema:

```yaml title="profiles.yml (simplificado)"
airbnb:
  target: dev
  outputs:
    dev:
      type: snowflake
      account: "{{ env_var('SNOWFLAKE_ACCOUNT') }}"
      user: "{{ env_var('DBT_USER') }}"
      role: TRANSFORM
      database: AIRBNB
      warehouse: COMPUTE_WH
      schema: "DBT_{{ env_var('DBT_ENV_NAME') | upper | trim }}"
      threads: 4
    prod:
      # ... mismas credenciales ...
      schema: PROD
```

Con `DBT_ENV_NAME=ANA`, el target `dev` escribe en `DBT_ANA`. En dbt Cloud se consigue lo mismo con el esquema de desarrollo individual de cada credencial (`DEV_<USUARIO>`).

!!! warning "Target.name en dbt Cloud"

    En dbt Cloud no existe un target llamado `dev` por defecto: `target.name` toma el valor configurado en la credencial de desarrollo o en el job, y si nadie lo cambia suele ser `default`. Antes de escribir `{% if target.name == 'dev' %}`, compila `{{ target.name }}` en Studio y en un job para ver qué valor llega en cada caso.

!!! note "Studio frente a jobs"

    Las ejecuciones desde Studio usan el entorno de desarrollo y los ficheros guardados en el IDE. Los jobs de Orchestration usan el entorno de *Deployment* y el código de la rama Git configurada, con sus propias variables de entorno. Un cambio que no se ha subido a la rama no existe para el job.

!!! tip "Para reducir datos en desarrollo, mejor --sample"

    En lugar de llenar los modelos de condiciones `if target.name == 'dev'`, las versiones recientes de dbt ofrecen `--sample` y `--empty`, que limitan los datos sin modificar el código. Comprueba su disponibilidad en vuestro motor.

---

### 6.10. run_query, execute y run-operation

#### run_query y execute

`run_query()` ejecuta una consulta desde Jinja y devuelve el resultado. Por ejemplo, para obtener los tipos de habitación existentes:

```sql
{% set consulta %}
    SELECT DISTINCT room_type FROM {{ ref('dim_listings_cleansed') }}
{% endset %}

{% if execute %}
    {% set room_types = run_query(consulta).columns[0].values() %}
{% else %}
    {% set room_types = [] %}
{% endif %}
```

!!! warning "El valor de execute"

    dbt lee el proyecto dos veces: primero lo analiza (sin conectarse al warehouse) y después lo ejecuta. En la primera pasada, `run_query()` no devuelve datos. Si una macro usa el resultado de una consulta, envuélvelo en `{% if execute %} ... {% endif %}`. Además, `run_query()` lanza consultas reales en Snowflake, también al compilar: tiene coste.

Para este caso concreto, `dbt_utils.get_column_values()` hace lo mismo con menos código.

#### run-operation

Algunas macros no generan SQL para un modelo, sino que hacen tareas de mantenimiento (borrar esquemas antiguos, conceder permisos). Se ejecutan con `dbt run-operation`, pasando los argumentos en YAML:

```bash
dbt run-operation learn_logging
dbt run-operation mi_macro --args '{tabla: raw_listings, dias: 7}'
```

`dbt run-operation` funciona directamente desde la barra de comandos de dbt Studio. Si una macro de mantenimiento debe ejecutarse de forma periódica, se añade como comando de un job de Orchestration.

La macro del curso que ilustra variables y logs:

```sql title="macros/variables.sql"
{% macro learn_variables() %}
    {% set your_name_jinja = "Zoltan" %}
    {{ log("Hello " ~ your_name_jinja, info=True) }}

    {{ log("Hello dbt user " ~ var("user_name", "NO USERNAME IS SET!!") ~ "!", info=True) }}

    {% if var("in_test", False) %}
        {{ log("In test", info=True) }}
    {% else %}
        {{ log("NOT in test", info=True) }}
    {% endif %}
{% endmacro %}
```

```bash
dbt run-operation learn_variables --vars "{user_name: ana}"
```

---

### 6.11. Hooks y grants

Un **hook** es SQL que dbt ejecuta en un momento concreto:

| Hook | Cuándo se ejecuta | Dónde se configura |
|---|---|---|
| `pre-hook` | Antes de construir cada modelo, seed o snapshot. | Configuración del recurso o de la carpeta. |
| `post-hook` | Después de construir cada modelo, seed o snapshot. | Configuración del recurso o de la carpeta. |
| `on-run-start` | Una vez, al empezar `dbt run`, `build`, `test`, `seed`… | `dbt_project.yml` |
| `on-run-end` | Una vez, al terminar la ejecución. | `dbt_project.yml` |

El curso usa hooks para mantener un registro de auditoría:

```yaml title="dbt_project.yml"
on-run-start:
  - "CREATE TABLE IF NOT EXISTS {{ target.schema }}.audit_log (model_name STRING, run_timestamp TIMESTAMP)"

models:
  airbnb:
    +post-hook:
      - "INSERT INTO {{ target.schema }}.audit_log VALUES ('{{ this }}', CURRENT_TIMESTAMP)"
```

#### Grants: permisos automáticos

Cada vez que dbt reconstruye una tabla o vista, el objeto nuevo pierde los permisos que tuviera. La configuración `grants` los concede justo después de crearlo, sin hooks:

```yaml title="dbt_project.yml"
models:
  airbnb:
    +grants:
      select: ["reporter"]
```

!!! warning "No abuses de los hooks"

    Los hooks son potentes, pero opacos: la lógica queda escondida en la configuración. Antes de crear uno, comprueba si existe una configuración nativa que haga lo mismo (`grants`, `persist_docs`, `cluster_by`). Y evita los hooks que modifican datos de otros modelos: rompen la idea de que cada modelo es un `SELECT` reproducible.

---

### 6.12. Packages

Un **package** es un proyecto dbt (macros, modelos, tests) publicado para que otros lo reutilicen. El catálogo está en [hub.getdbt.com](https://hub.getdbt.com/). Se declaran en `packages.yml`, en la raíz del proyecto:

```yaml title="packages.yml"
packages:
  - package: dbt-labs/dbt_utils
    version: 1.3.3
  - package: metaplane/dbt_expectations
    version: 0.10.10
```

```bash
dbt deps
```

`dbt deps` descarga los packages en la carpeta `dbt_packages/` (que **no** va en Git) y genera `package-lock.yml` con las versiones exactas. Ese fichero **sí** se versiona, para que todo el equipo use las mismas.

!!! tip "Rangos de versiones"

    Puedes indicar un rango en lugar de una versión exacta: `version: [">=1.3.0", "<2.0.0"]`. Así recibes correcciones sin cambios incompatibles. Revisa en el hub la compatibilidad con vuestra versión de dbt.

#### dbt_utils

Es el package más usado: macros genéricas que ahorran mucho SQL repetitivo.

| Macro | Qué hace |
|---|---|
| `generate_surrogate_key([cols])` | Clave sustituta (hash) a partir de varias columnas, tratando los nulos de forma segura. |
| `star(from=ref('x'), except=[...])` | Lista de columnas de un modelo, excepto las indicadas. |
| `date_spine(...)` | Genera una fila por día (o semana, mes) entre dos fechas. |
| `pivot(...)` y `unpivot(...)` | Pivota y despivota columnas. |
| `union_relations([...])` | Une tablas con columnas distintas, rellenando con nulos. |
| `get_column_values(...)` | Devuelve los valores distintos de una columna para usarlos en Jinja. |
| `deduplicate(...)` | Elimina duplicados según una partición y un orden. |

En el proyecto se usa para generar la clave de las reseñas, como vimos en la semana 03:

```sql title="models/fct/fct_reviews.sql (fragmento)"
SELECT
    {{ dbt_utils.generate_surrogate_key(
        ['listing_id', 'review_date', 'reviewer_name', 'review_text']
    ) }} AS review_id,
    *
FROM src_reviews
```

#### codegen

`dbt-labs/codegen` genera el código repetitivo. Es especialmente útil al incorporar tablas nuevas:

```bash
# YAML de una source con todas sus tablas
dbt run-operation generate_source --args '{schema_name: raw}'

# Modelo src_ base para una tabla de la source
dbt run-operation generate_base_model --args '{source_name: airbnb, table_name: listings}'

# YAML de documentación de un modelo con todas sus columnas
dbt run-operation generate_model_yaml --args '{model_names: [dim_listings_cleansed]}'
```

#### Otros packages útiles

| Package | Para qué |
|---|---|
| `metaplane/dbt_expectations` | Tests de calidad al estilo Great Expectations (semana 05). |
| `dbt-labs/audit_helper` | Comparar dos tablas fila a fila; ideal al migrar código heredado. |
| `elementary-data/elementary` | Observabilidad: historial de tests, anomalías e informes. |
| `calogica/dbt_date` | Funciones y dimensiones de calendario. |

---

### 6.13. Compilación y depuración de Jinja

Jinja genera texto. Si algo no funciona, el primer paso es siempre leer el SQL compilado:

- **En dbt Studio:** el botón **Compile** muestra el SQL con el Jinja resuelto; **Invocation History** guarda cada ejecución con sus logs; **Lint** y **Format** ayudan a mantener un estilo consistente.
- **En dbt Core (como en el curso):** `target/compiled/` (el `SELECT` con el Jinja resuelto) y `target/run/` (el SQL ejecutado, con el DDL o DML).

```bash
dbt compile --select dim_listings_cleansed
```

| Error frecuente | Causa habitual |
|---|---|
| Coma de más o de menos en el SQL compilado | Falta `loop.last` en un bucle. |
| `Compilation Error ... unexpected '}'` | Delimitadores mal cerrados: `{{ ... }` o `{% ... }}`. |
| Texto sin comillas en el SQL | Falta `'{{ valor }}'` alrededor de un texto. |
| `Required var '...' not found` | `var()` sin valor por defecto ni definición. |
| `Env var required but not provided` | Falta una variable de entorno usada con `env_var()`. |
| Una macro devuelve vacío al compilar | Usa `run_query()` sin `{% if execute %}`. |

!!! tip "Consejo"

    `dbt --debug` muestra todo lo que hace dbt, incluido el SQL. Pero revisar el SQL compilado suele ser más rápido y claro.

---

## Práctica y aceptación

### Objetivo

Crear macros reutilizables, parametrizar el proyecto con variables, instalar packages e inspeccionar el SQL compilado.

### Práctica guiada

1. Crea una macro de normalización de texto y úsala en un modelo `src_`.
2. Crea una macro de conversión monetaria con un argumento de decimales.
3. Añade una variable de lookback en `dbt_project.yml` y úsala en un filtro.
4. Instala `dbt_utils` y `codegen` con `dbt deps`.
5. Introduce a propósito un fallo de Jinja (por ejemplo, un `{% endif %}` olvidado), lee el error y corrígelo.
6. En todos los casos, inspecciona el SQL compilado antes de ejecutar.

### 6.14. Ejercicio: genera columnas con un bucle

Escribe un modelo `mart_listings_by_room_type` que, a partir de `dim_listings_cleansed`, devuelva una fila por `host_id` y una columna por tipo de habitación con el número de alojamientos de ese tipo. Usa una lista de Jinja con los cuatro tipos y un bucle `for`.

**Cuidado:** los nombres de columna no pueden tener espacios ni barras.

??? success "Ver solución"

    ```sql title="models/mart/mart_listings_by_room_type.sql"
    {% set room_types = ['Entire home/apt', 'Private room', 'Shared room', 'Hotel room'] %}

    SELECT
        host_id,
        {% for room_type in room_types %}
        SUM(CASE WHEN room_type = '{{ room_type }}' THEN 1 ELSE 0 END)
            AS {{ room_type | lower | replace(' ', '_') | replace('/', '_') }}
        {%- if not loop.last %},{% endif %}
        {% endfor %}
    FROM {{ ref('dim_listings_cleansed') }}
    GROUP BY host_id
    ```

    Los filtros `lower` y `replace` convierten `Entire home/apt` en `entire_home_apt`. Revisa el SQL compilado para comprobar que no queda una coma final.

### 6.15. Ejercicio: tu primera macro

Escribe una macro `to_euros(column_name, decimals=2)` que convierta una columna en céntimos a euros (dividir entre 100 y redondear). Úsala en un `dbt compile --inline` y comprueba el SQL generado.

??? success "Ver solución"

    ```sql title="macros/to_euros.sql"
    {% macro to_euros(column_name, decimals=2) %}
        ROUND({{ column_name }} / 100, {{ decimals }})
    {% endmacro %}
    ```

    ```bash
    dbt compile --inline "SELECT {{ to_euros('importe_centimos') }} AS importe"
    ```

    SQL compilado: `SELECT ROUND(importe_centimos / 100, 2) AS importe`. Con `to_euros('importe_centimos', 0)` el redondeo pasa a ser sin decimales.

### 6.16. Ejercicio: menos datos en desarrollo

Escribe una macro `limit_in_dev(column_name, days=30)` que, solo cuando el target se llame `dev`, genere una condición que filtre los últimos `days` días de la columna indicada. En cualquier otro target debe generar `TRUE`.

??? success "Ver solución"

    ```sql title="macros/limit_in_dev.sql"
    {% macro limit_in_dev(column_name, days=30) %}
        {%- if target.name == 'dev' -%}
            {{ column_name }} >= DATEADD(day, -{{ days }}, CURRENT_DATE)
        {%- else -%}
            TRUE
        {%- endif -%}
    {% endmacro %}
    ```

    ```sql
    SELECT *
    FROM {{ ref('fct_reviews') }}
    WHERE {{ limit_in_dev('review_date', 60) }}
    ```

    Generar `TRUE` en lugar de nada permite usar la macro siempre dentro de un `WHERE` sin romper el SQL.

### 6.17. Ejercicio: un umbral configurable

Crea un modelo `mart_expensive_listings` que devuelva los alojamientos de `dim_listings_cleansed` con precio superior a una variable `precio_minimo`, con valor 200 por defecto en `dbt_project.yml`. Ejecútalo con el valor por defecto y después con 500 desde la línea de comandos.

??? success "Ver solución"

    ```yaml title="dbt_project.yml"
    vars:
      precio_minimo: 200
    ```

    ```sql title="models/mart/mart_expensive_listings.sql"
    SELECT *
    FROM {{ ref('dim_listings_cleansed') }}
    WHERE price > {{ var('precio_minimo') }}
    ```

    ```bash
    dbt run -s mart_expensive_listings
    dbt run -s mart_expensive_listings --vars '{precio_minimo: 500}'
    ```

    La segunda ejecución devuelve menos filas, porque `--vars` tiene prioridad sobre `dbt_project.yml`.

### 6.18. Ejercicio: variable obligatoria

Modifica la macro `learn_variables` para que lea `var("user_name")` sin valor por defecto y elimina `user_name` de `dbt_project.yml`. ¿Qué ocurre al ejecutar `dbt run-operation learn_variables`? ¿Y al pasar `--vars "{user_name: ana}"`?

??? success "Ver solución"

    Sin la variable, dbt falla con `Required var 'user_name' not found`. Con `--vars "{user_name: ana}"`, la macro escribe en el log `Hello dbt user ana!`.

    Es la forma de declarar parámetros obligatorios: si alguien olvida pasarlos, la ejecución se detiene en lugar de usar un valor incorrecto.

### 6.19. Ejercicio: credenciales y esquema por desarrollador

1. ¿Cómo leerías la contraseña de la clave privada para que quede oculta en los logs?
2. ¿Qué esquema usaría el target `dev` del curso si `DBT_ENV_NAME` vale `feature/precio-noche`? ¿Qué problema tiene?

??? success "Ver solución"

    1. Con una variable de entorno con el prefijo `DBT_ENV_SECRET_`: `private_key_passphrase: "{{ env_var('DBT_ENV_SECRET_PRIVATE_KEY_PASSPHRASE') }}"`. En dbt Cloud, se define como variable secreta del entorno.
    2. El esquema sería `DBT_FEATURE/PRECIO-NOCHE`. La barra y el guion no son válidos en un identificador sin comillas de Snowflake, así que la ejecución falla. Por eso el CI normaliza el nombre de la rama antes de usarlo, sustituyendo los caracteres no válidos por `_`.

### 6.20. Ejercicio: instala dbt_utils y codegen

Añade `dbt_utils` y `codegen` a `packages.yml`, ejecuta `dbt deps` y usa `codegen` para generar el YAML de documentación de `dim_hosts_cleansed`. ¿Qué ficheros nuevos han aparecido y cuáles deben ir a Git?

??? success "Ver solución"

    ```yaml title="packages.yml"
    packages:
      - package: dbt-labs/dbt_utils
        version: [">=1.3.0", "<2.0.0"]
      - package: dbt-labs/codegen
        version: [">=0.13.0", "<1.0.0"]
    ```

    ```bash
    dbt deps
    dbt run-operation generate_model_yaml --args '{model_names: [dim_hosts_cleansed]}'
    ```

    - `dbt_packages/`: el código descargado. **No** va a Git (debe estar en `.gitignore`).
    - `package-lock.yml`: las versiones exactas instaladas. **Sí** va a Git.
    - El YAML que genera `codegen` aparece en el log: cópialo a un fichero de propiedades y completa las descripciones.

    Comprueba en el hub la versión de `codegen` compatible con vuestra versión de dbt.

---

## Criterios de aceptación

La práctica se considera completada cuando:

- [ ] Sé distinguir `{{ }}`, `{% %}` y `{# #}`.
- [ ] He escrito un bucle que genera columnas sin coma final.
- [ ] Tengo al menos dos macros con argumentos claros y sin duplicar funciones existentes.
- [ ] Uso `var()` con valor por defecto y sé sobrescribirlo con `--vars`.
- [ ] Las credenciales se leen con `env_var()` y no hay secretos en el repositorio.
- [ ] Conozco el riesgo de `run_query()` y uso `{% if execute %}`.
- [ ] He instalado `dbt_utils` con `dbt deps` y `package-lock.yml` está versionado.
- [ ] He provocado y corregido un error de Jinja leyendo el SQL compilado.

---

## Resumen de conceptos clave

| Concepto | Descripción |
|---|---|
| Jinja | Lenguaje de plantillas que genera SQL antes de ejecutarlo. |
| `{{ }}` / `{% %}` / `{# #}` | Expresión, sentencia y comentario. |
| `set` | Crea una variable local de Jinja. |
| Macro | Función de Jinja que devuelve SQL, guardada en `macros/`. |
| `var()` | Lee una variable del proyecto; `--vars` tiene prioridad. |
| `env_var()` | Lee una variable de entorno; se usa para credenciales. |
| `target` | Información del entorno en uso (`target.name`, `target.schema`…). |
| `this` | El objeto que construye el modelo actual. |
| `run_query()` / `execute` | Ejecutar consultas desde Jinja y controlar cuándo hay datos. |
| `run-operation` | Ejecuta una macro de mantenimiento. |
| Hooks | SQL antes o después de modelos o ejecuciones. |
| `grants` | Permisos automáticos tras crear cada objeto. |
| Package | Proyecto dbt reutilizable, instalado con `dbt deps`. |
| `dbt_utils` / `codegen` | Macros genéricas y generación de código repetitivo. |

**Idea principal:** Jinja y las macros sirven para no repetir SQL y para adaptar el proyecto a cada entorno, pero el resultado siempre debe ser un SQL que cualquiera del equipo pueda leer en `target/compiled`.
