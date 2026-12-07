# Semana 01 · Fundamentos y configuración

**6 horas** · Objetivo: conectar dbt Cloud con Snowflake y ejecutar el primer modelo sin herramientas locales.

## Bloque 1. Fundamentos (3 h)

### 1.1–1.4. dbt, ELT y sus motores

dbt transforma datos ya cargados en la plataforma. A diferencia de ETL, ELT carga primero y transforma después. dbt no sustituye una herramienta de ingesta. Core es un motor/CLI, Fusion es otro motor y dbt Cloud es la plataforma gestionada; las funcionalidades dependen de la versión y del plan.

```mermaid
graph LR
    A[Origen] --> B[Ingesta]
    B --> C[Snowflake RAW]
    C --> D[dbt Cloud]
    D --> E[Snowflake Marts]
    E --> F[BI]
```

### 1.5–1.7. Compilación, DAG y ciclo de desarrollo

El motor analiza SQL, YAML y Jinja, resuelve las dependencias, genera SQL y lo ejecuta en el warehouse. El DAG evita ciclos y ordena recursos. El flujo habitual es rama → cambio → ejecución en DEV → tests → PR → CI → despliegue.

## Bloque 2. Configuración (3 h)

### 2.1–2.4. Studio IDE y estructura

No instales Core, VS Code ni uv en el equipo restringido. Configura conexión, repositorio y credenciales en dbt Cloud. Abre Studio IDE e inicializa el proyecto solo si está vacío. El fichero `dbt_project.yml` debe estar en la raíz configurada del proyecto; el nombre del repositorio puede ser distinto.

### 2.5–2.8. Proyecto, credenciales y entornos

```yaml title="dbt_project.yml"
name: ecommerce_analytics
version: '1.0.0'
profile: ecommerce_analytics
model-paths: [models]
models:
  ecommerce_analytics:
    staging:
      +materialized: view
    marts:
      +materialized: table
```

`profiles.yml` no se sube a Studio IDE: su equivalente es la configuración gestionada de conexiones, credenciales y entornos. Usa el schema DEV individual para escribir y RAW para leer mediante `source()`. Las credenciales y métodos de autenticación deben seguir la política de la empresa.

### 2.9. Comandos

```bash
dbt parse
dbt compile
dbt run --select stg_customers
```

## Práctica y aceptación

Crea la rama de trabajo, comprueba los datos fuente de formación y construye `stg_customers`. Comprueba en Snowflake que el objeto aparece en DEV y que RAW no se modifica. Consulta la [guía de configuración](../dbt-cloud/configuracion.md).

??? success "Resultado esperado"
    Conexión operativa, SQL compilado y un modelo accesible en el esquema de desarrollo. No se requieren credenciales en Git.
