# Semana 08 · PoC y evaluación

**Duración:** 6 horas · **Objetivo:** demostrar que el equipo puede incorporar cambios y resolver problemas de forma autónoma.

## Bloque 13. Proyecto integral

### 13.1–13.5. Requisitos, arquitectura, entornos y modelos

!!! note "Dominio nuevo a propósito"

    Las semanas 01 a 07 usan el caso Airbnb del curso. La PoC cambia de dominio para comprobar que el equipo sabe diseñar un proyecto desde cero, sin copiar el del curso.

Construye un pequeño ecommerce analítico con fuentes de clientes, pedidos, pagos, productos y líneas. Responde a ventas por día, importe pagado, pedidos por cliente y productos vendidos. Define granularidad, arquitectura por capas, entornos aislados y claves. Usa datos sintéticos o abiertos previamente autorizados.

### 13.6–13.9. Incrementales, macros, tests y documentación

Implementa al menos un modelo incremental robusto, macros reutilizables, pruebas de unicidad y relaciones, una regla de negocio, unit tests y freshness. Documenta modelos y columnas; añade linaje, una Exposure y un procedimiento de ejecución. Si el mart incluye pagos tardíos, prueba cambios de ambas fuentes.

### 13.10–13.12. Colaboración, despliegue e incidencias

Trabaja con ramas, PR, CI y un job de despliegue de formación. Simula errores de permisos, datos duplicados, fallo de Jinja, cambio de esquema y registros tardíos. Identifica el impacto y recupera los recursos afectados. Presenta la PoC a los compañeros mediante una demostración de 15–20 minutos.

## Evaluación

| Competencia | Peso |
| --- | ---: |
| Modelado y arquitectura | 20 % |
| Materializaciones e incrementales | 20 % |
| Testing y calidad | 15 % |
| Jinja y macros | 10 % |
| Git y CI/CD | 15 % |
| Diagnóstico y recuperación | 15 % |
| Documentación | 5 % |

## Checklist de entrega

- [ ] Fuentes declaradas y datos autorizados.
- [ ] Modelos y claves documentados.
- [ ] Incrementales comprobados con repetición y cambios tardíos.
- [ ] Tests críticos correctos.
- [ ] PR revisada y CI satisfactorio.
- [ ] Job de formación ejecutado.
- [ ] Runbook de incidencias y demo preparados.

La evaluación debe valorar la capacidad de modificar un proyecto existente sin romper dependencias, no solo el número de recursos creados.
