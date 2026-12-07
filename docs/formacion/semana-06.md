# Semana 06 · Documentación, linaje y selección

**6 horas** · Objetivo: navegar proyectos complejos y ejecutar solo los recursos necesarios.

## Bloque 9. Documentación (2 h)

Describe granularidad, semántica, unidades, nulos y responsables mediante YAML. Los docs blocks permiten reutilizar descripciones. Catalog muestra metadatos y linaje según las funciones habilitadas; una Exposure documenta un consumidor externo, sin actualizarlo.

```yaml title="models/exposures.yml"
version: 2
exposures:
  - name: sales_dashboard
    type: dashboard
    maturity: medium
    depends_on:
      - ref('fct_orders')
    owner:
      name: Training Team
      email: training@example.com
```

`analyses/` contiene consultas auxiliares compilables que no crean tablas o vistas con `dbt run`.

## Bloque 10. Ejecución y selección (4 h)

| Selector | Resultado |
| --- | --- |
| `fct_orders` | El modelo |
| `+fct_orders` | Ancestros y modelo |
| `fct_orders+` | Modelo y descendientes |
| `+fct_orders+` | Ambos |
| `1+fct_orders` | Padres directos y modelo |
| `@fct_orders` | Descendientes y ancestros necesarios |
| `tag:daily,tag:finance` | Intersección |
| `tag:daily tag:finance` | Unión |

```bash
dbt ls --select "fct_orders+"
dbt build --select "tag:daily" --exclude "tag:experimental"
dbt build --select "+exposure:sales_dashboard"
```

Los selectores YAML centralizan selecciones complejas. `threads` controla la concurrencia, limitada por DAG y warehouse. `dbt run` construye modelos; `dbt build` incluye pruebas y otros recursos seleccionados.

### State y Defer

State compara definiciones con un manifiesto de referencia. Defer puede resolver referencias no construidas localmente hacia relaciones de otro entorno. En Cloud configura el entorno de referencia autorizado en las opciones de desarrollo o CI, según plan y versión. No confundir cambios de código con cambios de datos. Revisa permisos y riesgo de combinar entornos.

### Recuperación

Identifica el primer nodo fallido, conserva artefactos, corrige el problema y reejecuta solo lo necesario. Usa `dbt retry` si está disponible y resulta adecuado; valida también los nodos omitidos.

## Práctica y aceptación

Documenta tres modelos, añade tags y una Exposure. Predice qué recursos seleccionará cada comando y compruébalo con `dbt ls`. Simula un error y recupera su flujo. En Cloud, explora State/Defer si el plan y permisos lo permiten.
