# Semana 04 · Jinja, macros y parametrización

**6 horas** · Objetivo: generar SQL reutilizable sin convertir el proyecto en código difícil de mantener.

## Bloque 6. Jinja

### 6.1–6.4. Expresiones, variables, condicionales y bucles

Jinja genera SQL antes de ejecutarlo. `{{ ... }}` emite una expresión, `{% ... %}` controla el flujo y `{# ... #}` introduce comentarios.

```sql
{% set methods = ['card', 'cash', 'transfer'] %}
select order_id,
{% for method in methods %}
    sum(case when payment_method = '{{ method }}'
        then amount else 0 end) as {{ method }}_amount
    {% if not loop.last %},{% endif %}
{% endfor %}
from {{ ref('stg_payments') }}
group by order_id
```

### 6.5–6.8. Macros y contexto

```sql title="macros/normalize_text.sql"
{% macro normalize_text(column_name) %}
    lower(trim({{ column_name }}))
{% endmacro %}
```

```sql
select {{ normalize_text('city') }} as city
from {{ source('ecommerce', 'customers') }}
```

`var()` parametriza el proyecto; `env_var()` accede al entorno; `target` identifica el entorno activo; `this` referencia el modelo; `execute` permite controlar consultas durante el análisis y compilación. No almacenes secretos en el repositorio.

### 6.9–6.10. run_query y hooks

`run_query()` ejecuta consultas desde Jinja; puede generar costes incluso al compilar. Protege el acceso a resultados mediante `if execute`. Los hooks `pre_hook`/`post_hook` actúan sobre recursos y `on-run-start`/`on-run-end` sobre comandos compatibles. Evita operaciones con efectos secundarios sin revisar su contexto y transacciones.

```yaml title="dbt_project.yml"
on-run-start:
  - "{{ log('Inicio de ejecución', info=True) }}"
```

### 6.11–6.13. Paquetes y compilación

Instala paquetes compatibles fijando versiones en `packages.yml`; conserva el lock cuando corresponda. Explora `dbt_utils.generate_surrogate_key`, `deduplicate` y `date_spine`. Desde Studio IDE ejecuta `dbt deps` y `dbt compile --select nombre_modelo` si están disponibles en vuestro motor.

## Práctica y aceptación

Crea una macro de normalización, otra de conversión monetaria y una variable de lookback. Inspecciona SQL compilado. Introduce un fallo de Jinja y corrígelo. Las macros deben tener argumentos claros y no duplicar funciones existentes.
