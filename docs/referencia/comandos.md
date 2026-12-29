# Chuleta de comandos rápidos

Referencia rápida basada en la Chuleta de dbt v1.0, adaptada a dbt Studio. Recoge los comandos, la sintaxis y las plantillas más usados del día a día; cada uno se explica en detalle en su capítulo de la guía.


## Dónde se ejecutan en dbt Studio

En el equipo los comandos se escriben en la **barra de comandos** de dbt Studio, sin `uv` ni entorno virtual. Varios tienen además un botón equivalente:

| Comando | Alternativa en Studio |
|---|---|
| `dbt show` | **Preview** |
| `dbt compile` | **Compile** |
| `dbt run` | **Build › Run** |
| `dbt build` | **Build** |
| `dbt test` | **Build › Test** |
| Estilo SQL (SQLFluff) | **Lint** y **Format** |
| Ver dependencias | **Lineage** |
| Logs y SQL de ejecuciones anteriores | **Invocation History** |

Algunos comandos del curso no se usan en Studio:

| Comando | En Studio |
|---|---|
| `dbt init` | El proyecto se crea desde la plataforma (**Initialize dbt project**). |
| `dbt debug` | **Test connection** en la configuración de credenciales. |
| `dbt docs generate` · `dbt docs serve` | La documentación se publica con un job de Orchestration (semana 06). |
| `--target` · `--profiles-dir` | No hay `profiles.yml`: el entorno lo decide la plataforma. |

Las equivalencias completas están en [Equivalencias Core → Studio](../dbt-cloud/equivalencias.md).

??? note "Entorno local con dbt Core (curso de Udemy)"

    | Comando | Qué hace |
    |---|---|
    | `uv sync` | Crea o actualiza `.venv` con las versiones de `pyproject.toml` y `uv.lock`. |
    | `.venv\Scripts\activate` · `source .venv/bin/activate` | Activa el entorno virtual (Windows · macOS/Linux). |
    | `uv run dbt <comando>` | Ejecuta dbt con el entorno del proyecto sin activarlo. |
    | `dbt --version` | Muestra las versiones de dbt Core y de los adaptadores. |
    | `dbt init --skip-profile-setup <nombre>` | Crea un proyecto nuevo sin preguntar por la conexión. |
    | `dbt debug` | Comprueba instalación, proyecto, perfil y conexión. |
    | `dbt clean` | Borra las carpetas de `clean-targets` (`target/`, `dbt_packages/`). |

## Construir y probar

| Comando | Qué hace |
|---|---|
| `dbt deps` | Instala los packages de `packages.yml`. |
| `dbt run` | Construye los modelos (tablas, vistas, incrementales). |
| `dbt test` | Ejecuta los tests de datos y los unit tests. |
| `dbt build` | Seeds, snapshots, modelos y tests en orden del DAG. **El comando más habitual.** |
| `dbt seed` | Carga los CSV de `seeds/` como tablas. |
| `dbt snapshot` | Ejecuta los snapshots (SCD tipo 2). |
| `dbt compile` | Genera el SQL compilado en `target/compiled/` sin ejecutarlo. |
| `dbt show -s <modelo>` | Ejecuta el modelo y muestra una muestra de filas en la terminal. |
| `dbt source freshness` | Comprueba la frescura de las sources. |
| `dbt docs generate` · `dbt docs serve` | Genera la documentación y la abre en el navegador. |
| `dbt ls -s <selección>` | Lista los nodos que cumplen una selección, sin ejecutar nada. |
| `dbt retry` | Repite la última ejecución desde el punto en que falló. |
| `dbt run-operation <macro> --args '{...}'` | Ejecuta una macro (por ejemplo, de mantenimiento). |
| `dbt clone --state <ruta>` | Clona en tu esquema los objetos de otro entorno (*zero-copy* en Snowflake). |
| `dbt compile --inline "..."` | Compila una expresión Jinja suelta. |
| `dbt show --inline "..." --limit 10` | Ejecuta una consulta con Jinja y muestra filas. |

*Comandos principales*

## Selección de nodos

| Selección | Qué selecciona |
|---|---|
| `-s mi_modelo` | Solo ese modelo. |
| `-s mi_modelo+` | El modelo y todo lo que depende de él (descendientes). |
| `-s +mi_modelo` | El modelo y todo aquello de lo que depende (ascendientes). |
| `-s +mi_modelo+` | Ascendientes, el modelo y descendientes. |
| `-s 2+mi_modelo` | El modelo y sus ascendientes hasta 2 niveles. |
| `-s @mi_modelo` | El modelo, sus descendientes y los ascendientes de esos descendientes. |
| `-s path:models/dim` | Todo lo que hay en una carpeta. |
| `-s tag:fact` | Los nodos con una etiqueta. |
| `-s source:airbnb+` | Todo lo que depende de una source. |
| `-s test_type:unit` | Solo los unit tests. |
| `-s state:modified+` | Lo modificado respecto a un estado anterior, y sus descendientes (Slim CI). |
| `--exclude mi_modelo` | Excluye nodos de la selección. |
| `--selector nombre` | Usa un selector definido en `selectors.yml`. |

*Sintaxis de selección (con -s o --select)*

