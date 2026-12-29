# Configuración de dbt Cloud y Snowflake

Esta guía presupone una cuenta de formación autorizada. No requiere instalar software en el ordenador del cliente.

## Conexión

| Parámetro | Ejemplo | Función |
| --- | --- | --- |
| Account | Identificador de la cuenta | Localiza Snowflake |
| Database | AIRBNB | Base de datos |
| Warehouse | COMPUTE_WH | Cómputo |
| Role | TRANSFORM | Permisos |
| Schema | DEV_<USUARIO> | Destino de desarrollo |
| Threads | 4 | Concurrencia inicial |

Los valores son ilustrativos. Comprueba en Snowflake con `SELECT CURRENT_WAREHOUSE(), CURRENT_ROLE();` y `SHOW WAREHOUSES;`.

Configura Connection, proyecto, repositorio, entorno Development y credenciales de desarrollo. El entorno de desarrollo usa la versión **v2 Stable (Fusion)**. Utiliza el método de autenticación autorizado (por ejemplo, key pair u OAuth si está disponible). No reutilices contraseñas de Google ni incluyas claves privadas en Git.

## Studio IDE

Abre el entorno de desarrollo, selecciona una rama, crea archivos SQL/YAML y usa Preview, Compile y la barra de comandos. Inicializa solo un proyecto vacío. El nombre del repositorio no tiene por qué coincidir con `name` de `dbt_project.yml`.

```mermaid
graph LR
    A[AIRBNB.RAW] --> B[dbt Studio IDE]
    B --> C[AIRBNB.DEV_USUARIO]
```

!!! tip "RAW frente a DEV"
    RAW es el origen de los datos. DEV es el destino de las transformaciones. Declara RAW mediante `source()` y conserva el aislamiento entre desarrolladores.
