# 1. Definición actual

## Grano

Una fila por `PacientNHC`.

## Clave natural

`PacientNHC`

## Clave sustituta

`PacienteKey`

## Atributos mínimos

- `PacienteKey`
- `PacientNHC`

## Semántica de atributos

- `PacientNHC`: identificador natural del paciente disponible en el origen.
- `PacienteKey`: clave técnica de la dimensión para relacionar con tablas de hechos.

# 2. Columnas requeridas para construir la dimensión

## Columnas mínimas obligatorias

Para construir `DimPaciente` en su definición actual es obligatoria esta columna de entrada:

- `PacientNHC` → Define el grano y la clave natural de la dimensión.

## Restricción explícita

Las demás columnas que puedan estar presentes en la fuente no son requeridas para la definición actual de `DimPaciente`.

En particular:

- Cualquier otro atributo operativo o descriptivo del paciente puede estar presente pero no es columna requerida para construir la dimensión en su versión vigente.

# 3. Reglas de calidad acordadas

- La construcción de `DimPaciente` debe lanzar error si `PacientNHC` es nulo.
- La construcción de `DimPaciente` debe lanzar error si `PacientNHC` viene vacío.
- La construcción de `DimPaciente` debe lanzar error si falta la columna mínima obligatoria requerida para construir la dimensión.

# 4. Observaciones técnicas

- `DimPaciente` es una dimensión compartida y conformada.
- En esta primera versión conserva únicamente la clave natural disponible en el origen.
- Cualquier enriquecimiento posterior de `DimPaciente` deberá mantener estable `PacientNHC` como clave natural compartida.
- La definición actual no exige atributos descriptivos adicionales del paciente para construir la dimensión.

# 5. Estado de cierre

<<Ficha en revisión>>