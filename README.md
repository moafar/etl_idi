# ETL IDI · README global del proyecto

## 1. Propósito del sistema

Este proyecto implementa una **PoC ETL analítica local** orientada a transformar orígenes operacionales en un **modelo dimensional persistido en DuckDB** y consumible inicialmente desde **Power BI**.

El sistema está diseñado para:

- ingerir ficheros XLSX con estructura controlada,
- aplicar transformaciones explícitas y validaciones estrictas,
- construir dimensiones compartidas y dimensiones específicas por flujo,
- generar tablas de hechos con grano analítico definido,
- persistir datos en DuckDB con control de carga,
- facilitar evolución incremental del modelo sin introducir acoplamientos innecesarios,
- permitir trabajo asistido con LLM sobre una base de código con contratos claros y comportamiento verificable.

El proyecto prioriza la **explicitez**, el **fallo temprano**, la **trazabilidad** y la **estabilidad del modelo analítico** por encima de la conveniencia de atajos implícitos.

---

## 2. Alcance funcional

En su estado actual, el sistema soporta flujos analíticos mensuales basados en ficheros XLSX. Los flujos implementados siguen una estructura homogénea y comparten un mismo marco de operación:

- **lectura estricta del origen**,
- **normalización y derivación de un `df_work`**,
- **construcción de dimensiones**,
- **construcción de tabla de hechos**,
- **guardas previas de carga**,
- **persistencia transaccional**,
- **registro de control de carga**,
- **trazabilidad mediante logging contextual**.

El sistema distingue entre:

- **dimensiones compartidas**, reutilizadas por varios flujos,
- **dimensiones específicas**, propias de un flujo concreto,
- **hechos con resolución de claves durante la persistencia**, y
- **hechos pre-resueltos**, cuyas claves se resuelven en memoria antes de persistir.

---

## 3. Principios de diseño

### 3.1. Contratos explícitos

Cada componente expone una responsabilidad acotada y un contrato verificable:

- tipos esperados,
- columnas requeridas,
- claves naturales,
- atributos obligatorios,
- granularidad del resultado,
- reglas de unicidad,
- precondiciones de persistencia.

Las funciones no suponen silenciosamente que el dato es correcto. Lo validan.

### 3.2. Fallo temprano y explícito

El sistema favorece `assert`, validaciones estructurales y errores deterministas cuando:

- faltan columnas,
- hay nulos no admitidos,
- existen claves naturales duplicadas,
- aparecen valores fuera de catálogo,
- se detecta inconsistencia entre atributos y clave natural,
- un período ya fue cargado,
- un fichero ya fue procesado,
- no es posible resolver claves de dimensión.

El objetivo es que los errores se produzcan **cerca del origen del problema** y con mensajes legibles.

### 3.3. Sin conversiones silenciosas

No se admiten conversiones implícitas que oculten problemas de calidad de dato. Cuando se convierte, se hace con criterios explícitos y con `errors="raise"` cuando aplica.

### 3.4. Modelo dimensional primero

La arquitectura está organizada alrededor de un **data warehouse dimensional** con:

- dimensiones con clave sustituta,
- clave natural explícita,
- hechos con grano definido,
- persistencia desacoplada de la lógica de transformación.

### 3.5. Reutilización controlada

Cuando una dimensión puede ser compartida entre flujos, el sistema favorece una única definición lógica y una única tabla persistida.

Cuando una entidad no puede alinearse con una dimensión existente sin romper contratos, se modela como una dimensión nueva.

### 3.6. Evolución incremental segura

El sistema se diseña para permitir añadir nuevos flujos sin desestabilizar los existentes. La extensión del proyecto sigue estos criterios:

- ampliar configuración sin sobrecargar la lógica,
- preservar contratos existentes,
- extender repositorios y servicios en lugar de reescribirlos,
- introducir nuevas variantes funcionales mediante parámetros o modos explícitos.

### 3.7. Operación reproducible

La ejecución del ETL se realiza desde CLI con argumentos explícitos y con configuración centralizada, de forma que la operación sea repetible y fácil de automatizar.

