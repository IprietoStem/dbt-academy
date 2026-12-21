# Semana 02 · Modelado y arquitectura

**6 horas** · Objetivo: construir un DAG mantenible, con fuentes declaradas, granularidad explícita y modelos organizados correctamente.

## Bloque 3. Modelos

En dbt, los modelos son la base de las transformaciones de datos. Permiten transformar las tablas originales en conjuntos de datos limpios, estructurados y preparados para su consumo.

En este bloque aprenderemos:

- Qué es un modelo dbt y cómo funciona.
- Cómo utilizar `source()` y `ref()` para declarar dependencias.
- Cómo organizar los modelos en capas.
- Cómo definir la granularidad de los modelos.
- Cómo configurar modelos y gestionar la herencia.
- Cómo determina dbt dónde se crean los objetos en Snowflake.
- Qué convenciones de nombres y SQL se recomiendan.

---

### 3.0. Cómo funciona un modelo dbt

Un modelo dbt es un fichero `.sql` dentro de la carpeta `models/` que contiene una consulta `SELECT`.

dbt utiliza esta consulta para crear un objeto en el warehouse, dependiendo de la materialización configurada.

Por ejemplo:

```sql title="models/staging/stg_orders.sql"
select
    order_id,
    customer_id,
    order_date
from {{ source('ecommerce', 'orders') }}
```

Este fichero define el modelo `stg_orders`.

Si su materialización es `view`, dbt creará una vista. Si es `table`, creará una tabla.

#### Reglas principales

- **Nombre:** el nombre del fichero determina el nombre del modelo. Por ejemplo, `stg_orders.sql` crea por defecto un objeto llamado `STG_ORDERS` en Snowflake.
- **SQL:** normalmente contiene una única consulta `SELECT`. No es necesario escribir instrucciones `CREATE`, `INSERT` o `MERGE`, porque dbt las genera según la materialización.
- **Dependencias:** se declaran mediante `ref()` para modelos y seeds, y `source()` para fuentes externas.
- **Punto y coma:** no se añade `;` al final del SQL, ya que dbt puede envolver la consulta dentro de otra sentencia.
- **Unicidad:** los nombres de los modelos deben ser únicos dentro del proyecto, aunque estén en carpetas diferentes.

#### Estructura recomendada de un modelo

Se recomienda organizar el SQL utilizando CTE (*Common Table Expressions*).

La estructura habitual tiene tres partes:

1. **CTE de importación:** identifica los modelos de los que depende.
2. **CTE de transformación:** aplica filtros, joins, cálculos y reglas de negocio.
3. **SELECT final:** devuelve las columnas del modelo.

Ejemplo:

```sql title="models/marts/fct_orders.sql"
with orders as (
    select *
    from {{ ref('stg_orders') }}
),

payments as (
    select *
    from {{ ref('int_orders__payments') }}
),

final as (
    select
        o.order_id,
        o.customer_id,
        o.order_date,
        o.order_status,
        o.updated_at,
        coalesce(p.total_paid, 0) as total_paid
    from orders o
    left join payments p
        on o.order_id = p.order_id
)

select
    order_id,
    customer_id,
    order_date,
    order_status,
    updated_at,
    total_paid
from final
```

Esta estructura permite identificar las dependencias al principio y separar la lógica de transformación del resultado final.

**Buena práctica:** utilizar `SELECT *` puede resultar útil en las CTE de importación, pero es recomendable seleccionar explícitamente las columnas en el resultado final de los modelos de negocio.

---

### 3.1–3.5. SQL, ref, source y dependencias

dbt utiliza dos funciones principales para declarar las dependencias entre recursos:

- **`source()`** identifica tablas externas que no son gestionadas por dbt.
- **`ref()`** identifica modelos, seeds y otros recursos compatibles gestionados por dbt.

Ambas funciones permiten construir el DAG (*Directed Acyclic Graph*), que representa las dependencias y el orden de ejecución de los modelos.

#### source(): declarar tablas externas

Las fuentes se definen normalmente en ficheros YAML.

Ejemplo:

```yaml title="models/staging/_ecommerce__sources.yml"
version: 2

sources:
  - name: ecommerce
    database: TRAINING
    schema: RAW
    tables:
      - name: orders
        identifier: RAW_ORDERS

      - name: customers
        identifier: RAW_CUSTOMERS

      - name: payments
        identifier: RAW_PAYMENTS
```

