# Ficha de acuerdos — `FactDemanda`

## 1. Tabla de hechos

### `FactDemanda`

### Grano

- Una fila por combinación única de:
    - `FechaKey`
    - `CentroKey`
    - `PrestacionKey`
    - `SolicitantKey`
    - `EstadoPrestacionKey`

### Medida

- `NumeroPrestacions`

### Regla de agregación

- Si en la tabla de trabajo aparecen varias filas para la misma combinación de claves, deben agregarse sumando `NumeroPrestacions` antes de cargar la tabla de hechos.

### Observaciones

- `FactDemanda` debe usar dimensiones compartidas y conformadas.
- `FactDemanda` no debe almacenar atributos descriptivos que pertenezcan a dimensiones.
- Las reglas de negocio derivadas y las exclusiones deben aplicarse en la tabla de trabajo transformada antes de construir la tabla de hechos.
- La tabla de hechos debe cargarse únicamente con claves sustitutas de dimensión y la medida `NumeroPrestacions`.

---

## 2. Dimensiones requeridas por `FactDemanda`

- `DimFecha`
- `DimCentro`
- `DimPrestacion`
- `DimSolicitant`
- `DimEstadoPrestacion`

---

## 3. Dependencias de construcción

### Tabla de trabajo transformada

Antes de construir `FactDemanda`, la tabla de trabajo transformada debe haber aplicado:

- clasificación de solicitante
- asignación de centro base
- clasificación de centro
- exclusiones de registros

### Construcción del hecho

`FactDemanda` debe construirse:

- después de resolver las claves sustitutas de las dimensiones
- después de aplicar las exclusiones aprobadas
- agregando por el grano acordado

---

## 4. Restricciones de diseño

- `FactDemanda` debe mantenerse alineada con dimensiones compartidas para permitir análisis cruzados con otras tablas de hechos.
- Las reglas especiales de negocio de `DEMANDA` no deben romper la comparabilidad entre hechos a través de las dimensiones compartidas.

---

## 5. Pendientes

- `<<Sin pendientes abiertos en esta ficha>>`