---

## 4. Entorno y stack tecnológico

## 4.1. Entorno de trabajo

El proyecto está pensado para un entorno local con:

- **Windows host**
- **WSL Ubuntu**
- **VSCode**
- **Python**
- **DuckDB**
- **Power BI** como consumidor inicial

## 4.2. Tecnologías principales

- **Python**: lógica ETL, validación, orquestación y CLI.
- **pandas**: manipulación tabular en memoria.
- **openpyxl**: lectura de orígenes XLSX.
- **PyYAML**: carga de configuración y mappings.
- **DuckDB**: persistencia analítica local.
- **Power BI**: consumo analítico inicial.

---

## 5. Visión arquitectónica

La arquitectura sigue una **organización por capas técnicas** dentro del paquete `src/etl_idi`.

### 5.1. Capas principales

### a) Configuración

Responsable de cargar parámetros operativos, ubicaciones de ficheros, rutas de mappings, nombres de procesos, esquema analítico y nombres lógicos de tablas.

### b) Entrada/Salida

Responsable de leer fuentes XLSX, calcular huellas de archivo y proporcionar utilidades de logging y soporte operativo.

### c) Transformación

Responsable de convertir el origen bruto en un `df_work` normalizado, con nombres técnicos, derivaciones de negocio y validaciones previas a la modelización dimensional.

### d) Modelado dimensional en memoria

Responsable de construir dimensiones y hechos como `DataFrame` con contratos estructurales bien definidos.

### e) Validación

Responsable de comprobar reglas de esquema, período, granularidad y coherencia del modelo resultante.

### f) Persistencia

Responsable de upserts de dimensiones, inserción de hechos y registro de control de carga bajo transacción.

### g) Orquestación de pipeline

Responsable de coordinar la ejecución extremo a extremo de un flujo mensual.

### h) Interfaz de línea de comandos

Responsable de exponer subcomandos ejecutables por pipeline.

---

## 6. Estructura conceptual del repositorio

Aunque el detalle puede evolucionar, el scaffold se organiza conceptualmente en estas áreas:

### `configs/`

Contiene configuración declarativa del sistema.

Elementos típicos:

- `settings.yaml`: configuración general del proyecto.
- `mappings/*.yaml`: correspondencia entre columnas de origen y nombres técnicos internos.

### `sql/ddl/`

Contiene la definición física del esquema analítico en DuckDB.

Incluye tablas de:

- dimensiones,
- hechos,
- control de carga.

### `scripts/`

Contiene utilidades operativas, por ejemplo para inicialización del data warehouse.

### `src/etl_idi/`

Contiene el código fuente principal.

Subáreas relevantes:

- `cli/`: punto de entrada por línea de comandos.
- `config/`: carga de configuración y logging.
- `io/`: lectura de archivos y utilidades de entrada/salida.
- `transforms/`: construcción de `df_work` por flujo.
- `dimensions/`: construcción de dimensiones en memoria.
- `facts/`: construcción de hechos en memoria.
- `validation/`: validaciones reutilizables.
- `repositories/`: acceso a DuckDB por tipo de objeto persistente.
- `services/`: orquestación de persistencia y guardas operativas.
- `pipelines/`: orquestación extremo a extremo por flujo.
- `db/`: cliente de acceso a DuckDB.

### `data/`

Estructura de trabajo local para fuentes, intermedios, procesados y base DuckDB.

---

## 7. Configuración central del sistema

La configuración se centraliza en `configs/settings.yaml` y se carga mediante `src/etl_idi/config/settings.py`.

### 7.1. Finalidad de `settings.yaml`

Describe:

- metadatos básicos de la aplicación,
- rutas locales de trabajo,
- ubicación de la base DuckDB,
- esquema del data warehouse,
- nombres lógicos de tablas,
- parámetros específicos por flujo.

### 7.2. Carga de configuración

`load_settings()`:

