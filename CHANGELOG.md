## [v0.10.0] - 2026-04-02

### Cambios principales

- **Normalización de nomenclatura**: Unificación de los nombres de columnas relacionadas con Solicitant (`UPSolicitantCorregida`, `UPSolicitantEntitatCorregida`) en todos los pipelines, transformaciones y dimensiones. Se elimina la ambigüedad entre mayúsculas/minúsculas.
- **Refactor de dimensiones compartidas**:
  - `dim_prestacion`: Simplificación del contrato, eliminando la dependencia de `Nivell1Desc` y alineando la lógica con la ficha de acuerdos.
  - `dim_maquina` y `dim_paciente`: Mejorada la resolución y persistencia de claves sustitutas para evitar incoherencias en cargas múltiples.
  - Se añaden fichas de definición técnica para todas las dimensiones y hechos principales en la carpeta `fichas/`.
- **Validaciones reforzadas**:
  - Se incorpora un nuevo módulo de validaciones cruzadas para `fact_actividad` (`validation/fact_actividad_checks.py`), equiparando la cobertura de validaciones con `fact_demanda`.
  - Validaciones de reconciliación por claves de negocio y grano en ambos pipelines.
- **Refactor de pipelines**:
  - `actividad_mensual.py`: Reestructura la carga de dimensiones específicas y compartidas, y añade validaciones post-carga.
  - `demanda_mensual.py`: Ajustes menores en la secuencia de guardas y validaciones.
- **Documentación y guías**:
  - Ampliación de la guía de uso (`GUIA_USO.md`) con ejemplos de carga, inicialización y verificación de la base de datos.
  - Se añade un backlog de inconsistencias y mejoras pendientes en `TODO.md`.

### Correcciones y mejoras menores

- Eliminación de código y repositorios no utilizados.
- Corrección de comentarios y detalles cosméticos en mappings y scripts.

---

## v0.9.0 - 2026-04-01

## Resumen

La versión **v0.9.0** amplía el alcance del sistema incorporando el flujo **ACTIVIDAD** como segunda tabla de hechos operativa del proyecto. Esta versión consolida el uso de dimensiones compartidas, introduce dimensiones específicas para el nuevo flujo y extiende la capa de persistencia para soportar estrategias distintas de construcción de hechos dentro del mismo scaffold ETL.

El resultado es un sistema capaz de operar más de un flujo analítico mensual sobre DuckDB con una CLI unificada, control de carga y validaciones estrictas.

---

## Novedades principales

### Incorporación del flujo ACTIVIDAD

Se incorpora el pipeline mensual **ACTIVIDAD** con soporte para:

- lectura de origen XLSX;
- construcción de `df_work`;
- derivación de claves naturales compartidas;
- construcción de dimensiones específicas;
- construcción de `fact_actividad`;
- persistencia en DuckDB;
- control de carga y bloqueo de duplicados.

### Integración sobre el modelo compartido

ACTIVIDAD se integra reutilizando dimensiones compartidas del modelo analítico cuando la semántica del dominio lo permite, en particular para:

- fecha;
- centro;
- prestación;
- solicitante.

### Nuevas dimensiones específicas

Se incorporan al modelo las dimensiones:

- `dim_maquina`
- `dim_paciente`

Estas dimensiones encapsulan entidades propias del flujo ACTIVIDAD y se persisten junto con la nueva tabla de hechos.

### Nueva tabla de hechos

Se incorpora:

- `fact_actividad`

---

## Cambios técnicos relevantes

### Persistencia compatible con distintos modos de hecho

La capa de persistencia se amplía para soportar dos estrategias:

- hechos con resolución de claves durante la persistencia (`resolve_keys`);
- hechos pre-resueltos antes de persistir (`pre_resolved`).

Esto permite incorporar nuevos flujos sin duplicar la lógica transaccional común.

### Inserción de hechos pre-resueltos

Se añade soporte específico en el repositorio de hechos para insertar filas cuyo dataframe ya contiene las surrogate keys resueltas.

### Generalización de la comprobación mensual

La comprobación de existencia de período deja de estar acoplada a una única tabla de hechos y pasa a ser reutilizable por flujo.

### Mensajes de guardas desacoplados por tabla de hechos

Las guardas mensuales pasan a informar de forma coherente la tabla de hechos correspondiente al flujo ejecutado.