En este ejemplo:

- `ecommerce` es el nombre lógico de la fuente.
- `TRAINING` es la base de datos de Snowflake.
- `RAW` es el esquema donde están las tablas originales.
- `orders`, `customers` y `payments` son los nombres utilizados dentro de dbt.
- `identifier` indica el nombre físico de cada tabla.

Para consultar la tabla original de pedidos:

```sql
select *
from {{ source('ecommerce', 'orders') }}
```

dbt resuelve esta referencia a:

```sql
select *
from TRAINING.RAW.RAW_ORDERS
```

Esto evita escribir referencias físicas directamente en los modelos.

#### ref(): declarar dependencias entre modelos

La función `ref()` permite utilizar otro modelo sin conocer su ubicación física.

Ejemplo:

```sql
select *
from {{ ref('stg_orders') }}
```

dbt identifica que el modelo actual depende de `stg_orders`.

Además:

- Resuelve automáticamente la base de datos y el esquema.
- Identifica las dependencias entre modelos.
- Permite trabajar con diferentes entornos.
- Facilita la ejecución de modelos en el orden correcto.

**Importante:** si un modelo depende de otro, debe utilizar `ref()` en lugar de escribir directamente el nombre físico de la tabla.

#### Ejemplo de modelo staging

```sql title="models/staging/stg_orders.sql"
select
    cast(order_id as number) as order_id,
    cast(customer_id as number) as customer_id,
    cast(order_date as date) as order_date,
    lower(trim(status)) as order_status,
    cast(updated_at as timestamp_ntz) as updated_at
from {{ source('ecommerce', 'orders') }}
```

Este modelo:

1. Lee la tabla original `RAW_ORDERS`.
2. Convierte los identificadores a tipo numérico.
3. Convierte las fechas a los tipos correspondientes.
4. Normaliza el estado del pedido.
5. Genera un conjunto de datos preparado para otras transformaciones.

---

### 3.6. Capas del proyecto

En dbt se recomienda organizar los modelos en diferentes capas, separando las responsabilidades de transformación.

Las capas principales son:

| Capa | Prefijo | Responsabilidad | Materialización habitual |
|---|---|---|---|
| Sources | `source()` | Declarar las tablas originales. | No aplica |
| Staging | `stg_` | Renombrar columnas, convertir tipos y normalizar datos. | View |
| Intermediate | `int_` | Realizar joins, agregaciones y lógica reutilizable. | View o ephemeral |
| Marts | `dim_`, `fct_` | Crear dimensiones y hechos preparados para análisis. | Table o incremental |

#### Arquitectura del proyecto

```mermaid
graph LR
    R1[RAW_ORDERS] --> S1[stg_orders]
    R2[RAW_PAYMENTS] --> S2[stg_payments]
    S2 --> I[int_orders__payments]
    S1 --> F[fct_orders]
    I --> F
```

El flujo de transformación es:

1. **RAW:** contiene los datos originales.
2. **Staging:** limpia y normaliza los datos.
3. **Intermediate:** aplica transformaciones reutilizables.
4. **Marts:** genera modelos preparados para su consumo.

Las capas son convenciones de diseño y no carpetas obligatorias de dbt.

#### Staging

Los modelos staging representan la primera transformación sobre las fuentes.

Sus responsabilidades habituales son:

- Convertir tipos de datos.
- Renombrar columnas.
- Normalizar valores.
- Aplicar transformaciones sencillas.
- Mantener una estructura cercana a los datos originales.

Ejemplo:

```sql title="models/staging/stg_orders.sql"
select
    cast(order_id as number) as order_id,
    cast(customer_id as number) as customer_id,
    cast(order_date as date) as order_date,
    lower(trim(status)) as order_status,
    cast(updated_at as timestamp_ntz) as updated_at
from {{ source('ecommerce', 'orders') }}
```

#### Intermediate

Los modelos intermediate encapsulan transformaciones que pueden reutilizarse en otros modelos.

Por ejemplo, si un pedido puede tener varios pagos, es recomendable agregarlos antes de unirlos con los pedidos.

```sql title="models/intermediate/int_orders__payments.sql"
select
    order_id,
    sum(amount) as total_paid
from {{ ref('stg_payments') }}
where payment_status = 'completed'
group by order_id
```