- resuelve la ruta del YAML,
- permite sobreescritura vía variable de entorno,
- valida que el YAML exista,
- valida que el contenido cargado sea un diccionario.

### 7.3. Rol arquitectónico

La configuración define el **contrato operativo** del sistema. Los pipelines la consumen para evitar literales dispersos y para facilitar operación reproducible.

---

## 8. Lectura de fuentes

La lectura de XLSX se centraliza en `src/etl_idi/io/xlsx_reader.py`.

### 8.1. Responsabilidad

`read_xlsx(...)` encapsula:

- comprobación de existencia del archivo,
- validación de que la ruta corresponde a un fichero,
- lectura con `pandas.read_excel`,
- validación de que el resultado no esté vacío.

### 8.2. Principios aplicados

- no asume que un XLSX bien formado contenga datos válidos,
- no oculta errores de lectura,
- deja explícitos los parámetros clave de lectura: hoja, cabecera, columnas y tipos.

### 8.3. Ajustes específicos por pipeline

Cuando un flujo necesita un tratamiento específico del fichero fuente, el ajuste se realiza en el pipeline, no en el lector genérico. Esto mantiene `read_xlsx(...)` como componente reutilizable y neutral.

---

## 9. Mappings de columnas

Los mappings YAML definen la traducción entre nombres del origen y nombres técnicos internos.

### 9.1. Finalidad

Separar:

- la semántica del origen,
- de la nomenclatura técnica usada internamente por el modelo.

### 9.2. Ventajas

- reduce acoplamiento entre código y nombre físico de columnas del Excel,
- facilita inspección funcional,
- permite adaptar orígenes sin tocar toda la lógica,
- hace explícitas las expectativas del pipeline.

### 9.3. Uso en transformaciones

Cada `build_df_work(...)`:

- lee el mapping,
- valida su estructura,
- valida que las columnas del origen existan,
- selecciona solo las columnas requeridas,
- renombra con nombres técnicos.

---

## 10. Capa de transformación

La capa `transforms/` construye un **`df_work`** por flujo.

### 10.1. Función del `df_work`

`df_work` es la tabla de trabajo normalizada que sirve de base a:

- dimensiones,
- hechos,
- validaciones de período,
- derivaciones de negocio.

Es el punto de convergencia entre el origen operativo y el modelo analítico.

### 10.2. Características del `df_work`

Debe ser:

- tabular,
- completo en columnas necesarias,
- coherente con la lógica del flujo,
- técnicamente nombrado,
- apto para modelización dimensional.

### 10.3. Ejemplo de derivaciones típicas

Según el flujo, `df_work` puede derivar:

- fechas naturales,
- atributos territoriales,
- clasificaciones resumidas,
- exclusiones funcionales,
- normalizaciones de claves naturales.

---

## 11. Dimensiones

La carpeta `dimensions/` contiene constructores de dimensiones en memoria.

### 11.1. Responsabilidad

Cada función `build_dim_*`:

- valida precondiciones del `df_work`,
- extrae columnas relevantes,
- valida nulos, vacíos y conflictos,
- deduplica según clave natural,
- ordena determinísticamente,
- genera una surrogate key secuencial en memoria,
- valida el esquema final.

### 11.2. Papel de las surrogate keys en memoria

La surrogate key generada en memoria sirve para:

- representar la dimensión construida,
- verificar el esquema,
- apoyar la resolución de hechos cuando el flujo lo requiere.

En persistencia, la clave definitiva se resuelve respecto al estado real de DuckDB.

### 11.3. Dimensiones compartidas

Se consideran compartidas aquellas cuya semántica trasciende un flujo concreto. Ejemplos típicos del proyecto:

- fecha,
- centro,
- prestación,
- solicitante.

Su uso compartido reduce duplicación lógica y mantiene un vocabulario analítico común.

### 11.4. Dimensiones específicas

Se introducen cuando una entidad analítica es propia de un flujo o no puede alinearse con una dimensión compartida sin degradar el diseño.

### 11.5. Caso especial: miembro técnico controlado

