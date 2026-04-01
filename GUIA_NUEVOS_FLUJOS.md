# Guía de implementación de nuevos flujos en ETL IDI

## 1. Objetivo de esta guía

Este documento describe cómo incorporar **nuevos flujos analíticos** al proyecto ETL IDI cuando el resultado final es una **nueva tabla de hechos**. Está orientado a escenarios en los que el nuevo flujo:

- reutiliza dimensiones compartidas ya existentes;
- introduce nuevas dimensiones específicas;
- combina ambos enfoques en un mismo pipeline.

La guía está pensada para trabajo humano y también para trabajo asistido con un LLM. Por eso explicita decisiones de diseño, contratos entre capas, invariantes del sistema y criterios de implementación.

---

## 2. Principios de diseño aplicables a nuevos flujos

La incorporación de un nuevo flujo debe respetar estos principios:

### 2.1. Separación estricta por capas

Cada responsabilidad debe ubicarse en la capa adecuada:

- **`io/`**: lectura de fuentes y utilidades de entrada/salida.
- **`transforms/`**: construcción de `df_work`, normalización, derivaciones y reglas de conformado.
- **`dimensions/`**: construcción de dimensiones desde `df_work`.
- **`facts/`**: construcción de la tabla de hechos al grano acordado.
- **`repositories/`**: acceso persistente a DuckDB.
- **`services/`**: orquestación de persistencia y guardas.
- **`pipelines/`**: ejecución completa del flujo.
- **`cli/`**: exposición del pipeline como comando ejecutable.
- **`validation/`**: validaciones reutilizables y reglas transversales.
- **`config/` y `configs/`**: settings y mappings declarativos.
- **`sql/ddl/`**: definición física del modelo analítico.

No deben mezclarse responsabilidades de transformación, persistencia y orquestación en un mismo componente.

### 2.2. Contratos explícitos

Cada función trabaja sobre contratos de entrada y salida explícitos:

- columnas requeridas;
- tipos esperados;
- granularidad esperada;
- claves naturales;
- atributos;
- restricciones de nulos y vacíos;
- comportamiento ante datos fuera de catálogo o no mapeados.

Las precondiciones deben expresarse con validaciones estrictas y mensajes de error claros.

### 2.3. Fallo temprano y explícito

El sistema debe fallar en cuanto detecta un estado inconsistente:

- archivos ausentes;
- mapping incompleto;
- columnas faltantes;
- valores fuera de catálogo;
- claves no resolubles;
- duplicados en el grano;
- incompatibilidad con dimensiones compartidas;
- carga mensual duplicada.

No se deben introducir conversiones silenciosas ni supuestos implícitos.

### 2.4. Reutilización de dimensiones compartidas

Si una dimensión ya representa una entidad del dominio de forma válida para más de un flujo, debe reutilizarse como dimensión compartida. Solo se crea una nueva dimensión cuando:

- la entidad no existe aún en el modelo;
- la granularidad requerida es distinta;
- la semántica de negocio no es equivalente;
- el contrato de atributos no encaja en la dimensión existente.

### 2.5. Integración incremental sin romper flujos existentes

La incorporación de un nuevo flujo no debe degradar ni alterar el comportamiento validado de los flujos ya operativos. Cuando una interfaz compartida evoluciona, los pipelines existentes deben adaptarse explícitamente.

---

## 3. Tipología de componentes que intervienen al crear un nuevo flujo

### 3.1. Configuración del flujo

En `configs/settings.yaml` cada flujo debe disponer de una sección propia con, al menos:

- nombre de hoja origen;
- ruta al mapping de columnas;
- nombre de proceso;
- reglas operativas específicas del flujo, si proceden.

Además, `database.tables` debe registrar:

- la nueva tabla de hechos;
- las nuevas dimensiones, si existen.

### 3.2. Mapping declarativo de columnas

El mapping en `configs/mappings/` define la traducción entre nombres de columnas del origen y nombres técnicos del proyecto.

Su función es:

- aislar el código del nombre literal de las columnas fuente;
- permitir renombrado homogéneo;
- reducir lógica hardcodeada en el transform.

El transform debe validar que:

- el archivo existe;
- el YAML es válido;
- existe la clave `source_to_technical`;
- todas las columnas requeridas del origen están presentes;
- el mapping no genera columnas técnicas duplicadas.

### 3.3. Transform principal (`df_work`)

El `df_work` es la capa conformada del flujo. Debe contener:

- nombres técnicos estables;
- derivaciones necesarias para hechos y dimensiones;
- claves naturales compartidas ya normalizadas cuando corresponda;
- reglas de exclusión, reasignación o normalización del flujo.

La regla general es: el `df_work` debe dejar los datos en un estado lo bastante consistente como para construir dimensiones y hechos sin depender de lógica dispersa.

### 3.4. Dimensiones

Cada dimensión construida desde `df_work` debe declarar con claridad:

- columnas requeridas;
- clave natural;
- atributos;
- validaciones de unicidad;
- tratamiento de valores faltantes;
- reglas de consolidación de payload.

Las dimensiones compartidas deben alinearse con el contrato físico persistido en DuckDB.

### 3.5. Hecho

La función de construcción del hecho debe:

- trabajar al grano acordado;
- validar que las columnas base requeridas están presentes;
- resolver claves o recibirlas ya resueltas, según el modo del flujo;
- verificar nulos, vacíos y medidas;
- validar duplicados en el grano final.

### 3.6. Pipeline

El pipeline es la unidad ejecutable del flujo. Su responsabilidad es:

1. cargar settings;
2. leer origen;
3. construir `df_work`;
4. derivar período;
5. calcular hash de archivo;
6. ejecutar guardas previas;
7. preparar o actualizar dimensiones compartidas necesarias;
8. cargar dimensiones persistidas cuando el hecho dependa de ellas;
9. construir dimensiones nuevas;
10. construir hecho;
11. persistir transaccionalmente;
12. registrar control de carga.

### 3.7. Persistencia

La persistencia se realiza de forma transaccional a través del servicio común. Existen dos modos principales de hecho:

- **`resolve_keys`**: el hecho llega con claves naturales y la persistencia resuelve las surrogate keys contra dimensiones persistidas.
- **`pre_resolved`**: el hecho ya llega con surrogate keys resueltas antes de persistir.

La elección depende de cómo esté implementada la construcción del hecho.

---

## 4. Decidir si una dimensión debe ser compartida o nueva

Antes de crear una dimensión, responder estas preguntas:

### 4.1. ¿Representa una entidad ya modelada?

Si la entidad ya existe con una clave natural adecuada y semántica compartible, se debe reutilizar la dimensión existente.

Ejemplos típicos de dimensiones compartidas:

- fecha;
- centro;
- prestación;
- solicitante.

### 4.2. ¿La granularidad coincide?

Si el nuevo flujo necesita una granularidad distinta, no debe reutilizarse la misma dimensión sin rediseñar el contrato.

### 4.3. ¿La clave natural es realmente compatible?

Si el nuevo flujo utiliza otra clave natural o la misma etiqueta semántica con reglas de negocio distintas, debe revisarse si la dimensión sigue siendo compartible.

### 4.4. ¿El flujo necesita atributos no disponibles?

Si faltan atributos no críticos y el DDL los permite como `NULL`, se puede integrar mediante un payload parcial explícito. Si el contrato exige el atributo y el flujo no lo aporta, se debe revisar el modelo antes de continuar.

### 4.5. ¿La entidad es específica del flujo?

Si la entidad solo tiene sentido para ese flujo o no aporta reutilización transversal, debe crearse una dimensión nueva.

---

## 5. Proceso de incorporación de un nuevo flujo de hechos

### 5.1. Definir el grano del hecho

Antes de escribir código, definir de forma inequívoca:

- qué representa una fila;
- qué combinación de claves identifica una observación única;
- qué medidas contiene;
- qué dimensiones intervienen.

Sin esta definición no debe arrancarse la implementación.

### 5.2. Identificar dependencias dimensionales

Clasificar las dimensiones del nuevo flujo en dos grupos:

- **compartidas**: ya existen y deben reutilizarse;
- **nuevas**: no existen y deben modelarse.

### 5.3. Crear o revisar DDL