Este modelo devuelve una fila por pedido con el importe total pagado.

#### Marts

Los marts contienen modelos preparados para el análisis y consumo de datos.

Normalmente se dividen en:

- **Dimensiones (`dim_`):** representan entidades como clientes o productos.
- **Hechos (`fct_`):** representan eventos o transacciones como pedidos y pagos.

Ejemplo:

```sql title="models/marts/fct_orders.sql"
select
    o.order_id,
    o.customer_id,
    o.order_date,
    o.order_status,
    o.updated_at,
    coalesce(p.total_paid, 0) as total_paid
from {{ ref('stg_orders') }} o
left join {{ ref('int_orders__payments') }} p
    on o.order_id = p.order_id
```

Este modelo combina los pedidos con el importe total pagado.

#### Diferentes convenciones de capas

No todos los proyectos utilizan exactamente la misma estructura.

| Convención | Alternativa | Explicación |
|---|---|---|
| `stg_` | `src_` | Primera capa de transformación sobre las fuentes. |
| `int_` | Modelos intermedios dentro de otras capas | Transformaciones reutilizables. |
| `dim_`, `fct_` | Modelos organizados por área de negocio | Modelos finales de análisis. |
| Carpeta `marts/` | Carpetas `finance/`, `marketing/`, etc. | Organización según el dominio de negocio. |

Lo importante es mantener una estructura consistente dentro del proyecto.

#### Diferencia respecto a un ETL tradicional

En un ETL tradicional es habitual concentrar varias transformaciones en un único proceso.

En dbt se recomienda dividir la lógica en modelos independientes.

Esto permite:

- Reutilizar transformaciones.
- Probar cada modelo por separado.
- Identificar errores más fácilmente.
- Comprender las dependencias.
- Facilitar el mantenimiento.

Sin embargo, dividir excesivamente los modelos también puede complicar el proyecto. Se recomienda separar por responsabilidades y no crear un modelo nuevo por cada CTE.

---

### 3.7–3.10. Granularidad, nombres, herencia y modularidad

#### Granularidad

La granularidad define qué representa cada fila de un modelo.

Ejemplos:

| Modelo | Granularidad |
|---|---|
| `fct_orders` | Una fila por pedido. |
| `fct_order_items` | Una fila por línea de pedido. |
| `dim_customers` | Una fila por cliente. |
| `dim_products` | Una fila por producto. |

Es fundamental definir la granularidad antes de construir los joins.

Por ejemplo, un pedido puede tener varios pagos.

Si se unen directamente las tablas de pedidos y pagos, un mismo pedido puede aparecer varias veces.

Para evitarlo, primero se agregan los pagos:

```sql
select
    order_id,
    sum(amount) as total_paid
from {{ ref('stg_payments') }}
group by order_id
```

Después se unen con los pedidos.

De esta forma, el resultado mantiene una fila por pedido, siempre que `stg_orders` también tenga una única fila por `order_id`.

#### Nombres de modelos

Se recomienda utilizar prefijos que permitan identificar la función de cada modelo.

- `stg_`: staging.
- `int_`: intermediate.
- `dim_`: dimensiones.
- `fct_`: hechos.

Los nombres deben ser descriptivos y utilizar `snake_case`.

#### Herencia de configuración

Las configuraciones generales pueden heredarse desde `dbt_project.yml`.

Cuando un modelo tiene una configuración más específica, esta prevalece sobre la general.

Este comportamiento se desarrolla en el apartado 3.11.

#### Modularidad

La modularidad consiste en dividir las transformaciones en modelos con responsabilidades claras.

Un modelo debe resolver una necesidad concreta.

Por ejemplo:

- `stg_payments`: limpia los pagos originales.
- `int_orders__payments`: calcula el total pagado por pedido.
- `fct_orders`: construye el modelo final de pedidos.

Esto facilita la reutilización y evita duplicar lógica.

---

### 3.11. Configuración y herencia de modelos

Los modelos dbt pueden configurarse en tres lugares.

| Prioridad | Ubicación | Uso |
|---|---|---|
| 1. Menor | `dbt_project.yml` | Configuración general del proyecto o de una carpeta. |
| 2. Intermedia | Fichero YAML de propiedades | Configuración específica de un modelo. |
| 3. Mayor | `{{ config(...) }}` | Configuración directamente en el SQL. |

