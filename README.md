# Data Engineering Academy | dbt

Proyecto base de Zensical para formación interna de dbt Cloud. Incluye ocho módulos, guías, referencia técnica y una página de prueba de acceso. El contenido es genérico y no contiene datos del cliente. No es un proyecto dbt ejecutable ni una copia del manual completo.

## 1. Prueba local (solo en un ordenador autorizado)

Requiere Python 3.11 o superior; los workflows usan Python 3.12. No hace falta uv ni VS Code.

Windows PowerShell, desde la raíz del proyecto:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts/check_docs.py
.\.venv\Scripts\zensical.exe build --clean
.\.venv\Scripts\zensical.exe serve
```

Abre http://localhost:8000. Detén el servidor con Ctrl+C. `site/` contiene el HTML generado. En Linux/macOS, usa `python3 -m venv .venv` y `.venv/bin/python`, `.venv/bin/zensical`.

## 2. Subir a GitHub

Crea un repositorio vacío e independiente llamado `dbt-academy`, inicialmente privado, en una organización/cuenta autorizada. No marques README ni gitignore en GitHub. Desde la raíz extraída y solo en el equipo autorizado:

```bash
git init -b main
git add .
git commit -m "Initial dbt academy documentation"
git remote add origin https://github.com/TU_ORGANIZACION/dbt-academy.git
git push -u origin main
```

Sustituye el remoto por el que te proporciona GitHub. Autentícate mediante el mecanismo autorizado, nunca introduzcas tokens en la URL o el repositorio. Alternativa: GitHub web → Add file → Upload files; sube el contenido extraído preservando estructura y carpetas ocultas `.github`, no el ZIP sin extraer.

## 3. Validar CI sin publicar

Abre Actions → Documentation - build → ejecución del primer push. Deben pasar la instalación, comprobación de archivos y `zensical build --clean`. El artefacto `zensical-site` contiene la web. Esto NO publica ninguna página. Las PR a main también ejecutan el build en un runner gestionado.

## 4. Publicación de demo (opcional, previa autorización)

Un repositorio privado no implica que Pages sea privado. Para un entorno real utiliza alojamiento privado con autenticación y aprobado por IT. Si GitHub Pages está disponible y se ha autorizado su visibilidad (para una demo genérica puede autorizarse pública), configura Settings → Pages → Build and deployment → Source: GitHub Actions. A continuación Actions → Documentation - publish approved demo → Run workflow → main. Marca `approved` solo tras verificar contenido y visibilidad. El job deploy proporciona la URL. Comprueba también el acceso sin sesión si la web debe ser privada.

El workflow de publicación es manual deliberadamente; no publica cada push hasta que un responsable decida automatizar el despliegue. Si Pages no está autorizado, el artefacto se puede transferir a un servidor privado mediante un proceso aprobado.

## 5. Prueba desde el ordenador plataformado

Abre el repo y, si está autorizado, la URL del portal. Comprueba login, navegación, búsqueda de incremental, código, Mermaid y cambio de tema. Desde `docs/equipo/prueba-acceso.md`, modifica el marcador en una rama mediante el editor web, crea PR y consulta CI. Tras merge y nueva publicación por el responsable, comprueba el marcador actualizado. Si algo está bloqueado, solicita validación IT; no lo eludas.

## 6. Runner propio (solo si hace falta)

Para la primera prueba el runner gestionado es suficiente: no necesita un ordenador encendido. Si no está autorizado, un equipo dedicado de vuestra empresa puede alojar un runner propio. En GitHub Settings → Actions → Runners → New self-hosted runner, sigue los pasos específicos del sistema. Usa un runner aislado, permisos mínimos y etiqueta `zensical-docs`. La plantilla `templates/self-hosted-build.yml.example` es manual y de ejemplo para Linux. No ejecutes PR no confiables en un runner persistente. El runner no necesita acceso a Snowflake ni dbt Cloud. La publicación en un servidor privado requiere adaptar el paso de despliegue.

## Estructura

- `docs/`: contenido editable en Markdown.
- `zensical.toml`: navegación, tema y extensiones.
- `requirements.txt`: versión de Zensical fijada.
- `.github/workflows/`: build y publicación opcional.
- `scripts/`: validación y URL canónica en CI.

Referencias: https://zensical.org/docs/ y https://docs.github.com/en/pages.