---

## Integración operativa de ACTIVIDAD

### Configuración

Se amplía la configuración del proyecto para incluir:

- sección específica de `actividad`;
- registro de:
  - `dim_maquina`
  - `dim_paciente`
  - `fact_actividad`

### CLI

La CLI incorpora el subcomando:

- `actividad-mensual`

### Integración con dimensiones compartidas

El pipeline de ACTIVIDAD incorpora carga y uso de dimensiones compartidas persistidas en DuckDB, y ejecuta upserts previos cuando el flujo introduce miembros aún no presentes en el modelo compartido.

### Tratamiento de máquina no informada

Se introduce un miembro técnico explícito para representar casos sin máquina informada, manteniendo la compatibilidad con el modelo físico del hecho.

---

## Calidad y operación

### Validaciones reforzadas

Se extiende la validación estricta del sistema a la nueva integración de ACTIVIDAD, incluyendo:

- columnas requeridas;
- claves resolubles;
- payload dimensional consistente;
- duplicados en el grano;
- bloqueo de recargas de período y de archivo.

### Validación operativa del nuevo flujo

La versión queda validada con cargas mensuales reales del flujo ACTIVIDAD, comprobación de persistencia en DuckDB y verificación del control anti-duplicado.

---

## Estado del sistema en v0.9.0

La versión **v0.9.0** deja el proyecto en un estado en el que:

- **DEMANDA** sigue operando sobre el scaffold existente;
- **ACTIVIDAD** queda integrado como flujo mensual ejecutable;
- el sistema soporta múltiples tablas de hechos dentro del mismo modelo analítico;
- la arquitectura queda preparada para seguir incorporando nuevos flujos sobre dimensiones compartidas y dimensiones específicas según las necesidades del dominio.

# v0.8.0 - 2026-03-27

## Resumen

La versión **v0.8.0** establece el **primer flujo analítico operativo del proyecto ETL IDI** mediante la implantación del flujo **DEMANDA** sobre una arquitectura ETL local orientada a DuckDB. Esta versión define el scaffold funcional del sistema, el modelo dimensional inicial, la ejecución por CLI y la persistencia transaccional necesaria para soportar cargas mensuales controladas desde ficheros XLSX.

Se trata de la versión en la que el proyecto pasa de estructura base a **pipeline analítico ejecutable**, con trazabilidad, validación estricta y soporte para explotación inicial en Power BI.

---

## Novedades principales

### Creación del flujo DEMANDA

Se incorpora el flujo **DEMANDA** como primer pipeline completo del sistema, con soporte para:

- lectura de origen XLSX;
- transformación y conformado de datos hacia `df_work`;
- construcción de dimensiones analíticas;
- construcción de la tabla de hechos;
- validaciones de calidad y de período;
- persistencia en DuckDB;
- registro de control de carga;
- protección frente a duplicados de período y de archivo.

### Puesta en marcha del scaffold ETL del proyecto

Se consolida la estructura base del proyecto con separación por capas y responsabilidades:

- configuración;
- lectura de datos;
- transformaciones;
- dimensiones;
- hechos;
- repositorios;
- servicios;
- validaciones;
- pipelines;
- CLI;
- DDL SQL.

Esta organización define la base sobre la que se apoyan los flujos posteriores.

### CLI operativa para ejecución mensual

Se incorpora una CLI de proyecto con subcomando específico para la ejecución mensual de DEMANDA, lo que convierte el flujo en una unidad operativa reproducible desde terminal.

---

## Arquitectura y diseño del sistema

### Primer modelo dimensional operativo

La versión define el primer modelo analítico con foco en DEMANDA, incluyendo:

#### Dimensiones
- `dim_fecha`
- `dim_centro`
- `dim_prestacion`
- `dim_solicitant`
- `dim_estado_prestacion`

#### Tabla de hechos
- `fact_demanda`

### Separación por capas

El diseño se apoya en una arquitectura por capas con contratos explícitos:

- **`io/`** para lectura de archivos y utilidades de entrada/salida;
- **`transforms/`** para construcción de `df_work`;
- **`dimensions/`** para la derivación de dimensiones;
- **`facts/`** para la construcción del hecho;
- **`repositories/`** para acceso a DuckDB;
- **`services/`** para orquestación transaccional y guardas;
- **`validation/`** para reglas reutilizables;
- **`pipelines/`** para la ejecución completa del flujo;
- **`cli/`** para la interfaz operativa.