**Regla:** cuando una misma configuración aparece en varios lugares, prevalece la de mayor prioridad.

#### Configuración desde dbt_project.yml

Ejemplo:

```yaml title="dbt_project.yml"
models:
  ecommerce:
    +materialized: view

    staging:
      +materialized: view

    intermediate:
      +materialized: ephemeral

    marts:
      +materialized: table
```

En este ejemplo, `ecommerce` representa el nombre del proyecto dbt.

Con esta configuración:

- Los modelos de `staging/` se materializan como vistas.
- Los modelos de `intermediate/` se materializan como ephemeral.
- Los modelos de `marts/` se materializan como tablas.

El signo `+` identifica una configuración de dbt.

#### Configuración desde un fichero YAML

También se puede configurar un modelo desde su fichero de propiedades.

```yaml title="models/marts/_marts.yml"
version: 2

models:
  - name: fct_orders
    description: "Modelo de hechos de pedidos"
    config:
      materialized: table
```

Esta configuración afecta únicamente a `fct_orders`.

#### Configuración desde el SQL

Un modelo puede sobrescribir la configuración heredada mediante `config()`.

```sql title="models/marts/fct_orders.sql"
{{ config(materialized='view') }}

select
    order_id,
    customer_id,
    order_date
from {{ ref('stg_orders') }}
```

Aunque la carpeta `marts/` esté configurada como `table`, este modelo se materializa como `view`.

Esto ocurre porque la configuración del fichero SQL tiene mayor prioridad.

#### Configuraciones más utilizadas

| Configuración | Función |
|---|---|
| `materialized` | Define cómo se construye el modelo. |
| `schema` | Permite configurar el esquema de destino. |
| `database` | Permite configurar la base de datos de destino. |
| `alias` | Cambia el nombre físico del objeto creado. |
| `tags` | Asigna etiquetas para seleccionar modelos. |
| `enabled` | Permite activar o desactivar un modelo. |
| `grants` | Configura permisos sobre los objetos creados. |
| `pre_hook` | Ejecuta SQL antes de construir el modelo. |
| `post_hook` | Ejecuta SQL después de construir el modelo. |
| `contract` | Permite aplicar contratos sobre columnas y tipos. |
| `persist_docs` | Permite persistir documentación en el warehouse. |
| `snowflake_warehouse` | Permite seleccionar un warehouse específico en Snowflake. |

#### Ejemplo de prioridad

Supongamos que tenemos:

```yaml
models:
  ecommerce:
    +materialized: view

    marts:
      +materialized: table
```

Y el modelo:

```sql title="models/marts/fct_orders.sql"
{{ config(materialized='incremental') }}

select *
from {{ ref('stg_orders') }}
```

La materialización final será `incremental`.

Esto ocurre porque:

1. El proyecto define `view`.
2. La carpeta `marts/` define `table`.
3. El modelo define `incremental`.

La configuración más específica tiene prioridad.

**Importante:** definir una materialización incremental no garantiza por sí solo una carga incremental correcta. También es necesario diseñar cómo se identifican los registros nuevos o modificados.

---

### 3.12. Database, schema y alias

Por defecto, dbt crea los modelos utilizando:

- **Database:** base de datos definida en el target.
- **Schema:** esquema definido en el target.
- **Nombre:** nombre del fichero SQL.

Estas propiedades pueden modificarse mediante `config()`.

Ejemplo:

```sql title="models/marts/fct_orders.sql"
{{ config(schema='marts', alias='orders') }}

select *
from {{ ref('stg_orders') }}
```

#### Comportamiento del schema

Por defecto, cuando se configura un esquema personalizado, dbt concatena el esquema del target con el indicado en el modelo.

| Schema del target | Schema configurado | Schema resultante |
|---|---|---|
| DEV | Ninguno | DEV |
| DEV | marts | DEV_MARTS |
| PROD | marts | PROD_MARTS |
| DBT_FERNANDO | marts | DBT_FERNANDO_MARTS |

Por ejemplo, si el target utiliza:

- Database: `TRAINING`
- Schema: `DEV`

Y el modelo contiene:

```sql
{{ config(schema='marts', alias='orders') }}
```

El objeto resultante será:

`TRAINING.DEV_MARTS.ORDERS`

