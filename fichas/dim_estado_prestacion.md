# 1. Definición actual

## Grano

Una fila por `PrestacioEstatCodi`.

## Clave natural

`PrestacioEstatCodi`

## Clave sustituta

`EstadoPrestacionKey`

## Atributos mínimos

- `EstadoPrestacionKey`
- `PrestacioEstatCodi`

## Semántica de atributos

- `PrestacioEstatCodi`: identificador natural del estado de la prestación disponible en el origen.
- `EstadoPrestacionKey`: clave técnica de la dimensión para relacionar con tablas de hechos.

# 2. Columnas requeridas para construir la dimensión

## Columnas mínimas obligatorias

Para construir `DimEstadoPrestacion` en su definición actual es obligatoria esta columna de entrada:

- `PrestacioEstatCodi` → Define el grano y la clave natural de la dimensión.

## Restricción explícita

Las demás columnas que puedan estar presentes en la fuente no son requeridas para la definición actual de `DimEstadoPrestacion`.

En particular:

- Cualquier otro atributo operativo o descriptivo del estado puede estar presente pero no es columna requerida para construir la dimensión en su versión vigente.

# 3. Reglas de calidad acordadas

- La construcción de `DimEstadoPrestacion` debe lanzar error si `PrestacioEstatCodi` es nulo.
- La construcción de `DimEstadoPrestacion` debe lanzar error si `PrestacioEstatCodi` viene vacío.
- La construcción de `DimEstadoPrestacion` debe lanzar error si existe más de una fila para el mismo `PrestacioEstatCodi`.
- La construcción de `DimEstadoPrestacion` debe lanzar error si falta la columna mínima obligatoria requerida para construir la dimensión.

# 4. Observaciones técnicas

- `DimEstadoPrestacion` es una dimensión compartida y conformada.
- En esta primera versión conserva únicamente la clave natural disponible en el origen.
- Cualquier enriquecimiento posterior de `DimEstadoPrestacion` deberá mantener estable `PrestacioEstatCodi` como clave natural compartida.
- La definición actual no exige atributos descriptivos adicionales del estado para construir la dimensión.

# 5. Estado de cierre

<<Ficha en revisión>>