Este diseño establece desde el inicio una base modular, trazable y ampliable.

---

## Cambios funcionales relevantes

### Lectura estricta de origen XLSX

Se implanta una lectura genérica y estricta de archivos XLSX con validación de:

- existencia del archivo;
- existencia de filas;
- existencia de columnas;
- parametrización explícita de hoja y cabecera.

### Transformación del flujo DEMANDA

El flujo DEMANDA incorpora un transform dedicado para:

- aplicar mapping declarativo desde YAML;
- validar columnas requeridas;
- renombrar a nomenclatura técnica estable;
- construir `df_work` como capa conformada del pipeline.

### Construcción de dimensiones

Se implementan funciones de construcción de dimensiones a partir de `df_work`, con validaciones de:

- columnas requeridas;
- nulos y vacíos;
- unicidad por clave natural;
- consistencia de atributos.

### Construcción de `fact_demanda`

Se implementa la tabla de hechos de DEMANDA con validaciones del grano y soporte para persistencia mediante resolución de claves de dimensión contra las tablas persistidas.

### Derivación y validación de período

Se incorpora una validación reutilizable de período mensual para asegurar que cada carga corresponde a un único mes analítico.

### Hash de archivo fuente

Se incorpora cálculo de hash del archivo de entrada para reforzar el control de cargas repetidas.

---

## Persistencia y control de carga

### Persistencia transaccional

Se implanta la persistencia transaccional del dataset analítico, incluyendo:

- upsert de dimensiones por clave natural;
- inserción de filas del hecho;
- registro de éxito en control de carga;
- `COMMIT` en caso de éxito;
- `ROLLBACK` ante cualquier error.

### Resolución de claves de dimensión en persistencia

La inserción del hecho se apoya en resolución de surrogate keys contra dimensiones persistidas, lo que establece el patrón inicial de integración entre tablas de hechos y dimensiones.

### Registro en `etl_load_control`

Cada carga exitosa queda registrada con información operativa del proceso, el período y el archivo fuente.

### Guardas previas de carga mensual

Se incorporan guardas para evitar:

- duplicidad del mismo período en el hecho;
- repetición de un archivo ya cargado.

---

## Configuración

### `settings.yaml`

Se establece la configuración central del proyecto con:

- nombre de aplicación;
- rutas base;
- ubicación de DuckDB;
- esquema;
- nombres de tablas;
- sección específica del flujo DEMANDA.

### Mapping declarativo

Se incorpora el mapping de columnas de DEMANDA en `configs/mappings/`, permitiendo desacoplar el código de los nombres literales del origen.

---

## DDL y base de datos

### Definición física inicial del data warehouse

Se incorporan los DDL necesarios para el modelo analítico inicial, incluyendo:

- creación de dimensiones;
- creación de `fact_demanda`;
- estructura de `etl_load_control`.

### Inicialización de base

Se incorpora el script de inicialización del data warehouse para crear el esquema y las tablas necesarias en DuckDB.

---

## Calidad y validación

### Enfoque de fallo temprano

La versión adopta desde el inicio un principio de validación estricta y fallo temprano:

- no se asumen resultados no confirmados;
- no se realizan conversiones silenciosas;
- las precondiciones se validan explícitamente;
- los errores se emiten con mensajes concretos y localizables.

### Trazabilidad mediante logging

Se incorpora logging de ejecución con contexto operativo para facilitar diagnóstico de cargas y seguimiento del pipeline.

---

## Entorno objetivo

La versión se diseña para ejecución local en el entorno objetivo del proyecto:

- Windows host
- WSL Ubuntu
- VSCode
- Python
- DuckDB
- XLSX como fuente
- Power BI como consumidor inicial

---

## Estado del sistema en v0.8.0

La versión **v0.8.0** deja el proyecto en un estado en el que:

- existe un **primer flujo analítico operativo**;
- DEMANDA puede ejecutarse como carga mensual controlada;
- el data warehouse en DuckDB dispone de un modelo dimensional inicial;
- la CLI permite operación reproducible;
- la arquitectura base del proyecto queda preparada para extenderse con nuevos flujos, nuevas dimensiones y nuevos hechos.