Este comportamiento corresponde a la implementación por defecto de `generate_schema_name`.

#### Diferencia entre alias y nombre del modelo

Supongamos que tenemos:

```sql title="models/marts/fct_orders.sql"
{{ config(alias='orders') }}

select *
from {{ ref('stg_orders') }}
```

El fichero sigue llamándose:

`fct_orders.sql`

El modelo dentro de dbt sigue identificándose como:

`fct_orders`

Por tanto, otros modelos deben referenciarlo mediante:

```sql
{{ ref('fct_orders') }}
```

Sin embargo, el objeto físico creado en Snowflake se llamará:

`ORDERS`

El `alias` modifica el nombre físico, pero no el nombre lógico del modelo dentro de dbt.

#### Personalización de esquemas

El comportamiento de los esquemas se controla mediante la macro:

`generate_schema_name`

Esta macro puede personalizarse para modificar cómo se construye el esquema final.

Por ejemplo, algunos proyectos utilizan:

- `DEV_MARTS` en desarrollo.
- `MARTS` en producción.

Esto requiere una configuración personalizada, ya que el comportamiento por defecto concatena los nombres.

La separación de esquemas permite que diferentes desarrolladores trabajen sin sobrescribir los objetos de otros entornos.

---

### 3.13. Convenciones de nombres y estilo SQL

Para facilitar el mantenimiento del proyecto, se recomienda establecer convenciones comunes.

#### Convenciones de nombres

| Elemento | Convención | Ejemplo |
|---|---|---|
| Staging | `stg_` | `stg_orders` |
| Intermediate | `int_` | `int_orders__payments` |
| Dimensiones | `dim_` | `dim_customers` |
| Hechos | `fct_` | `fct_orders` |
| Claves | `_id` | `customer_id` |
| Fechas | `_date` | `order_date` |
| Timestamps | `_at` | `updated_at` |
| Booleanos | `is_`, `has_` | `is_active` |

#### Buenas prácticas SQL

- Utilizar nombres descriptivos.
- Mantener los nombres en minúsculas y `snake_case`.
- Utilizar un estilo SQL consistente.
- Declarar las dependencias al principio mediante CTE.
- Evitar `SELECT *` en los resultados finales de modelos de negocio.
- Evitar referencias físicas entre modelos.
- Separar las transformaciones según su responsabilidad.
- Evitar crear modelos innecesarios.
- Documentar las convenciones del proyecto.

#### Ejemplo de SQL estructurado

```sql title="models/marts/dim_customers.sql"
with customers as (
    select *
    from {{ ref('stg_customers') }}
),

final as (
    select
        customer_id,
        customer_name,
        email,
        created_at
    from customers
)

select
    customer_id,
    customer_name,
    email,
    created_at
from final
```

Este modelo:

1. Declara su dependencia al principio.
2. Separa la transformación del resultado.
3. Selecciona explícitamente las columnas finales.
4. Mantiene una estructura sencilla y legible.

#### Herramientas de formato

SQLFluff permite automatizar comprobaciones del formato SQL.

Puede utilizarse junto con dbt para mantener un estilo consistente entre los desarrolladores.

También es recomendable documentar las convenciones en un fichero `CONTRIBUTING.md` dentro del repositorio.

---

### 3.14. Ejecución y selección de modelos

dbt permite ejecutar modelos individualmente o seleccionar grupos de modelos según sus dependencias.

#### Ejecutar un modelo

```bash
dbt run --select stg_orders
```

Ejecuta únicamente `stg_orders`.

#### Ejecutar un modelo y sus dependencias

```bash
dbt run --select +fct_orders
```

Ejecuta `fct_orders` y todos sus modelos ascendentes.

#### Ejecutar los modelos de una carpeta

```bash
dbt run --select path:models/staging
```

Ejecuta los modelos de staging.

#### Ejecutar un modelo y sus descendientes

```bash
dbt run --select stg_orders+
```

Ejecuta `stg_orders` y los modelos que dependen de él.

#### Ejecutar modelos y tests

```bash
dbt build --select +fct_orders
```

Construye los recursos seleccionados y ejecuta los tests correspondientes dentro de la selección.

#### Previsualizar un modelo

```bash
dbt show --select fct_orders
```

Permite consultar una muestra del resultado sin materializar el modelo.

#### Consultar las dependencias

```bash
dbt ls --select +fct_orders
```