Añadir o revisar los DDL necesarios en `sql/ddl/`:

- nueva tabla de hechos;
- nuevas dimensiones, si las hay.

Definir explícitamente:

- `PRIMARY KEY`;
- `NOT NULL` donde aplique;
- columnas opcionales;
- claves naturales persistidas;
- nombres consistentes con el modelo.

### 5.4. Declarar configuración en `settings.yaml`

Incorporar:

- sección del flujo;
- tablas nuevas en `database.tables`.

Esto permite que el flujo quede registrado a nivel de configuración.

### 5.5. Crear el mapping de columnas

Añadir el YAML de mapping en `configs/mappings/` y validar que refleja exactamente el origen real.

### 5.6. Implementar el transform del flujo

El transform debe:

- cargar y validar mapping;
- renombrar columnas;
- exigir columnas técnicas mínimas;
- derivar columnas conformadas;
- aplicar reglas del dominio;
- dejar resueltas las claves naturales compartidas necesarias.

Ejemplos de derivaciones típicas:

- fecha natural desde fecha origen;
- centro territorial desde código de centro;
- clasificación o resumen de solicitante;
- recodificaciones explícitas;
- miembros técnicos por ausencia de dato.

### 5.7. Implementar nuevas dimensiones

Crear una función por dimensión nueva, con:

- validaciones de columnas requeridas;
- validación de nulos/vacíos;
- validación de consistencia entre clave natural y atributos;
- ordenación estable;
- creación de surrogate key en memoria.

La surrogate key en memoria se usa para el dataframe local; la persistencia común resuelve la persistida por clave natural.

### 5.8. Integrar dimensiones compartidas

Hay dos patrones válidos:

#### Patrón A. La dimensión compartida ya está completamente poblada
El flujo solo la lee desde DuckDB para resolver claves o construir el hecho.

#### Patrón B. El flujo puede introducir nuevos miembros compartidos
El pipeline debe ejecutar **upserts previos** de la dimensión compartida antes de resolver el hecho.

Este patrón es especialmente relevante cuando:
- el hecho se construye con claves ya resueltas;
- el nuevo flujo introduce fechas, prestaciones o solicitantes aún no presentes en la base.

### 5.9. Implementar la tabla de hechos

Diseñar el constructor del hecho en función del modo elegido:

#### Hecho en modo `resolve_keys`
El dataframe del hecho contiene claves naturales. La persistencia resuelve surrogate keys.

#### Hecho en modo `pre_resolved`
El constructor del hecho hace los `merge` con dimensiones y entrega las surrogate keys ya resueltas.

Este segundo enfoque es apropiado cuando el propio flujo necesita más control sobre la resolución o cuando parte de las dimensiones nuevas todavía no existen persistidas antes de construir el hecho.

### 5.10. Implementar el pipeline completo

El pipeline debe quedar como punto de entrada ejecutable. Debe:

- ser autosuficiente;
- cargar configuración;
- recibir `input_file`, `sheet_name` y `run_id`;
- registrar logs;
- ejecutar guardas;
- persistir transaccionalmente;
- cerrar conexiones siempre con `try/finally`.

### 5.11. Integrar el flujo en la CLI

Añadir el subcomando correspondiente en `src/etl_idi/cli/main.py`:

- import del pipeline;
- función de comando;
- subparser;
- argumentos;
- `set_defaults(func=...)`.

### 5.12. Validar con una primera carga real

La validación mínima debe incluir:

- ayuda de CLI;
- ayuda del subcomando;
- primera ejecución real;
- comprobación de filas persistidas;
- comprobación de `etl_load_control`;
- reejecución para verificar la guarda anti-duplicado.

---

## 6. Tratamiento de dimensiones compartidas en nuevos flujos

### 6.1. `dim_fecha`

Cuando el flujo introduce fechas no presentes en la base, el pipeline debe:

1. construir la dimensión de fecha desde `df_work`;
2. ejecutar upsert previo en DuckDB;
3. recargar la dimensión persistida;
4. usar la versión persistida para resolver `FechaKey`.

Esto es obligatorio si el hecho se construye con claves resueltas.

### 6.2. `dim_centro`