Cuando una clave natural operativa puede venir ausente pero el hecho exige clave no nula en el modelo físico, se emplea un **miembro técnico explícito**.

En el caso de máquina, el sistema define:

- código técnico: `__SIN_MAQUINA__`
- descripción: `Sin máquina informada`

Esto permite:

- conservar el registro de hecho,
- mantener integridad referencial,
- evitar nulidad en la clave del hecho,
- representar explícitamente una ausencia de dato operacional.

Este patrón solo debe aplicarse cuando la decisión de modelado es consciente y consistente con el diseño físico.

---

## 12. Hechos

La carpeta `facts/` contiene constructores de tablas de hechos en memoria.

### 12.1. Responsabilidad

Cada `build_fact_*`:

- valida columnas necesarias del `df_work`,
- valida disponibilidad de dimensiones requeridas,
- resuelve claves de dimensión cuando el flujo lo necesita,
- valida nulos en las claves resultantes,
- valida esquema final,
- valida duplicados respecto al grano declarado.

### 12.2. Grano

El grano del hecho debe quedar definido de forma inequívoca. Esto es una decisión arquitectónica central. Todas las validaciones del hecho deben ser coherentes con ese grano.

### 12.3. Dos estrategias de construcción de hechos

### a) Hecho natural + resolución en persistencia

El `DataFrame` del hecho mantiene claves naturales y medidas. La resolución de surrogate keys se delega a la persistencia.

### b) Hecho pre-resuelto

El `DataFrame` del hecho resuelve las surrogate keys en memoria antes de la persistencia. La persistencia inserta directamente el hecho ya resuelto.

El proyecto soporta ambas estrategias.

---

## 13. Validaciones reutilizables

La carpeta `validation/` concentra comprobaciones compartidas.

### 13.1. Rol

Evita dispersar reglas repetidas en múltiples pipelines.

### 13.2. Ejemplos

- derivación y validación de un único período mensual,
- comprobación de columnas requeridas,
- validaciones específicas de hechos,
- reglas de negocio comunes.

### 13.3. Diseño

Las validaciones se expresan como funciones pequeñas, reusables y de propósito único.

---

## 14. Repositorios

La carpeta `repositories/` encapsula el acceso a DuckDB por tipo de persistencia.

### 14.1. Objetivo

Separar:

- la lógica analítica de construcción en memoria,
- de la lógica SQL y de persistencia.

### 14.2. Tipos de repositorio

### a) Repositorio de dimensiones

Gestiona upserts por clave natural.

### b) Repositorio de hechos

Gestiona inserciones append de hechos.

El sistema contempla dos variantes:

- inserción de hechos resolviendo claves contra dimensiones persistidas,
- inserción de hechos ya pre-resueltos.

### c) Repositorio de control de carga

Registra la carga exitosa y consulta hashes previos.

### d) Repositorios específicos de hecho

Pueden ofrecer utilidades funcionales específicas, por ejemplo comprobación de existencia mensual por tabla de hechos.

### 14.3. Decisión arquitectónica

Los repositorios no contienen reglas de negocio del flujo. Implementan operaciones persistentes con contratos bien definidos.

---

## 15. Servicios

La carpeta `services/` orquesta operaciones de mayor nivel combinando repositorios.

### 15.1. `persistence_service`

Responsable de ejecutar una persistencia transaccional completa de un dataset dimensional.

Sus responsabilidades incluyen:

- validar parámetros de entrada,
- persistir dimensiones mediante upsert,
- persistir el hecho en modo `resolve_keys` o `pre_resolved`,
- registrar el éxito en `etl_load_control`,
- garantizar `COMMIT`/`ROLLBACK` según resultado.

Esta pieza es uno de los núcleos arquitectónicos del proyecto.

### 15.2. `monthly_load_guard_service`

Responsable de las guardas previas a una carga mensual:

- impedir duplicidad de período en la tabla de hechos correspondiente,
- impedir reprocesado del mismo archivo mediante hash.

### 15.3. Valor arquitectónico