Muestra los recursos seleccionados.

Estas opciones permiten ejecutar únicamente las partes necesarias del proyecto.

---

## Práctica y aceptación

### Objetivo

Construir un pequeño proyecto ecommerce aplicando los conceptos de modelado, dependencias, granularidad y configuración.

### Práctica 1. Declaración de fuentes

Ampliar el fichero:

`models/staging/_ecommerce__sources.yml`

Añadiendo las tablas:

- `products`
- `order_items`

Ejemplo:

```yaml
version: 2

sources:
  - name: ecommerce
    database: TRAINING
    schema: RAW
    tables:
      - name: orders
        identifier: RAW_ORDERS

      - name: customers
        identifier: RAW_CUSTOMERS

      - name: payments
        identifier: RAW_PAYMENTS

      - name: products
        identifier: RAW_PRODUCTS

      - name: order_items
        identifier: RAW_ORDER_ITEMS
```

### Práctica 2. Construcción de modelos staging

Crear los modelos:

- `stg_orders`
- `stg_customers`
- `stg_payments`
- `stg_products`
- `stg_order_items`

Cada modelo debe:

1. Utilizar `source()`.
2. Normalizar los nombres de columnas.
3. Convertir los tipos necesarios.
4. Mantener una granularidad definida.

### Práctica 3. Construcción de modelos intermediate

Crear:

`int_orders__payments`

El modelo debe:

- Utilizar `ref('stg_payments')`.
- Filtrar los pagos completados.
- Agrupar los pagos por pedido.
- Calcular el importe total pagado.

Resultado esperado:

Una fila por `order_id`.

### Práctica 4. Construcción de dimensiones

Crear dos dimensiones:

- `dim_customers`
- `dim_products`

Cada dimensión debe tener una fila por entidad.

Comprobar que sus identificadores son únicos.

### Práctica 5. Construcción de hechos

Crear:

`fct_orders`

El modelo debe:

- Utilizar `stg_orders`.
- Utilizar `int_orders__payments`.
- Mantener una fila por pedido.
- Incluir el importe total pagado.
- Evitar duplicados derivados de los joins.

### Práctica 6. Configuración de modelos

Configurar las materializaciones desde `dbt_project.yml`.

```yaml
models:
  ecommerce:
    +materialized: view

    staging:
      +materialized: view

    intermediate:
      +materialized: ephemeral

    marts:
      +materialized: table
```

Comprobar qué materialización corresponde a cada modelo.

### Práctica 7. Configuración individual

Modificar temporalmente `fct_orders.sql`:

```sql
{{ config(materialized='view') }}
```

Ejecutar el modelo y comprobar que se crea como vista, aunque su carpeta esté configurada como tabla.

Después, retirar esta configuración para recuperar la materialización definida en `dbt_project.yml`.

### Práctica 8. Resolución de esquemas

Añadir temporalmente al modelo `fct_orders`:

```sql
{{ config(schema='reporting', alias='orders') }}
```

Suponiendo:

- Database: `TRAINING`
- Target schema: `DEV`

Comprobar que, con la macro por defecto, el objeto se crea como:

`TRAINING.DEV_REPORTING.ORDERS`

Comprobar también que el modelo continúa referenciándose mediante:

```sql
{{ ref('fct_orders') }}
```

### Práctica 9. Comprobación del DAG

Ejecutar:

```bash
dbt ls --select +fct_orders
```

Comprobar que dbt identifica las dependencias.

Después ejecutar:

```bash
dbt build --select +fct_orders
```

Verificar que los modelos se construyen correctamente.

### Práctica 10. Validaciones

Comprobar:

- Unicidad de `order_id` en `fct_orders`.
- Unicidad de `customer_id` en `dim_customers`.
- Unicidad de `product_id` en `dim_products`.
- Que los pagos agregados coinciden con los importes correspondientes de RAW.
- Que los joins no multiplican registros.
- Que los modelos utilizan `ref()` y `source()` correctamente.

---

## Ejercicios adicionales

### Ejercicio 1. Configuración de modelos

Con la siguiente configuración:

```yaml
models:
  ecommerce:
    +materialized: view

    staging:
      +materialized: view

    intermediate:
      +materialized: ephemeral

    marts:
      +materialized: table
```

Determina la materialización de:

