# Semana 06 · Documentación, linaje y selección

**Duración:** 6 horas · **Objetivo:** navegar proyectos complejos y ejecutar solo los recursos necesarios.

## Bloque 9. Documentación (2 h)

Describe granularidad, semántica, unidades, nulos y responsables mediante YAML. Los docs blocks permiten reutilizar descripciones. Con la configuración `persist_docs` (`+persist_docs: {relation: true, columns: true}` en `dbt_project.yml`), dbt copia las descripciones a los comentarios de tablas y columnas en Snowflake, de modo que también se ven fuera de dbt. Catalog muestra metadatos y linaje según las funciones habilitadas; una Exposure documenta un consumidor externo, sin actualizarlo.

```yaml title="models/exposures.yml"
version: 2
exposures:
  - name: executive_dashboard
    type: dashboard
    maturity: medium
    depends_on:
      - ref('dim_listings_w_hosts')
      - ref('mart_fullmoon_reviews')
    owner:
      name: Equipo de analítica
      email: analitica@empresa.com
```

`analyses/` contiene consultas auxiliares compilables que no crean tablas o vistas con `dbt run`.

### Publicar la documentación en dbt

!!! warning "Fusion v2 no publica dbt Docs"

    El entorno de desarrollo usa **v2 Stable (Fusion)**, que no genera la documentación clásica de dbt Docs. El procedimiento validado en el equipo es:

    1. Crear un entorno de Deployment para documentación con la versión **v1 Latest**.
    2. Crear en ese entorno un job con el comando `dbt compile` y la opción **Generate docs on run** activada.
    3. Ejecutar el job.
    4. En la configuración del proyecto, en **Artifacts → Documentation**, asociar ese job.

    Después, la documentación aparece en el menú **Documentation** del proyecto.

## Bloque 10. Ejecución y selección (4 h)

| Selector | Resultado |
| --- | --- |
| `dim_listings_cleansed` | El modelo |
| `+dim_listings_cleansed` | Ancestros y modelo |
| `dim_listings_cleansed+` | Modelo y descendientes |
| `+dim_listings_cleansed+` | Ambos |
| `1+dim_listings_cleansed` | Padres directos y modelo |
| `@dim_listings_cleansed` | Descendientes y los ancestros que necesitan |
| `tag:fact,path:models/fct` | Intersección (cumple las dos) |
| `tag:fact path:models/mart` | Unión (cumple alguna) |

```bash
dbt ls --select "dim_listings_cleansed+"
dbt build --select "tag:fact" --exclude "mart_fullmoon_reviews"
dbt build --select "+exposure:executive_dashboard"
```

Los selectores YAML centralizan selecciones complejas. `threads` controla la concurrencia, limitada por DAG y warehouse. `dbt run` construye modelos; `dbt build` incluye pruebas y otros recursos seleccionados.

### State y Defer

State compara definiciones con un manifiesto de referencia. Defer puede resolver referencias no construidas localmente hacia relaciones de otro entorno. En Cloud configura el entorno de referencia autorizado en las opciones de desarrollo o CI, según plan y versión. No confundir cambios de código con cambios de datos. Revisa permisos y riesgo de combinar entornos.

### Recuperación

Identifica el primer nodo fallido, conserva artefactos, corrige el problema y reejecuta solo lo necesario. Usa `dbt retry` si está disponible y resulta adecuado; valida también los nodos omitidos.

## Práctica y aceptación

Documenta tres modelos, añade tags y una Exposure. Predice qué recursos seleccionará cada comando y compruébalo con `dbt ls`. Simula un error y recupera su flujo. En Cloud, explora State/Defer si el plan y permisos lo permiten.