Los servicios permiten componer operaciones complejas manteniendo repositorios simples y reutilizables.

---

## 16. Capa de base de datos

`src/etl_idi/db/duckdb_client.py` encapsula una conexión sencilla a DuckDB.

### 16.1. Responsabilidad

- abrir conexión,
- exponer ejecución SQL,
- cerrar conexión.

### 16.2. Rol en el diseño

Es una capa delgada, suficiente para la PoC, que mantiene el acceso a base de datos explícito y controlado sin introducir un framework adicional.

---

## 17. Control de carga

El sistema incorpora una tabla `etl_load_control` para registrar cargas exitosas.

### 17.1. Finalidad

- trazabilidad operativa,
- prevención de reprocesado,
- soporte a auditoría funcional,
- soporte a análisis de incidencias.

### 17.2. Claves operativas registradas

Conceptualmente, el control de carga registra:

- proceso,
- período,
- hash del fichero origen,
- archivo de entrada,
- hoja procesada,
- identificador de ejecución.

### 17.3. Uso en los pipelines

Cada pipeline utiliza este control como parte de la persistencia transaccional. No se considera completada una carga si no queda registrada.

---

## 18. Logging y trazabilidad

El sistema incorpora logging contextual.

### 18.1. Información contextual esperable

Cada ejecución puede incluir, entre otros:

- `run_id`,
- proceso,
- período,
- hash de fuente,
- archivo de entrada,
- hoja.

### 18.2. Beneficios

- trazabilidad de incidencias,
- verificación de paso a paso,
- correlación entre logs y control de carga,
- soporte operativo y de depuración.

---

## 19. CLI

La CLI vive en `src/etl_idi/cli/main.py` y expone un subcomando por pipeline.

### 19.1. Diseño actual

El registro de subcomandos es explícito.

Cada flujo:

- se importa en `main.py`,
- se registra como subcomando,
- recibe su `input_file`,
- puede admitir `-sheet-name`,
- genera `run_id` mediante la infraestructura de logging,
- invoca su `run_*` correspondiente.

### 19.2. Ventajas del enfoque actual

- simplicidad,
- predictibilidad,
- ausencia de magia,
- facilidad de depuración.

### 19.3. Implicación

Agregar un pipeline nuevo requiere tocar explícitamente la CLI. Esta es una decisión deliberada y razonable en una PoC controlada.

---

## 20. DDL y modelo físico

El modelo físico se define en `sql/ddl/`.

### 20.1. Principios

- claves sustitutas para dimensiones,
- claves naturales únicas cuando procede,
- hechos con columnas no nulas en claves analíticas y medidas,
- control de carga separado,
- DDL legibles y versionables.

### 20.2. Función del scaffold DDL

Permite:

- reconstruir la base local,
- revisar contratos físicos,
- verificar compatibilidad entre construcción en memoria y persistencia,
- identificar restricciones relevantes para el diseño de nuevos flujos.

---

## 21. Flujo general de ejecución de un pipeline mensual

Aunque cada flujo tiene particularidades, el patrón general del sistema es:

1. cargar configuración,
2. validar argumentos de entrada,
3. inicializar contexto de logging,
4. leer XLSX,
5. aplicar ajustes específicos de lectura si son necesarios,
6. construir `df_work`,
7. derivar y validar el período,
8. calcular hash del fichero fuente,
9. ejecutar guardas previas de carga,
10. asegurar cobertura de dimensiones compartidas necesarias,
11. cargar dimensiones compartidas persistidas,
12. construir dimensiones específicas del flujo,
13. construir el hecho,
14. persistir dimensiones específicas y hecho bajo transacción,
15. registrar control de carga,
16. finalizar con logging de cierre.

Este patrón es una de las piezas clave del diseño general.

---

## 22. Interacciones entre componentes

### 22.1. Interacción típica: configuración → pipeline

El pipeline obtiene de `settings.yaml`:

- hoja por defecto,
- ruta del mapping,
- nombre de proceso,
- ruta DuckDB,
- esquema lógico.

