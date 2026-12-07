# Estándares de desarrollo

| Convención | Ejemplo |
| --- | --- |
| Staging | `stg_orders` |
| Intermediate | `int_orders__payments` |
| Dimensión | `dim_customers` |
| Hechos | `fct_orders` |
| Agregación | `agg_daily_sales` |
| Snapshot | `snap_customers` |

Usa `snake_case`, granularidad explícita, `ref()` y `source()`, tests de claves, nombres descriptivos y documentación útil. No incluyas credenciales ni datos del cliente en ejemplos. Evita lógica duplicada y `select *` en interfaces de consumo estables.

## Definition of done

- [ ] SQL revisado y ejecutado en DEV.
- [ ] Clave y granularidad verificadas.
- [ ] Tests y documentación actualizados.
- [ ] Impacto downstream analizado.
- [ ] PR aprobada y CI satisfactorio.
- [ ] Política de backfill definida cuando proceda.
