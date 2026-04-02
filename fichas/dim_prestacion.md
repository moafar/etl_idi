# 1. Definición actual

## Grano

Una fila por `PrestacioNivell9Desc`.

## Clave natural

`PrestacioNivell9Desc`

## Clave sustituta

`PrestacionKey`

## Atributos mínimos

- `PrestacionKey`
- `PrestacioDescripcio`
- `PrestacioNivell9Desc`

## Semántica de atributos

- `PrestacioNivell9Desc`: identificador natural de la prestación al nivel de desagregación definido para la dimensión compartida.
- `PrestacioDescripcio`: agrupador descriptivo estable asociado a `PrestacioNivell9Desc`.
- `PrestacionKey`: clave técnica de la dimensión para relacionar con tablas de hechos.

# 2. Columnas requeridas para construir la dimensión

## Columnas mínimas obligatorias

Para construir `DimPrestacion` en su definición actual son obligatorias estas columnas de entrada:

- `PrestacioNivell9Desc` → Define el grano y la clave natural de la dimensión.
- `PrestacioDescripcio` → Es un atributo mínimo de la dimensión.

## Restricción explícita

Las demás columnas que puedan estar presentes en la fuente no son requeridas para la definición actual de `DimPrestacion`.

En particular:

- `PrestacioNivell1Desc` puede estar presente pero no es columna requerida para construir la dimensión en su versión vigente.

# 3. Reglas de calidad acordadas

- La construcción de `DimPrestacion` debe lanzar error si `PrestacioNivell9Desc` es nulo.
- La construcción de `DimPrestacion` debe lanzar error si `PrestacioNivell9Desc` viene vacío.
- La construcción de `DimPrestacion` debe lanzar error si `PrestacioDescripcio` es nulo.
- La construcción de `DimPrestacion` debe lanzar error si `PrestacioDescripcio` viene vacía.
- La construcción de `DimPrestacion` debe lanzar error si un mismo `PrestacioNivell9Desc` aparece asociado a más de una `PrestacioDescripcio`.
- La construcción de `DimPrestacion` debe lanzar error si existe más de una fila para la misma `PrestacioNivell9Desc`.
- La construcción de `DimPrestacion` debe lanzar error si falta cualquiera de las dos columnas mínimas obligatorias requeridas para construir la dimensión.

# 4. Observaciones técnicas

`DimPrestacion` es una dimensión compartida y conformada.

La definición actual es compatible con `DEMANDA` y con `ACTIVIDAD`.

`PrestacioNivell9Desc` debe mantenerse como clave natural compartida de la dimensión.

`PrestacioNivell1Desc` no forma parte de la definición actual de `DimPrestacion` como atributo mínimo y no debe tratarse como columna requerida de construcción.

Si más adelante se decide incorporar otros atributos de prestación, deberá hacerse mediante una regla explícita compatible con el grano definido y sin convertir columnas auxiliares en requisitos implícitos.

# 5. Estado de cierre

<<Ficha en revisión>>