# Equivalencias dbt Core / Cloud

| Curso con Core | Alternativa desde navegador |
| --- | --- |
| pip / uv install | Motor gestionado por dbt Cloud |
| profiles.yml | Connections, Environments, Credentials |
| dbt init | Initialize project si está vacío |
| VS Code | Studio IDE |
| dbt run / build / test | Command Bar |
| Git CLI | Ramas, commits y PR mediante IDE/proveedor web |
| target/compiled | SQL compilado y logs |
| dbt docs serve | Catalog o documentación disponible en plataforma |
| Cron / pipeline externo | Deployment Jobs y CI Jobs |
| State/Defer local | Configuración de referencia en Cloud |

Los archivos `dbt_project.yml`, modelos, macros, tests, snapshots, seeds y paquetes siguen formando parte del repositorio. Verifica compatibilidad del motor y plan antes de ejecutar comandos menos comunes.
