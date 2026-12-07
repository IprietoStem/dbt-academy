# Semana 03 · Materializaciones e incrementales

**6 horas** · Objetivo: elegir materializaciones y procesar cambios sin duplicados ni pérdida de información.

## Bloque 4. Materializaciones (3 h)

| Estrategia | Uso | Riesgo |
| --- | --- | --- |
| view | Staging simple | Cadenas costosas de vistas |
| table | Marts de consumo | Reconstrucción completa |
| ephemeral | SQL auxiliar como CTE | SQL compilado complejo |
| incremental | Tablas de gran tamaño | Cambios tardíos y claves |
| materialized_view | Resultados precomputados | Compatibilidad del adaptador |

=== "Vista"

    ```sql
    {{ config(materialized='view') }}
    select * from {{ ref('stg_orders') }}
    ```

=== "Tabla"

    ```sql
    {{ config(materialized='table') }}
    select * from {{ ref('stg_orders') }}
    ```

=== "Incremental"

    ```sql
    {{ config(materialized='incremental', unique_key='order_id') }}
    select * from {{ ref('stg_orders') }}
    ```

## Bloque 5. Incrementales (3 h)

### 5.1–5.4. Estrategia y clave

Primera carga completa; después se seleccionan filas afectadas. `is_incremental()` comprueba el modo de ejecución, `this` referencia la tabla actual y `unique_key` permite identificar filas para merge. Append solo inserta; merge inserta/actualiza; delete+insert reemplaza claves; insert_overwrite reemplaza conjuntos o particiones; microbatch procesa lotes temporales. La compatibilidad depende del adaptador.

```sql title="Ejemplo Snowflake: pedidos sin dependencias cambiantes"
{{ config(materialized='incremental', unique_key='order_id',
          incremental_strategy='merge', on_schema_change='fail') }}
select *
from {{ ref('stg_orders') }}
{% if is_incremental() %}
where updated_at >= (
    select dateadd(day, -3,
        coalesce(max(updated_at), '1900-01-01'::timestamp_ntz))
    from {{ this }}
)
{% endif %}
```

### 5.5–5.9. Duplicados, tardíos, evolución e idempotencia

Deduplica mediante `row_number()` con desempate determinista. La ventana de tres días es ilustrativa: no cubre retrasos mayores. Si un mart depende de pagos y pedidos, identifica cambios en ambas fuentes. `on_schema_change` no rellena automáticamente el histórico. El borrado en RAW no implica borrado automático del destino.

!!! warning "Full refresh"
    `dbt run --select nombre_modelo --full-refresh` reconstruye el modelo. En producción requiere evaluar costes, dependencias, permisos y recuperación.

## Práctica y aceptación

Carga inicial, inserción, actualización, repetición y registro tardío. Compara contra una reconstrucción completa de control. Comprueba que la clave no es nula ni duplicada. Documenta qué ocurre ante eliminaciones y cambios fuera de ventana.
