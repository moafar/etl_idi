# FactActividad

## 1. Tabla de hechos

### `FactActividad`

### Grano

- Una fila por combinación única de:
    - `FechaKey`
    - `HoraPrestacio`
    - `CentroKey`
    - `SolicitantKey`
    - `PrestacionKey`
    - `MaquinaKey`
    - `PacienteKey`

### Medida

- `NumeroPrestacions`

### Regla de agregación

- `FactActividad` no debe agregarse antes de cargar si el origen ya respeta el grano definido.
- Si en la tabla de trabajo aparecen varias filas para la misma combinación de claves del grano, la transformación debe lanzar error.
- `NumeroPrestacions` debe conservar el valor informado en el origen.
- En la casuística validada del origen actual, `NumeroPrestacions` toma valor `1`.

### Observaciones

- `FactActividad` debe usar dimensiones compartidas y conformadas.
- `FactActividad` no debe almacenar atributos descriptivos que pertenezcan a dimensiones.
- `FactActividad` debe cargar únicamente claves sustitutas de dimensión, `HoraPrestacio` y la medida `NumeroPrestacions`.
- `HoraPrestacio` forma parte del grano del hecho y no debe eliminarse ni agregarse, porque un mismo paciente puede recibir la misma prestación el mismo día y en el mismo centro con distinta hora.
- `PacientNHC` no debe quedar como dimensión degenerada en el hecho; debe resolverse mediante `PacienteKey`.

---

## 2. Dimensiones requeridas por `FactActividad`

- `DimFecha`
- `DimCentro`
- `DimPrestacion`
- `DimSolicitant`
- `DimMaquina`
- `DimPaciente`

---

## 3. Dependencias de construcción

### Tabla de trabajo transformada

Antes de construir `FactActividad`, la tabla de trabajo transformada debe haber aplicado:

- normalización de nombres técnicos
- derivación temporal base desde `DataPrestacio`
- validación estricta de `HoraPrestacio`
- validación estricta de `NumeroPrestacions`
- validación de conformación de centro territorial
- construcción y validación de las dimensiones requeridas

### Construcción del hecho

`FactActividad` debe construirse:

- después de resolver las claves sustitutas de las dimensiones
- después de validar el grano evento acordado
- sin agregación previa si el origen ya respeta el grano acordado

---

## 4. Reglas de resolución de claves

- `FechaKey` se resuelve contra `DimFecha` mediante `FechaNatural` derivada desde `DataPrestacio`.
- `CentroKey` se resuelve contra `DimCentro` mediante `CentroTerritorial`.
- `PrestacionKey` se resuelve contra `DimPrestacion` mediante `PrestacioNivell9Desc`.
- `SolicitantKey` se resuelve contra `DimSolicitant` mediante `UPSolicitantCorregida`.
- `MaquinaKey` se resuelve contra `DimMaquina` mediante `MaquinaPrestacioCodi`.
- `PacienteKey` se resuelve contra `DimPaciente` mediante `PacientNHC`.

---

## 5. Reglas de calidad acordadas

- La construcción de `FactActividad` debe lanzar error si falta alguna de las dimensiones requeridas.
- La construcción de `FactActividad` debe lanzar error si falta alguna de las columnas requeridas en la tabla de trabajo transformada.
- La construcción de `FactActividad` debe lanzar error si `DataPrestacio` es nula.
- La construcción de `FactActividad` debe lanzar error si `HoraPrestacio` es nula.
- La construcción de `FactActividad` debe lanzar error si `CentroTerritorial` es nulo.
- La construcción de `FactActividad` debe lanzar error si `UPSolicitantCorregida` es nula.
- La construcción de `FactActividad` debe lanzar error si `PrestacioNivell9Desc` es nula.
- La construcción de `FactActividad` debe lanzar error si `MaquinaPrestacioCodi` es nula.
- La construcción de `FactActividad` debe lanzar error si `PacientNHC` es nulo.
- La construcción de `FactActividad` debe lanzar error si `NumeroPrestacions` es nulo.
- La construcción de `FactActividad` debe lanzar error si `NumeroPrestacions` es negativa.
- La construcción de `FactActividad` debe lanzar error si no puede resolverse alguna surrogate key de dimensión.
- La construcción de `FactActividad` debe lanzar error si existen duplicados en el grano del hecho tras resolver claves.

---

## 6. Restricciones de diseño

- `FactActividad` debe mantenerse alineada con dimensiones compartidas para permitir análisis cruzados con otras tablas de hechos.
- Las reglas especiales de negocio de `ACTIVIDAD` no deben romper la comparabilidad entre hechos a través de las dimensiones compartidas.
- Los identificadores operativos del origen no deben permanecer en la tabla de hechos una vez resueltas las claves sustitutas, salvo `HoraPrestacio`, que forma parte del grano analítico acordado.
- `FactActividad` debe cargar únicamente claves sustitutas de dimensión, `HoraPrestacio` y la medida `NumeroPrestacions`.
- `HoraPrestacio` forma parte del grano del hecho y no debe eliminarse, agregarse ni modelarse como dimensión separada.

---

## 7. Estado de cierre

- `<<Ficha en revisión>>`