### 22.2. Interacción típica: pipeline → transform

El pipeline entrega el `DataFrame` bruto y la ruta del mapping a `build_df_work(...)`.

### 22.3. Interacción típica: pipeline → validación de período

El pipeline deriva el `AnioMes` desde `df_work` mediante una validación reutilizable.

### 22.4. Interacción típica: pipeline → guardas

El pipeline consulta repositorios para:

- existencia previa del período,
- existencia previa del hash del fichero,

y delega en servicios la decisión de bloqueo.

### 22.5. Interacción típica: pipeline → dimensiones compartidas

Cuando un flujo depende de dimensiones compartidas persistidas, el pipeline puede:

- completar su cobertura mediante upsert previo,
- recargarlas desde DuckDB,
- usarlas para resolver claves del hecho.

### 22.6. Interacción típica: pipeline → persistencia transaccional

El pipeline construye:

- `dimension_specs`,
- `fact_spec`,

y delega la persistencia completa a `persist_dataset_transactional(...)`.

---

## 23. Decisiones de arquitectura relevantes

### 23.1. Separación entre `df_work` y modelo dimensional

El sistema no persiste directamente el origen transformado. Primero genera una representación de trabajo y, a partir de ella, construye el modelo dimensional.

### 23.2. Dimensiones compartidas como vocabulario analítico común

Cuando varios flujos comparten una misma entidad semántica, el modelo converge en una única dimensión persistida.

### 23.3. Persistencia genérica con modos explícitos de hecho

La persistencia soporta:

- `resolve_keys`
- `pre_resolved`

Esta decisión evita duplicar servicios de persistencia por tipo de flujo y a la vez mantiene el contrato explícito.

### 23.4. Upsert por clave natural

Las dimensiones se amplían mediante upsert por clave natural, preservando miembros existentes y agregando miembros nuevos.

### 23.5. Guardas por período y hash

La carga incremental se protege por dos ejes:

- período ya existente en el hecho,
- archivo ya procesado según hash.

### 23.6. Uso de miembro técnico para ausencia de máquina

Se modela explícitamente la ausencia operacional de máquina cuando el hecho requiere clave no nula.

### 23.7. CLI explícita

El registro manual de subcomandos simplifica la operación y la depuración.

---

## 24. Guía de incorporación de nuevos flujos

Esta sección está pensada tanto para personas como para asistentes LLM que deban extender el sistema.

### 24.1. Antes de crear un flujo nuevo

Hay que responder, al menos, estas preguntas:

- ¿Cuál es el objetivo analítico del flujo?
- ¿Cuál es el grano del hecho?
- ¿Qué dimensiones pueden reutilizarse?
- ¿Qué dimensiones nuevas hacen falta?
- ¿El hecho se resolverá en persistencia o se construirá pre-resuelto?
- ¿Qué guardas de carga aplican?
- ¿Qué campos del origen son obligatorios y cuáles pueden faltar?
- ¿Existen miembros técnicos necesarios para preservar integridad referencial?

### 24.2. Piezas que normalmente hay que crear

### Configuración

- nueva sección en `settings.yaml`.

### Mapping

- nuevo YAML en `configs/mappings/`.

### Transform

- nuevo `build_df_work(...)` en `transforms/`.

### Dimensiones específicas

- nuevas funciones `build_dim_*` si aplica.

### Hecho

- nueva función `build_fact_*`.

### Pipeline

- nuevo `run_*` en `pipelines/`.

### CLI

- nuevo subcomando en `cli/main.py`.

### DDL

- nuevas tablas o ampliaciones físicas si el modelo lo exige.

### 24.3. Criterio para decidir si una dimensión debe ser compartida

Una dimensión se comparte cuando:

- la entidad tiene significado transversal,
- la clave natural puede definirse de forma estable,
- el uso compartido mejora coherencia analítica,
- no se introducen dependencias espurias entre flujos.

### 24.4. Criterio para decidir si el hecho debe ser `resolve_keys` o `pre_resolved`

Usar `resolve_keys` cuando:

