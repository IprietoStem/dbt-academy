# Data Engineering Academy

**dbt Cloud · Snowflake · Formación práctica**

Un espacio de aprendizaje y referencia para equipos que van a incorporarse a un proyecto dbt. Ocho semanas, 48 horas de formación guiada y un único caso práctico de principio a fin.

<div class="grid cards" markdown>

-   **Formación de 8 semanas**

    ---

    Desde los fundamentos hasta CI/CD, con prácticas y criterios de aceptación.

    [Empezar la formación](formacion/index.md)

-   **Trabajar en dbt Cloud**

    ---

    Conexiones, Studio IDE, entornos, Git y jobs sin instalaciones locales.

    [Configurar el entorno](dbt-cloud/configuracion.md)

-   **Referencia técnica**

    ---

    Comandos, convenciones y soluciones a errores frecuentes.

    [Consultar comandos](referencia/comandos.md)

-   **Colaboración del equipo**

    ---

    Actualiza el conocimiento desde el navegador y valida el portal.

    [Cómo contribuir](equipo/contribuir.md)

</div>

## Ruta de aprendizaje

```mermaid
graph LR
    A[Fundamentos] --> B[Modelado]
    B --> C[Incrementales]
    C --> D[Macros]
    D --> E[Testing]
    E --> F[Linaje]
    F --> G[CI/CD]
    G --> H[PoC]
```

!!! info "Entorno de trabajo"
    Los ejemplos se centran en dbt Cloud con Snowflake y datos ficticios. El portal no necesita conectarse a Snowflake ni a dbt para generarse. No se incluyen credenciales ni datos del cliente.

## Objetivo final

Ser capaz de comprender un proyecto existente, desarrollar modelos, probar cambios, trabajar en ramas y resolver incidencias de producción sin romper dependencias.