1. `stg_orders.sql`, sin configuración propia.
2. `fct_orders.sql`, con `config(materialized='view')`.
3. `int_orders__payments.sql`, sin configuración propia.

**Solución:**

1. `view`, porque hereda la configuración de staging.
2. `view`, porque su configuración individual prevalece sobre la carpeta marts.
3. `ephemeral`, porque hereda la configuración de intermediate.

### Ejercicio 2. Resolución de esquemas

Un modelo llamado `fct_orders.sql` contiene:

```sql
{{ config(schema='reporting', alias='orders') }}
```

Determina dónde se crea si:

- Database: `TRAINING`
- Target schema: `DEV`

**Solución:**

`TRAINING.DEV_REPORTING.ORDERS`

El esquema se obtiene concatenando el esquema del target con el esquema personalizado.

El nombre físico es `ORDERS` debido al alias.

### Ejercicio 3. Dependencias

Refactoriza esta consulta:

```sql
select *
from TRAINING.DEV.STG_ORDERS
```

Para utilizar `ref()`.

**Solución:**

```sql
select *
from {{ ref('stg_orders') }}
```

Esto permite que dbt resuelva automáticamente la ubicación física del modelo y registre la dependencia.

### Ejercicio 4. Granularidad

Supongamos que tenemos:

**Pedidos**

| order_id | customer_id |
|---|---|
| 1 | 100 |
| 2 | 200 |

**Pagos**

| payment_id | order_id | amount |
|---|---|---|
| 10 | 1 | 50 |
| 11 | 1 | 25 |
| 12 | 2 | 100 |

Si unimos directamente ambas tablas por `order_id`, el pedido 1 aparecerá dos veces.

¿Cómo evitarlo?

**Solución:**

Agregar primero los pagos:

```sql
select
    order_id,
    sum(amount) as total_paid
from {{ ref('stg_payments') }}
group by order_id
```

Resultado:

| order_id | total_paid |
|---|---|
| 1 | 75 |
| 2 | 100 |

Después, unir el resultado con los pedidos.

Así se mantiene una fila por pedido.

---

## Criterios de aceptación

La práctica se considera completada cuando:

- [ ] Todas las fuentes están declaradas mediante `source()`.
- [ ] Los modelos utilizan `ref()` para sus dependencias.
- [ ] Los modelos están organizados en capas.
- [ ] Cada modelo tiene una granularidad definida.
- [ ] Los pagos se agregan antes de unirse con los pedidos.
- [ ] Existen las dimensiones `dim_customers` y `dim_products`.
- [ ] Existe el modelo de hechos `fct_orders`.
- [ ] Las materializaciones están configuradas correctamente.
- [ ] Se comprende la prioridad de configuración de los modelos.
- [ ] Se comprende cómo dbt resuelve database, schema y alias.
- [ ] El DAG representa correctamente las dependencias.
- [ ] `dbt build --select +fct_orders` termina correctamente.
- [ ] Se ha comprobado la unicidad de los identificadores.
- [ ] Los importes de pagos coinciden con los datos originales.

---

## Resumen de conceptos clave

| Concepto | Descripción |
|---|---|
| Modelo | Fichero SQL que define una transformación de datos. |
| `source()` | Referencia tablas externas declaradas como fuentes. |
| `ref()` | Referencia modelos y otros recursos gestionados por dbt. |
| DAG | Grafo que representa las dependencias entre recursos. |
| Staging | Capa de limpieza y normalización. |
| Intermediate | Capa de transformaciones reutilizables. |
| Marts | Capa de modelos preparados para análisis. |
| Granularidad | Define qué representa cada fila de un modelo. |
| Materialización | Determina cómo se construye físicamente un modelo. |
| Herencia | Permite aplicar configuraciones generales a modelos específicos. |
| `config()` | Permite configurar un modelo desde su fichero SQL. |
| `schema` | Configura el esquema de destino. |
| `database` | Configura la base de datos de destino. |
| `alias` | Modifica el nombre físico del objeto creado. |
| `generate_schema_name` | Macro que determina el esquema final. |
| Modularidad | División de las transformaciones en modelos reutilizables. |

**Idea principal:** un proyecto dbt mantenible no consiste únicamente en escribir consultas SQL, sino en organizar correctamente los modelos, declarar sus dependencias, definir su granularidad y configurar cómo y dónde se construyen.