- el hecho puede mantenerse de forma natural hasta persistencia,
- la resolución centralizada simplifica el pipeline.

Usar `pre_resolved` cuando:

- el pipeline necesita controlar explícitamente la resolución en memoria,
- el flujo depende de combinaciones de dimensiones ya materializadas,
- la validación del hecho requiere observar ya las surrogate keys.

### 24.5. Reglas de implementación recomendadas

- no introducir conversiones silenciosas,
- no duplicar lógica ya existente si puede reutilizarse,
- reutilizar validaciones comunes,
- mantener nombres técnicos consistentes,
- documentar miembros técnicos explícitos,
- preservar el grano analítico con validaciones de duplicado,
- hacer que el pipeline sea operable desde CLI.

---

## 25. Guía para incorporar nuevas dimensiones

### 25.1. Definir la semántica

Antes de codificar, debe quedar claro:

- qué representa la dimensión,
- cuál es su clave natural,
- qué atributos son propios de esa clave,
- si sus atributos pueden ser nulos,
- si será compartida o específica.

### 25.2. Crear la función `build_dim_*`

Debe incluir:

- validación de columnas requeridas,
- validación de nulos y vacíos cuando aplique,
- validación de conflictos entre clave natural y atributos,
- deduplicación,
- orden determinista,
- generación de surrogate key en memoria,
- validación del esquema final.

### 25.3. Registrar DDL si la dimensión es nueva

El modelo físico debe existir antes de la persistencia.

### 25.4. Añadir la dimensión a `database.tables` si corresponde

La configuración debe conocer la tabla lógica.

### 25.5. Integrarla en el pipeline

- si es compartida, puede requerir carga previa desde DuckDB,
- si es específica, puede persistirse como parte de `dimension_specs`.

---

## 26. Guía para incorporar nuevos hechos

### 26.1. Definir el grano de forma precisa

Este es el paso más importante. El hecho debe describirse por:

- dimensiones participantes,
- claves que identifican unívocamente el registro,
- medidas incluidas.

### 26.2. Implementar `build_fact_*`

Debe:

- extraer solo columnas necesarias,
- validar precondiciones,
- resolver claves si aplica,
- validar esquema final,
- validar no nulidad de claves y medidas,
- validar duplicados respecto al grano.

### 26.3. Diseñar `fact_spec`

El pipeline debe proporcionar a persistencia un `fact_spec` coherente con el modo elegido.

---

## 27. Guía completa de operación

## 27.1. Inicialización

Antes de operar el sistema:

1. preparar entorno Python,
2. asegurar dependencias instaladas,
3. inicializar DuckDB con los DDL vigentes,
4. revisar `settings.yaml`,
5. verificar rutas locales.

## 27.2. Ejecución de ayuda CLI

La CLI puede invocarse con `--help` a nivel raíz o de subcomando para verificar disponibilidad de pipelines.

## 27.3. Ejecución de un pipeline

Patrón general:

```bash
PYTHONPATH=src python -m etl_idi.cli.main <subcomando> <ruta_xlsx> --sheet-name <hoja>
```

## 27.4. Qué revisar antes de una carga

- existencia del archivo,
- nombre real de la hoja,
- consistencia del mapping,
- correspondencia del origen con la estructura esperada,
- cobertura de dimensiones compartidas si el flujo depende de ellas,
- que el período no haya sido ya cargado,
- que el fichero no haya sido ya procesado.

## 27.5. Qué revisar después de una carga

- finalización sin traceback,
- existencia de filas en la tabla de hechos para el período,
- actualización de dimensiones nuevas o compartidas si aplica,
- registro en `etl_load_control`,
- comportamiento correcto de la guarda anti-duplicado en una segunda ejecución del mismo fichero.

## 27.6. Gestión de errores operativos

### Error de hoja inexistente

Revisar `--sheet-name` o configuración por defecto.

### Error de columnas faltantes

Revisar mapping YAML y estructura real del XLSX.

### Error por claves no resueltas