Solo debe reutilizarse si el flujo puede derivar la misma clave natural compartida (`CentroTerritorial`) con reglas compatibles.

Si el flujo no puede derivarla con el contrato actual, no debe forzarse. Hay que revisar el diseño.

### 6.3. `dim_prestacion`

Si el flujo introduce nuevas prestaciones y el contrato físico permite atributos opcionales, puede hacerse upsert con payload parcial explícito. Si el modelo exige atributos no disponibles, debe revisarse antes de seguir.

### 6.4. `dim_solicitant`

El flujo debe aportar:
- clave natural;
- entidad corregida;
- resumen o clasificación si forma parte del contrato compartido.

Si la misma clave natural llega con atributos inconsistentes, el pipeline debe fallar.

---

## 7. Incorporación de nuevas dimensiones específicas

Cuando una dimensión no existe y solo aplica al nuevo flujo:

1. definir DDL;
2. implementar constructor en `dimensions/`;
3. registrar tabla en `settings.yaml`;
4. añadirla al `dimension_specs` del pipeline;
5. persistirla junto con el hecho en la misma transacción si aplica.

El criterio principal es que la dimensión nueva debe encapsular una entidad del dominio, no una conveniencia técnica temporal.

---

## 8. Miembros técnicos y tratamiento de valores faltantes

A veces el origen no informa una clave natural que el modelo físico exige como no nula. En ese caso puede definirse un **miembro técnico explícito** si y solo si:

- la ausencia del dato es una situación funcional real;
- el modelo exige una clave no nula;
- el uso del miembro técnico es semánticamente más correcto que descartar la fila.

Ejemplo de patrón:
- constante centralizada en la dimensión;
- mismo valor reutilizado por el hecho;
- descripción técnica explícita;
- sin conversiones silenciosas.

Un miembro técnico no debe ocultar errores de calidad de dato desconocidos. Debe responder a una decisión de modelado consciente.

---

## 9. Uso del servicio de persistencia

### 9.1. `dimension_specs`

Cada entrada debe describir:

- `table_name`
- `df_dim`
- `natural_key_col`
- `surrogate_key_col`
- `attribute_cols`

### 9.2. `fact_spec`

Debe incluir, como mínimo:

- `table_name`
- `df_fact`
- `insert_cols`
- `fact_mode`

Si `fact_mode == "resolve_keys"`, también debe incluir:

- `measure_cols`
- `dimension_join_specs`

Si `fact_mode == "pre_resolved"`, el hecho debe llegar ya con las claves resueltas.

### 9.3. Comportamiento transaccional

La persistencia:

- abre transacción;
- hace upsert de dimensiones declaradas;
- inserta el hecho;
- registra el control de carga;
- hace `COMMIT` solo si todo ha ido bien;
- hace `ROLLBACK` ante cualquier error.

---

## 10. Guardas mensuales y control de carga

Cada flujo mensual debe protegerse contra:

- carga repetida del mismo período en la tabla de hechos correspondiente;
- carga repetida del mismo archivo fuente por hash.

La comprobación de mes debe apuntar a la tabla de hechos correcta y el mensaje de error debe ser coherente con el flujo ejecutado.

`etl_load_control` actúa como registro de auditoría operativa de las cargas exitosas.

---

## 11. Convenciones de código

### 11.1. Scripts y módulos

Cada script debe llevar:

1. primera línea comentada con la ruta completa + nombre de archivo;
2. docstring breve.

### 11.2. Validaciones

- usar validaciones explícitas;
- no usar conversiones silenciosas;
- no asumir resultados no confirmados;
- fallar pronto;
- mensajes de error concretos.

### 11.3. Comentarios

Los bloques relevantes deben ir comentados, especialmente cuando encapsulan una decisión de negocio o una excepción de modelado.

### 11.4. Nombres

Usar terminología consistente con el modelo:
- dimensión;
- hecho;
- clave natural;
- surrogate key;
- grano;
- payload;
- upsert;
- flujo;
- dimensión compartida;
- dimensión específica.

---

## 12. Guía operativa completa para nuevos flujos

### 12.1. Preparación