!!! info "Selectores en dbt 1.12"

    En dbt 1.12 un selector de `selectors.yml` se puede usar dentro de `--select` y combinarse con otros métodos: `dbt run -s selector:dim_except_listings_w_hosts`. En dbt 1.11 se usa `dbt run --selector dim_except_listings_w_hosts`.

## Flags útiles

| Flag | Para qué |
|---|---|
| `--target prod` (`-t prod`) | Usa otro target de `profiles.yml` (solo Core). |
| `--full-refresh` | Reconstruye desde cero los modelos incrementales. |
| `--vars '{"clave": "valor"}'` | Pasa variables al proyecto. |
| `--threads 8` | Cambia el paralelismo para esta ejecución. |
| `--fail-fast` (`-x`) | Detiene la ejecución en el primer error. |
| `--debug` (`-d`) | Muestra el detalle de lo que hace dbt, incluido el SQL. |
| `--empty` | Construye los modelos sin filas (valida SQL y esquema muy rápido). |
| `--profiles-dir <ruta>` | Usa el `profiles.yml` de otra carpeta (solo Core). |
| `--sample "3 days"` | Construye con un subconjunto temporal de datos (requiere `event_time`). |
| `--state <ruta>` | Manifest con el que comparar (`state:modified`). |
| `--defer` · `--favor-state` | Lee de otro entorno los modelos no construidos (Slim CI). |
| `--event-time-start` · `--event-time-end` | Rango de fechas para recargar modelos *microbatch*. |
| `--exclude-resource-type unit_test` | Excluye un tipo de recurso (habitual en producción). |
| `--indirect-selection cautious` | Solo los tests cuyos modelos estén todos seleccionados. |
| `--log-level debug` · `--quiet` | Más o menos detalle en la salida. |

*Parámetros frecuentes*

## Jinja en los modelos

| Expresión | Qué hace |
|---|---|
| `{{ ref('modelo') }}` | Referencia a otro modelo (crea la dependencia). |
| `{{ source('fuente', 'tabla') }}` | Referencia a una tabla raw declarada como source. |
| `{{ config(materialized='table') }}` | Configura el modelo desde el propio fichero. |
| `{{ var('nombre', 'por_defecto') }}` | Lee una variable del proyecto. |
| `{{ env_var('NOMBRE') }}` | Lee una variable de entorno. |
| `{% if is_incremental() %} … {% endif %}` | Filtro que solo se aplica en ejecuciones incrementales. |
| `{{ this }}` | El objeto que está construyendo el modelo actual. |
| `{{ target.name }}` | Nombre del target en uso. En dbt Cloud depende de cómo esté configurado el entorno: compruébalo antes de usarlo en condiciones. |
| `{{ log('mensaje', info=True) }}` | Escribe un mensaje en la salida de dbt. |

*Funciones Jinja más usadas*

## Ficheros y rutas clave

| Ruta | Contenido |
|---|---|
| `dbt_project.yml` | Configuración del proyecto. |
| `profiles.yml` | Conexiones y targets (solo Core, fuera de Git). |
| `packages.yml` | Packages que instala `dbt deps`. |
| `target/compiled/` | SQL compilado (el `SELECT` con el Jinja resuelto). En Studio, **Compile** o **Invocation History**. |
| `target/run/` | SQL ejecutado (con el DDL o DML completo). |
| `target/manifest.json` | Descripción completa del proyecto y su DAG. |
| `target/run_results.json` | Resultado de la última ejecución. |
| `logs/dbt.log` | Log detallado de las ejecuciones. En Studio, **Invocation History**. |

*Dónde está cada cosa*

## Plantillas rápidas

``` yaml title="Source con frescura (capítulo 4)"
sources:
  - name: airbnb
    schema: raw
    tables:
      - name: reviews
        identifier: raw_reviews
        config:
          loaded_at_field: date
          freshness:
            warn_after: {count: 1, period: hour}
            error_after: {count: 24, period: hour}
```

``` sql title="Modelo incremental con merge (capítulo 6)"
{{ config(materialized='incremental', incremental_strategy='merge',
          unique_key='review_id', on_schema_change='fail') }}
SELECT ...
FROM {{ ref('src_reviews') }}
{% if is_incremental() %}
WHERE review_date > (SELECT MAX(review_date) FROM {{ this }})
{% endif %}
```

``` yaml title="Snapshot (capítulo 7)"
snapshots:
  - name: scd_raw_listings
    relation: source('airbnb', 'listings')
    config:
      unique_key: id
      strategy: timestamp
      updated_at: updated_at
      hard_deletes: invalidate
```

``` yaml title="Tests genéricos y configuración (capítulo 10)"
models:
  - name: dim_listings_cleansed
    columns:
      - name: listing_id
        data_tests: [unique, not_null]
      - name: host_id
        data_tests:
          - relationships:
              arguments: {to: ref('dim_hosts_cleansed'), field: host_id}
              config: {severity: warn}
```

``` yaml title="Unit test (capítulo 10)"
unit_tests:
  - name: test_logica
    model: mi_modelo
    given:
      - input: ref('modelo_entrada')
        rows: [{id: 1, valor: 0}]
    expect:
      rows: [{id: 1, valor_corregido: 1}]
```
