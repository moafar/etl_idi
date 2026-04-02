# 1. Definición actual

## Grano

Una fila por `Fecha` a nivel diario.

## Clave natural

`FechaNatural` con formato `YYYY-MM-DD`.

## Clave sustituta

`FechaKey`

## Atributos mínimos

- `FechaKey`
- `Fecha`
- `FechaNatural`
- `Anio`
- `Mes`
- `Dia`
- `AnioMes`

## Semántica de atributos

- `Fecha`: fecha calendario normalizada sin componente horaria.
- `FechaNatural`: identificador natural de la fecha en formato `YYYY-MM-DD`.
- `Anio`: componente de año de la fecha analítica.
- `Mes`: componente de mes de la fecha analítica.
- `Dia`: componente de día de la fecha analítica.
- `AnioMes`: agrupador mensual derivado en formato `YYYYMM`.
- `FechaKey`: clave técnica de la dimensión para relacionar con tablas de hechos.

# 2. Columnas requeridas para construir la dimensión

## Columnas mínimas obligatorias por origen

Para construir `DimFecha` en su definición actual son obligatorias estas columnas de entrada, según el origen:

## Demanda

- `Data prestació` → Es la columna mínima obligatoria para construir la fecha diaria base de la dimensión.

## Actividad

- `DataPrestacio` → Es la columna mínima obligatoria para construir la fecha diaria base de la dimensión.

## Restricción explícita

Las demás columnas que puedan estar presentes en la fuente no son requeridas para la definición actual de `DimFecha`.

En particular:

- En `DEMANDA`, `AnyPrestacio` puede estar presente pero no es columna requerida para construir la dimensión en su versión vigente.
- En `DEMANDA`, `MesPrestacio` puede estar presente pero no es columna requerida para construir la dimensión en su versión vigente.
- En cualquier origen, columnas auxiliares derivadas a partir de la fecha pueden estar presentes pero no son columnas requeridas para construir la dimensión en su versión vigente.

# 3. Reglas de derivación

La construcción de `DimFecha` debe partir de una fecha diaria de origen.

A partir de esa fecha deben derivarse de forma explícita:

- `Fecha`
- `FechaNatural`
- `Anio`
- `Mes`
- `Dia`
- `AnioMes`

Las reglas mínimas de derivación son:

- `Fecha` debe quedar normalizada sin componente horaria.
- `FechaNatural` debe derivarse desde `Fecha` con formato `YYYY-MM-DD`.
- `Anio` debe derivarse desde `Fecha`.
- `Mes` debe derivarse desde `Fecha`.
- `Dia` debe derivarse desde `Fecha`.
- `AnioMes` debe derivarse como composición `Anio` + `Mes` en formato `YYYYMM`.

# 4. Reglas de calidad acordadas

- La construcción de `DimFecha` debe lanzar error si `Fecha` es nula.
- La construcción de `DimFecha` debe lanzar error si `FechaNatural` es nula.
- La construcción de `DimFecha` debe lanzar error si `Anio` es nulo.
- La construcción de `DimFecha` debe lanzar error si `Mes` es nulo.
- La construcción de `DimFecha` debe lanzar error si `Dia` es nulo.
- La construcción de `DimFecha` debe lanzar error si `Mes` está fuera del rango `1` a `12`.
- La construcción de `DimFecha` debe lanzar error si `Dia` está fuera del rango válido para la fecha informada.
- La construcción de `DimFecha` debe lanzar error si `FechaNatural` no coincide exactamente con `Fecha` en formato `YYYY-MM-DD`.
- La construcción de `DimFecha` debe lanzar error si `AnioMes` no coincide exactamente con la composición `Anio` + `Mes` en formato `YYYYMM`.
- La construcción de `DimFecha` debe lanzar error si existe más de una fila para la misma `FechaNatural`.
- La construcción de `DimFecha` debe lanzar error si falta la columna mínima obligatoria requerida según el origen para construir la dimensión.

# 5. Observaciones técnicas

- `DimFecha` es una dimensión compartida y conformada.
- La dimensión tiene grano diario, aunque distintos hechos puedan analizarse o agregarse después a otros niveles temporales.
- `DEMANDA` puede usar `DimFecha` a nivel diario y también agregar a nivel mensual mediante el atributo `AnioMes`.
- `ACTIVIDAD` la usa a nivel diario mediante `FechaNatural`.
- `AnioMes` es un atributo derivado de la dimensión y no una clave natural alternativa.
- La misma dimensión debe ser reutilizable por múltiples tablas de hechos aunque los orígenes lleguen con nombres de columna distintos para la fecha base.

# 6. Estado de cierre

<<Ficha en revisión>>