# Equivalencias dbt Core / Cloud

| Curso con Core | Alternativa desde navegador |
| --- | --- |
| pip / uv install | Motor gestionado por dbt Cloud |
| profiles.yml | Connections, Environments, Credentials |
| dbt init | Initialize project si está vacío |
| VS Code | Studio IDE |
| dbt run / build / test | Command Bar, o los botones **Build**, **Build › Run** y **Build › Test** |
| dbt show | **Preview** |
| dbt compile | **Compile** |
| dbt debug | **Test connection** en las credenciales |
| SQLFluff | **Lint** y **Format** |
| logs/dbt.log | **Invocation History** |
| Git CLI | Ramas, commits y PR mediante IDE/proveedor web |
| target/compiled | SQL compilado y logs |
| dbt docs generate / serve | Job en un entorno v1 Latest con **Generate docs on run** (dbt Docs) o Catalog |
| Cron / pipeline externo | Deployment Jobs y CI Jobs |
| State/Defer local | Configuración de referencia en Cloud |

Los archivos `dbt_project.yml`, modelos, macros, tests, snapshots, seeds y paquetes siguen formando parte del repositorio. Verifica compatibilidad del motor y plan antes de ejecutar comandos menos comunes.
