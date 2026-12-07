# Troubleshooting

| Síntoma | Comprobación inicial |
| --- | --- |
| Relation does not exist | `ref()`, schema y modelo upstream |
| Permission denied | Rol, grants, warehouse y esquema |
| Compilation Error | Jinja y YAML; inspecciona el SQL |
| Duplicate row during merge | Unicidad, nulos y granularidad |
| Test failed | Registros que incumplen la regla |
| Freshness error | Marca de ingesta y estado del pipeline origen |
| Pipeline lento | Query Profile, volumen, joins y filtros |

## Runbook mínimo

1. Identifica el primer error, no solo el último nodo omitido.
2. Determina impacto, entorno y consumidores.
3. Conserva logs y artefactos según política.
4. Reproduce y corrige en DEV.
5. Valida con tests y revisión.
6. Recupera los recursos afectados y registra la causa raíz.