Revisar cobertura de dimensiones compartidas y necesidad de upsert previo.

### Error por período duplicado

Verificar si se trata de una recarga intencionada o de una repetición no deseada.

### Error por hash duplicado

Verificar si el mismo fichero ya fue procesado.

## 27.7. Criterio para recargas

El sistema está orientado a carga incremental controlada, no a recarga ciega del mismo período. Si se requiere reprocesado, debe definirse una estrategia explícita de operación o mantenimiento.

---

## 28. Guía para trabajo asistido con LLM

Esta sección está diseñada para que un asistente pueda intervenir con contexto suficiente y sin introducir cambios peligrosos.

### 28.1. Principios que el asistente debe respetar

- trabajar con pasos pequeños y verificables,
- no asumir estados no confirmados,
- preferir cambios mínimos y locales,
- no romper contratos ya usados por otros flujos,
- revisar primero la firma real de funciones y tablas,
- validar el estado de DuckDB cuando un error apunte a cobertura dimensional,
- no proponer conversiones silenciosas.

### 28.2. Información que el asistente debe revisar antes de cambiar algo

- `settings.yaml`,
- CLI,
- pipeline afectado,
- transform correspondiente,
- dimensiones relacionadas,
- hecho relacionado,
- servicios de persistencia,
- repositorios involucrados,
- DDL de las tablas afectadas.

### 28.3. Preguntas de diseño que el asistente debe responder antes de proponer cambios

- ¿la entidad es compartida o específica?
- ¿la restricción actual es lógica o accidental?
- ¿el error ocurre en transform, dimensión, hecho, persistencia o esquema físico?
- ¿el modelo permite nulos o requiere un miembro técnico?
- ¿hace falta ampliar cobertura de una dimensión compartida antes de resolver el hecho?

### 28.4. Cambios que requieren especial cuidado

- modificar firma de servicios compartidos,
- cambiar contratos de `fact_spec`,
- tocar DDL de tablas ya en uso,
- renombrar claves naturales,
- introducir miembros técnicos nuevos,
- cambiar mensajes operativos usados para diagnóstico.

---

## 29. Recomendaciones de mantenimiento

- mantener imports limpios y sin elementos no usados,
- evitar literales mágicos cuando representen decisiones de negocio o miembros técnicos,
- centralizar constantes compartidas cuando varios componentes las consumen,
- revisar periódicamente la consistencia entre DDL, transformaciones y persistencia,
- mantener logs suficientemente informativos para reconstruir una ejecución,
- preservar el patrón de pipeline para que los flujos sean homogéneos.

---

## 30. Limitaciones actuales y criterios de evolución

El sistema es una PoC local orientada a estabilidad de diseño y aprendizaje controlado. Esto implica:

- CLI explícita en vez de registro dinámico,
- cliente DuckDB delgado,
- fuerte dependencia de contratos de columnas en XLSX,
- validación intensiva en tiempo de ejecución,
- operación principalmente local.

Estas decisiones son coherentes con la fase del proyecto y favorecen comprensión, trazabilidad y control.

Una evolución futura puede abordar:

- mayor abstracción de pipelines,
- utilidades operativas adicionales,
- documentación por flujo,
- batería de tests automatizados,
- validaciones comparativas orientadas a consumo BI.

---

## 31. Resumen ejecutivo de arquitectura

En términos sintéticos, el sistema se apoya en estas ideas:

- **configuración declarativa** para operación reproducible,
- **transformaciones explícitas** para construir `df_work`,
- **dimensiones y hechos como contratos tabulares verificables**,
- **persistencia transaccional genérica** con soporte a distintos modos de hecho,
- **dimensiones compartidas** como eje de coherencia analítica,
- **guardas operativas** para evitar duplicidades,
- **CLI explícita** como interfaz de operación,
- **DuckDB** como almacén analítico local,
- **Power BI** como consumidor inicial.

El resultado es un scaffold ETL dimensional local, estable, extensible y apto tanto para trabajo humano como para colaboración asistida con LLM cuando se respetan sus contratos y principios.