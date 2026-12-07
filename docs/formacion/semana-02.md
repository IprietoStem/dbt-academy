# Semana 02 · Modelado y arquitectura

**6 horas** · Objetivo: construir un DAG mantenible, con fuentes declaradas y granularidad explícita.

## Bloque 3. Modelos

### 3.1–3.5. SQL, ref, source y dependencias

`source()` identifica tablas externas; `ref()` identifica recursos gestionados por dbt y permite resolver dependencias y entornos. Evita referencias físicas entre modelos.

```yaml title="models/staging/_ecommerce__sources.yml"
version: 2
sources:
  - name: ecommerce
    database: TRAINING
    schema: RAW
    tables:
      - name: orders
        identifier: RAW_ORDERS
      - name: customers
        identifier: RAW_CUSTOMERS
      - name: payments
        identifier: RAW_PAYMENTS
```

```sql title="models/staging/stg_orders.sql"
select
    cast(order_id as number) as order_id,
    cast(customer_id as number) as customer_id,
    cast(order_date as date) as order_date,
    lower(trim(status)) as order_status,
    cast(updated_at as timestamp_ntz) as updated_at
from {{ source('ecommerce', 'orders') }}
```

### 3.6. Capas

```mermaid
graph LR
    R1[RAW_ORDERS] --> S1[stg_orders]
    R2[RAW_PAYMENTS] --> S2[stg_payments]
    S2 --> I[int_orders__payments]
    S1 --> F[fct_orders]
    I --> F
```

Staging normaliza tipos y nombres; Intermediate encapsula joins y lógica reutilizable; Marts representa entidades o hechos listos para consumo. Son convenciones de diseño, no carpetas obligatorias.

```sql title="models/intermediate/int_orders__payments.sql"
select order_id, sum(amount) as total_paid
from {{ ref('stg_payments') }}
where payment_status = 'completed'
group by order_id
```

```sql title="models/marts/fct_orders.sql"
select o.order_id, o.customer_id, o.order_date,
       o.order_status, o.updated_at,
       coalesce(p.total_paid, 0) as total_paid
from {{ ref('stg_orders') }} o
left join {{ ref('int_orders__payments') }} p
  on o.order_id = p.order_id
```

### 3.7–3.10. Granularidad, nombres, herencia y modularidad

`fct_orders`: una fila por pedido; `fct_order_items`: una por línea; `dim_customers`: una por cliente. Agrega pagos antes de unirlos con pedidos para evitar multiplicación de filas. Usa `stg_`, `int_`, `dim_`, `fct_` y nombres descriptivos. Las configuraciones específicas del recurso prevalecen normalmente sobre las generales del proyecto. Divide modelos por responsabilidades, no por cada CTE.

## Práctica y aceptación

Declara también productos y líneas de pedido; construye sus modelos de staging y dos dimensiones. Comprueba el DAG y ejecuta `dbt build --select +fct_orders`. Verifica unicidad de `order_id` y total de pagos contra RAW.
