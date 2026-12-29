# Resolución de problemas

Errores más habituales, agrupados por fase. Basado en el capítulo 3.7 y el Anexo C de la Guía de aprendizaje de dbt; el método general de depuración está en su capítulo 13.

!!! tip "Antes de nada"

    1. Busca el **primer** error del log, no el último: los modelos que aparecen como `SKIP` solo fallan porque falló uno anterior.
    2. Mira el SQL compilado: **Compile** en Studio, o el detalle del nodo en **Invocation History**.
    3. Ejecuta ese SQL directamente en Snowflake. Así sabes si el problema es de dbt o de la consulta.

## Conexión

| Mensaje o síntoma | Causa | Solución |
|---|---|---|
| `JWT token is invalid` | La clave pública asignada al usuario no corresponde a la privada, o se copió con cabeceras | `ALTER USER ... SET RSA_PUBLIC_KEY='...'` sin las líneas `BEGIN`/`END` |
| **Test connection** falla | Cuenta, usuario, rol o warehouse mal escritos en la conexión o en tus credenciales | Revisa los valores con `SELECT CURRENT_ACCOUNT(), CURRENT_ROLE(), CURRENT_WAREHOUSE();` |
| `Env var required but not provided` | Falta una variable de entorno usada con `env_var()` | Defínela en el entorno de dbt (empieza por `DBT_`) o añade un valor por defecto |

## Análisis y compilación

| Mensaje o síntoma | Causa | Solución |
|---|---|---|
| `Parsing Error ... mapping values are not allowed` | YAML mal sangrado o con `:` sin comillas | Revisa la sangría y entrecomilla los valores con `:` |
| `depends on a node named '...' which was not found` | `ref()` o `source()` con un nombre que no existe | Corrige el nombre y comprueba que la source está declarada |
| `Found a cycle` | Dos modelos se referencian mutuamente | Mueve la lógica común a un tercer modelo |
| `Required var '...' not found` | `var()` sin valor por defecto ni definición | Defínela en `dbt_project.yml` o con `--vars` |
| Avisos de deprecación sobre `tests:` o `arguments` | Sintaxis antigua de tests | Usa `data_tests:` y los parámetros bajo `arguments:` |
| Un modelo referencia a otro desactivado | El modelo de destino tiene `enabled: false` | Reactívalo o elimina la dependencia |
| `Compilation Error` en Jinja | Bloque sin cerrar, comillas o filtro mal escrito | Compila solo ese modelo y revisa el SQL generado |

## Ejecución en Snowflake

| Mensaje o síntoma | Causa | Solución |
|---|---|---|
| `Object '...' does not exist or not authorized` | El objeto no existe o el rol no tiene permisos (Snowflake usa el mismo mensaje para las dos cosas) | Comprueba el nombre completo y los `GRANT`; en Slim CI, añade `--defer` |
| `Insufficient privileges to operate on schema` | El rol no puede crear objetos en el esquema | `GRANT ALL ON SCHEMA ... TO ROLE TRANSFORM` |
| `No active warehouse selected` | La conexión no tiene warehouse o el rol no puede usarlo | Revisa el warehouse de la conexión y `GRANT USAGE` |
| `Numeric value '...' is not recognized` | Conversión de texto a número con caracteres extra (`$`, `,`) | Limpia el texto o usa `TRY_TO_NUMBER` |
| `syntax error ... unexpected ';'` | El modelo termina en punto y coma | Quita el `;` final |
| `COPY INTO` carga 0 filas | El fichero ya se cargó en esa tabla | Vacía la tabla o usa `FORCE = TRUE` |
| El objeto aparece en `DEV_MART` y no en `MART` | Comportamiento por defecto de `generate_schema_name` | Es lo esperado; ver semana 02, apartado 3.6 |

## Incrementales y snapshots

| Mensaje o síntoma | Causa | Solución |
|---|---|---|
| El incremental falla tras añadir una columna | `on_schema_change: fail` | `--full-refresh` o cambia la opción |
| La tabla incremental tiene duplicados | `merge` sin `unique_key`, o `append` con datos repetidos | Define `unique_key` y un test `unique` |
| `Duplicate row detected during DML action` | La `unique_key` no es única en los datos nuevos | Revisa la granularidad y deduplica antes del `merge` |
| Faltan registros que llegaron tarde | El filtro incremental es demasiado estricto | Amplía la ventana con un margen (*lookback*) |
| Vistas antiguas de modelos `ephemeral` | dbt no borra los objetos que ya no crea | Bórralas a mano, después de comprobar que nadie las usa |
| Se perdió el histórico de un snapshot | Se borró o reconstruyó la tabla del snapshot | No se puede regenerar: recupera con Time Travel si aún es posible |

## Tests y CI

| Mensaje o síntoma | Causa | Solución |
|---|---|---|
| `Got N results, configured to fail if != 0` | Hay filas que incumplen la regla | Ejecuta el SQL compilado del test en Snowflake para verlas |
| Un unit test no encuentra las columnas de entrada | Los modelos de entrada no existen todavía | `dbt run -s +modelo --empty` |
| Tests que fallan con `--empty` | Necesitan datos (recuentos, cuantiles) | Exclúyelos de la validación rápida con un tag |
| El CI no encuentra el artefacto de producción | El job de producción nunca se ejecutó | Ejecútalo una vez a mano |
| El CI construye todo el proyecto | No se compara con el estado de producción | Revisa el entorno de referencia (*defer*) y `state:modified+` |
| `Freshness` en `ERROR STALE` | La ingesta no ha traído datos recientes | Revisa el pipeline de origen antes de construir |

## dbt Studio y Orchestration

| Mensaje o síntoma | Causa | Solución |
|---|---|---|
| El job no incluye tus cambios | El job usa el código de la rama configurada, no lo que tienes en Studio | Haz commit y merge (o apunta el job a tu rama en pruebas) |
| No aparece la documentación | El entorno usa Fusion v2, que no publica dbt Docs | Job en un entorno v1 Latest con **Generate docs on run** (semana 06) |
| No encuentras el log de una ejecución | Studio no guarda ficheros `logs/` visibles | **Invocation History** en Studio; **Run History** en Orchestration |

## Runbook mínimo

1. Identifica el primer error, no solo el último nodo omitido.
2. Determina el impacto, el entorno y quién consume los datos afectados.
3. Conserva logs y artefactos según la política del equipo.
4. Reproduce y corrige en tu esquema de desarrollo, nunca en producción.
5. Valida con tests y revisión en una PR.
6. Recupera los recursos afectados y registra la causa raíz.
