# Semana 05 · Calidad, seeds y snapshots

**6 horas** · Objetivo: validar datos y lógica, y conservar histórico de entidades.

## Bloque 7. Testing (4 h)

### 7.1–7.4. Data tests

Los tests de datos devuelven registros que incumplen reglas. Los genéricos se reutilizan; los singulares son consultas específicas.

```yaml title="models/marts/_models.yml"
version: 2
models:
  - name: fct_orders
    columns:
      - name: order_id
        data_tests: [unique, not_null]
      - name: customer_id
        data_tests:
          - relationships:
              arguments:
                to: ref('dim_customers')
                field: customer_id
      - name: order_status
        data_tests:
          - accepted_values:
              arguments:
                values: [pending, shipped, completed, cancelled]
```

```sql title="tests/assert_nonnegative_payments.sql"
select order_id, total_paid
from {{ ref('fct_orders') }}
where total_paid < 0
```

La regla anterior presupone que los reembolsos se gestionan aparte. La sintaxis YAML depende de la versión del motor.

### 7.5–7.10. Unit tests, freshness, severidad y contratos

Los unit tests validan lógica con entradas y salidas controladas; los data tests comprueban datos reales. Define `warn_after` y `error_after` en freshness sobre una marca de ingesta fiable. Configura `severity`, `warn_if`, `error_if` y `store_failures` según impacto y protección de datos. Los contratos verifican nombres y tipos declarados. `dbt build` coordina construcción y validación según el DAG, pero no revierte automáticamente toda la ejecución.

```bash
dbt source freshness
dbt build --select +fct_orders
```

## Bloque 8. Seeds y snapshots (2 h)

Los seeds versionan pequeñas referencias CSV (no datos sensibles). Los snapshots conservan las versiones observadas de entidades mediante SCD2. Timestamp requiere una marca de actualización fiable; check compara columnas. Las eliminaciones requieren una política y opciones compatibles con el adaptador.

```yaml title="snapshots/customers.yml"
snapshots:
  - name: snap_customers
    relation: source('ecommerce', 'customers')
    config:
      schema: snapshots
      unique_key: customer_id
      strategy: timestamp
      updated_at: updated_at
```

```bash
dbt seed
dbt snapshot
```

## Práctica y aceptación

Implementa los cuatro tests básicos, un singular, un genérico propio, dos unit tests, freshness, un contrato, un seed y un snapshot. Introduce duplicados y cambios de ciudad. Comprueba que el snapshot conserva las versiones observadas y que los tests fallan cuando corresponde.