1. verificar que el DDL está creado;
2. verificar settings;
3. verificar mapping;
4. comprobar nombre real de hoja;
5. comprobar fila de cabecera real;
6. revisar si existe columna vacía inicial del XLSX.

### 12.2. Validación de CLI

Antes de cargar datos reales:

- comprobar ayuda global;
- comprobar ayuda del subcomando.

### 12.3. Primera ejecución

Lanzar el flujo con un archivo real y observar el primer error real. No encadenar varios cambios sin validar el estado intermedio.

### 12.4. Diagnóstico incremental

Ante un error:

1. identificar la capa que falla;
2. corregir solo el punto mínimo necesario;
3. re-ejecutar;
4. observar el siguiente estado real.

### 12.5. Verificación posterior a carga

Comprobar en DuckDB:

- filas del hecho para el período;
- filas en dimensiones nuevas;
- crecimiento de dimensiones compartidas, si aplica;
- fila correspondiente en `etl_load_control`.

### 12.6. Verificación de duplicados

Repetir la misma carga. Debe bloquearse por período o por hash, según corresponda.

---

## 13. Checklist de incorporación de un nuevo flujo

- [ ] Definir el grano del hecho.
- [ ] Identificar dimensiones compartidas y nuevas.
- [ ] Crear o revisar DDL.
- [ ] Registrar tablas y settings.
- [ ] Crear mapping.
- [ ] Implementar transform.
- [ ] Implementar nuevas dimensiones.
- [ ] Diseñar integración con dimensiones compartidas.
- [ ] Elegir `fact_mode`.
- [ ] Implementar hecho.
- [ ] Implementar pipeline.
- [ ] Integrar en CLI.
- [ ] Ejecutar validación de ayuda CLI.
- [ ] Ejecutar primera carga real.
- [ ] Verificar persistencia en DuckDB.
- [ ] Verificar `etl_load_control`.
- [ ] Verificar guarda anti-duplicado.
- [ ] Limpiar imports, constantes y literales mágicos.

---

## 14. Recomendaciones para trabajo con un LLM

Cuando se trabaje con un asistente LLM sobre este proyecto, conviene mantener estas reglas:

### 14.1. Trabajar siempre sobre estado confirmado
No pedir cambios sobre una suposición. Compartir:
- archivo real;
- error real;
- salida real;
- contenido actual del módulo.

### 14.2. Pedir cambios atómicos
Un solo paso por vez:
- un único archivo;
- un único bloque;
- una única validación.

### 14.3. Exigir rutas y contenido completos
Cuando se revise un módulo:
- pegar el archivo completo o el bloque exacto requerido;
- no resumir contenido;
- no omitir imports o helpers relevantes.

### 14.4. Usar validaciones explícitas
El LLM debe proponer cambios que:
- fallen pronto;
- no oculten errores;
- no introduzcan defaults silenciosos salvo decisión de modelado explícita.

### 14.5. Confirmar con ejecución real
Toda modificación debe cerrarse con una prueba ejecutada de verdad:
- ayuda CLI;
- carga real;
- consulta a DuckDB;
- prueba anti-duplicado.

---

## 15. Criterios de aceptación de un nuevo flujo

Un flujo se considera incorporado correctamente cuando:

1. tiene configuración declarada;
2. tiene mapping validado;
3. tiene pipeline ejecutable desde CLI;
4. persiste en DuckDB sin errores;
5. registra la carga en `etl_load_control`;
6. resuelve sus dimensiones compartidas o las actualiza correctamente;
7. persiste sus dimensiones nuevas, si aplica;
8. pasa la validación de no duplicado;
9. no rompe flujos existentes;
10. deja el código con imports, constantes y contratos limpios.

---

## 16. Resumen operativo

La incorporación de un nuevo flujo de hechos en ETL IDI consiste en modelar explícitamente:

- su grano;
- sus dependencias dimensionales;
- su transform conformado;
- su estrategia de resolución de claves;
- su persistencia transaccional;
- su exposición en CLI;
- y su validación operativa en DuckDB.

La regla general del proyecto es simple:

**cada flujo debe integrarse como una pieza explícita, validable, trazable y compatible con el modelo compartido del data warehouse.**
