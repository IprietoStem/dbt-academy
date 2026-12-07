# Jobs y CI/CD en dbt Cloud

## Desarrollo y validación

Crea un entorno Development y un entorno de CI autorizado. Configura integración Git y revisiones. El CI Job debe ejecutar validaciones en un esquema aislado por PR y, si está disponible, aprovechar el estado de referencia.

## Despliegue de formación

Configura un Deployment Job con credenciales de servicio y entorno separado de desarrollo. Ejemplo de secuencia de comandos compatibles:

```bash
dbt source freshness
dbt build
```

Ajusta el comportamiento ante warnings y errores. Configura notificaciones, horarios y retención de artefactos. No asumas que todos los comandos están disponibles en todas las versiones.

## Dos pipelines distintos

El pipeline del portal Zensical compila Markdown en HTML. El pipeline dbt ejecuta transformaciones sobre Snowflake. No necesitan compartir credenciales, runner ni repositorio.
