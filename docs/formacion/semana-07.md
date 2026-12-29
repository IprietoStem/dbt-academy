# Semana 07 · CI/CD y producción

**Duración:** 6 horas · **Objetivo:** desplegar cambios de manera controlada y resolver incidencias.

## Bloque 11. Git y despliegue (4 h)

```mermaid
graph LR
    A[Rama de desarrollo] --> B[Pull Request]
    B --> C[CI y tests]
    C --> D[Revisión]
    D --> E[Merge]
    E --> F[Job de producción]
```

### 11.1–11.5. Git, PR y aislamiento

Crea ramas cortas, revisa código, tests, granularidad y dependencias. Separa DEV individual, CI temporal y PROD. Evita sobrescribir esquemas de otros desarrolladores. Usa las funciones Git de Studio IDE y el proveedor web autorizado.

### 11.6–11.10. CI, CD, Slim CI y orquestación

CI valida antes del merge; CD despliega cambios aprobados. Slim CI selecciona modelos modificados y sus descendientes con State/Defer (`state:modified+`). `dbt clone` crea en el esquema de CI o de desarrollo copias de los objetos de producción mediante el *zero-copy cloning* de Snowflake (semana 01), sin duplicar almacenamiento, para probar sobre datos reales sin reconstruirlos. Para dbt Cloud prioriza CI Jobs y Deployment Jobs frente a instalar herramientas locales. Separa despliegue de código de actualizaciones programadas de datos. Un orquestador externo solo será necesario si la arquitectura lo requiere.

### 11.11–11.12. Seguridad y rollback

Usa identidades de servicio y mínimo privilegio. Protege credenciales y artefactos. Revertir un commit no revierte los datos materializados; evalúa restauración, backfill, reconstrucción y comunicación.

## Bloque 12. Operaciones (2 h)

| Artefacto | Función |
| --- | --- |
| `manifest.json` | Grafo, configuración y definiciones |
| `run_results.json` | Estados y tiempos |
| `catalog.json` | Metadatos de relaciones |
| `sources.json` | Freshness |

Consulta logs del job y SQL compilado; distingue errores de compilación, permisos, datos y ejecución SQL. Usa Query History y Query Profile de Snowflake cuando estén autorizados. Vigila duración, frescura, costes, tests y tiempo de recuperación. Optimiza antes de aumentar warehouse o threads. Evita joins que multiplican filas y filtros incrementales que impiden encontrar claves antiguas.

## Práctica y aceptación

Cada persona crea una PR; otra la revisa. Ejecuta un CI Job de pruebas y simula un fallo. Propón un runbook con diagnóstico, corrección, validación y recuperación. No desplegar en PROD real durante la formación sin permiso.
