# Comandos frecuentes

| Comando | Uso |
| --- | --- |
| `dbt parse` | Analizar definiciones |
| `dbt compile --select modelo` | Inspeccionar SQL |
| `dbt ls --select modelo+` | Comprobar selección |
| `dbt run --select modelo` | Construir modelo |
| `dbt build --select +modelo` | Construir y validar dependencias |
| `dbt test --select modelo` | Comprobar tests |
| `dbt seed` | Cargar referencias CSV |
| `dbt snapshot` | Capturar cambios |
| `dbt source freshness` | Comprobar frescura |
| `dbt deps` | Resolver paquetes |
| `dbt retry` | Recuperar ejecución según soporte |

Ejecuta estos comandos desde Studio IDE cuando sean compatibles con el motor configurado. Evita `--full-refresh` en producción sin autorización y evaluación previa.
