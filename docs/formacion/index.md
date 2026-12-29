# Plan de formación

**48 horas · 8 semanas · 6 horas por semana.** Se presupone conocimiento de SQL y bases de datos. Cada bloque combina demostración, práctica guiada y trabajo autónomo.

| Semana | Contenido | Entregable |
| --- | --- | --- |
| [01](semana-01.md) | Fundamentos de dbt y Snowflake, configuración de dbt Studio | Conexión y primeros modelos `src_` |
| [02](semana-02.md) | Modelos, capas y configuración | DAG `src → dim → fct → mart` |
| [03](semana-03.md) | Materializaciones e incrementales | Carga idempotente de `fct_reviews` |
| [04](semana-04.md) | Jinja, macros y parametrización | Macros reutilizables |
| [05](semana-05.md) | Testing, seeds y snapshots | Controles de calidad e histórico |
| [06](semana-06.md) | Documentación, linaje y selección | Proyecto documentado |
| [07](semana-07.md) | CI/CD y operaciones | Job y PR validados |
| [08](semana-08.md) | PoC | Demostración del equipo |

## Material de referencia

La formación sigue el orden de la **Guía de aprendizaje de dbt v1.0** y del curso de Udemy que hace todo el equipo, *The Complete dbt Bootcamp*. Cada semana indica los capítulos de la guía en los que se basa.

- **Guía de aprendizaje de dbt v1.0:** la explicación completa de cada concepto.
- **Chuleta de dbt v1.0:** comandos y plantillas. Su versión adaptada a dbt Studio está en [Comandos](../referencia/comandos.md).
- **Guía de dbt Studio y Orchestration:** cómo se ejecuta todo esto en nuestra cuenta de dbt.

## Entorno de trabajo

!!! warning "La guía usa dbt Core; nosotros, dbt Studio"

    La guía y el curso trabajan con **dbt Core** en local: terminal, VS Code, `uv` y `profiles.yml`. En el equipo se trabaja en **dbt Studio**, desde el navegador y sin instalar nada:

    - Los comandos `dbt ...` se escriben en la barra de comandos de Studio, o se usan los botones equivalentes (Build, Compile, Preview).
    - `profiles.yml` no existe: la conexión y las credenciales se configuran en dbt (ver [Configuración](../dbt-cloud/configuracion.md)).
    - Lo que se hace en el terminal del curso tiene su equivalente en [Equivalencias Core → Studio](../dbt-cloud/equivalencias.md).

!!! note "Versión del motor"

    El entorno de desarrollo usa **v2 Stable (Fusion)**. La guía está escrita para dbt Core 1.11, así que algún comando o mensaje puede variar ligeramente. La publicación de la documentación (dbt Docs) necesita un entorno con **v1 Latest**, como se explica en la semana 06.

## Caso común: Airbnb

Todas las semanas usan el mismo caso: el proyecto **Airbnb** del curso, con anuncios, anfitriones y reseñas de Berlín. Los datos se cargan en la semana 01 desde un bucket público de S3.

| Objeto en Snowflake | Uso |
| --- | --- |
| `AIRBNB.RAW` | Tablas de origen. Solo se leen, mediante `source()`. |
| `AIRBNB.DEV` | Esquema de desarrollo del curso. En nuestra cuenta, cada persona escribe en su propio esquema `DEV_<USUARIO>`. |
| `COMPUTE_WH` | Warehouse que ejecuta las consultas. |
| `TRANSFORM` | Rol con el que trabaja dbt. |

| Tabla de origen | Columnas | Una fila por… |
| --- | --- | --- |
| `RAW_LISTINGS` | `id`, `listing_url`, `name`, `room_type`, `minimum_nights`, `host_id`, `price`, `created_at`, `updated_at` | anuncio |
| `RAW_HOSTS` | `id`, `name`, `is_superhost`, `created_at`, `updated_at` | anfitrión |
| `RAW_REVIEWS` | `listing_id`, `date`, `reviewer_name`, `comments`, `sentiment` | reseña (no tiene clave propia) |

El DAG que se construye a lo largo de la formación es:

```mermaid
graph LR
    RL[RAW_LISTINGS] --> SL[src_listings]
    RH[RAW_HOSTS] --> SH[src_hosts]
    RR[RAW_REVIEWS] --> SR[src_reviews]
    SL --> DL[dim_listings_cleansed]
    SH --> DH[dim_hosts_cleansed]
    DL --> DLH[dim_listings_w_hosts]
    DH --> DLH
    SR --> FR[fct_reviews]
    FR --> MF[mart_fullmoon_reviews]
    SEED[seed_full_moon_dates] --> MF
```

La semana 08 (PoC) aplica lo aprendido a un dominio nuevo, a propósito, para comprobar que el equipo sabe diseñar un proyecto desde cero.

Las páginas son material de formación: ejemplos, ejercicios y enlaces. No constituyen un proyecto dbt ejecutable completo.
