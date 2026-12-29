# Jobs y CI/CD en dbt Cloud

## Desarrollo y validación

Crea un entorno Development y un entorno de CI autorizado. Configura integración Git y revisiones. El CI Job debe ejecutar validaciones en un esquema aislado por PR y, si está disponible, aprovechar el estado de referencia.

## Despliegue de formación

Configura un Deployment Job con credenciales de servicio y entorno separado de desarrollo. Ejemplo de secuencia de comandos compatibles:

```bash
dbt source freshness
dbt snapshot
dbt build --exclude-resource-type unit_test
```

Los snapshots van antes del build para que los modelos lean el histórico actualizado. Los unit tests se validan en CI y se excluyen en producción.

Ajusta el comportamiento ante warnings y errores. Configura notificaciones, horarios y retención de artefactos. No asumas que todos los comandos están disponibles en todas las versiones.

## Publicar la documentación

El entorno de desarrollo usa Fusion v2, que no publica dbt Docs clásico. Para publicarlo:

1. Crea un entorno de Deployment con la versión **v1 Latest**.
2. Crea un job con el comando `dbt compile` y activa **Generate docs on run**.
3. Ejecuta el job.
4. En la configuración del proyecto, en **Artifacts → Documentation**, asocia ese job.

!!! warning "El job no ve tus cambios locales"

    Un job ejecuta el código de la rama configurada en su entorno. Lo que no has subido a esa rama no aparece en la ejecución.

## Dos pipelines distintos

El pipeline del portal Zensical compila Markdown en HTML. El pipeline dbt ejecuta transformaciones sobre Snowflake. No necesitan compartir credenciales, runner ni repositorio.
