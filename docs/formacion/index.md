# Plan de formación

**48 horas · 8 semanas · 6 horas por semana.** Se presupone conocimiento de SQL y bases de datos. Cada bloque combina demostración, práctica guiada y trabajo autónomo.

| Semana | Contenido | Entregable |
| --- | --- | --- |
| [01](semana-01.md) | Fundamentos y Cloud | Conexión y primer modelo |
| [02](semana-02.md) | Modelado | DAG por capas |
| [03](semana-03.md) | Incrementales | Carga idempotente |
| [04](semana-04.md) | Jinja y macros | Macros reutilizables |
| [05](semana-05.md) | Testing, seeds y snapshots | Controles de calidad |
| [06](semana-06.md) | Documentación, linaje y selección | Proyecto documentado |
| [07](semana-07.md) | CI/CD, operaciones | Job y PR validados |
| [08](semana-08.md) | PoC | Demostración del equipo |

## Caso común: comercio electrónico

Se utiliza la base de datos ficticia `TRAINING`, con esquema de origen `RAW` y esquemas de salida individuales `DEV_<USUARIO>`. Los datos son sintéticos; se pueden adaptar los ejercicios al proyecto Airbnb del curso sin cambiar los conceptos.

| Fuente | Columnas de referencia |
| --- | --- |
| `RAW_CUSTOMERS` | `customer_id`, `customer_name`, `city`, `updated_at` |
| `RAW_ORDERS` | `order_id`, `customer_id`, `order_date`, `status`, `updated_at`, `ingested_at` |
| `RAW_PAYMENTS` | `payment_id`, `order_id`, `amount`, `payment_status`, `updated_at` |
| `RAW_PRODUCTS` | `product_id`, `product_name`, `category` |
| `RAW_ORDER_ITEMS` | `order_item_id`, `order_id`, `product_id`, `quantity`, `unit_price` |

Las páginas son material inicial para una academia: ejemplos, ejercicios y enlaces. No constituyen un proyecto dbt ejecutable completo.
