# Estándares de desarrollo

Seguimos la convención del curso y de la Guía de aprendizaje de dbt.

## Capas y nombres de modelos

| Capa | Prefijo | Carpeta | Ejemplo | Una fila por… |
| --- | --- | --- | --- | --- |
| Source models | `src_` | `models/src/` | `src_listings` | registro de origen |
| Dimensiones | `dim_` | `models/dim/` | `dim_listings_cleansed` | entidad |
| Hechos | `fct_` | `models/fct/` | `fct_reviews` | evento |
| Marts | `mart_` | `models/mart/` | `mart_fullmoon_reviews` | lo que pida la pregunta de negocio |
| Seeds | `seed_` | `seeds/` | `seed_full_moon_dates` | fila del CSV |
| Snapshots | `scd_` | `snapshots/` | `scd_raw_listings` | versión de un registro |

!!! note "Otras convenciones"

    La guía de estilo de dbt Labs usa `stg_` en lugar de `src_` y añade una capa `int_` para lógica intermedia reutilizable. Si un modelo intermedio hace falta, usa `int_` (por ejemplo, `int_reviews_por_listing`), pero no mezcles `src_` y `stg_` en el mismo proyecto.

## Columnas

| Tipo | Convención | Ejemplo |
| --- | --- | --- |
| Claves | `_id` | `listing_id` |
| Fechas | `_date` | `review_date` |
| Timestamps | `_at` | `updated_at` |
| Booleanos | `is_`, `has_` | `is_superhost` |

## Reglas

- `snake_case` en ficheros, modelos y columnas; palabras clave SQL en mayúsculas.
- Siempre `ref()` y `source()`, nunca nombres físicos.
- Granularidad explícita y documentada; clave primaria con tests `unique` y `not_null`.
- CTE de importación al principio; columnas explícitas en el `SELECT` final de los modelos de consumo.
- Un modelo, una responsabilidad. Sin lógica duplicada.
- Pasa **Lint** y **Format** en Studio antes del commit.
- No incluyas credenciales ni datos del cliente en ejemplos.

## Definition of done

- [ ] SQL revisado y ejecutado en tu esquema de desarrollo.
- [ ] Clave y granularidad verificadas.
- [ ] Tests y documentación actualizados.
- [ ] Impacto en los modelos posteriores analizado (`dbt ls --select modelo+`).
- [ ] PR aprobada y CI satisfactorio.
- [ ] Política de backfill definida cuando proceda.
