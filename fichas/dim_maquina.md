# 1. Definición actual

## Grano

Una fila por `MaquinaPrestacioCodi`.

## Clave natural

`MaquinaPrestacioCodi`

## Clave sustituta

`MaquinaKey`

## Atributos mínimos

- `MaquinaKey`
- `MaquinaPrestacioCodi`
- `MaquinaDescripcio`

## Semántica de atributos

- `MaquinaPrestacioCodi`: identificador natural de la máquina o recurso técnico de prestación.
- `MaquinaDescripcio`: descripción operativa de la máquina o recurso técnico.
- `MaquinaKey`: clave técnica de la dimensión para relacionar con tablas de hechos.

# 2. Columnas requeridas para construir la dimensión

## Columnas mínimas obligatorias

Para construir `DimMaquina` en su definición actual son obligatorias estas columnas de entrada:

- `MaquinaPrestacioCodi` → Define el grano y la clave natural de la dimensión.
- `MaquinaDescripcio` → Es un atributo mínimo de la dimensión.

## Restricción explícita

Las demás columnas que puedan estar presentes en la fuente no son requeridas para la definición actual de `DimMaquina`.

En particular:

- `MaquinaPrestacioDesc` puede estar presente pero no es columna requerida para construir la dimensión en su versión vigente.
- Cualquier otro atributo operativo adicional puede estar presente pero no es columna requerida para construir la dimensión en su versión vigente.

# 3. Reglas de calidad acordadas

- La construcción de `DimMaquina` debe lanzar error si `MaquinaPrestacioCodi` es nulo.
- La construcción de `DimMaquina` debe lanzar error si `MaquinaDescripcio` es nula.
- La construcción de `DimMaquina` debe lanzar error si `MaquinaPrestacioCodi` viene vacío.
- La construcción de `DimMaquina` debe lanzar error si `MaquinaDescripcio` viene vacía.
- La construcción de `DimMaquina` debe lanzar error si un mismo `MaquinaPrestacioCodi` aparece asociado a más de una `MaquinaDescripcio`.
- La construcción de `DimMaquina` debe lanzar error si existe más de una fila para el mismo `MaquinaPrestacioCodi`.
- La construcción de `DimMaquina` debe lanzar error si falta cualquiera de las dos columnas mínimas obligatorias requeridas para construir la dimensión.

# 4. Observaciones técnicas

- `DimMaquina` es una dimensión compartida y conformada.
- No todos los hechos deberán usar `DimMaquina`, pero los hechos que la necesiten deben colgar de esta misma dimensión compartida.
- `MaquinaPrestacioDesc` no forma parte de la definición actual de `DimMaquina` como atributo mínimo y no debe tratarse como columna requerida de construcción.
- Si más adelante se decide incorporar otros atributos de máquina o recurso técnico, deberá hacerse mediante una regla explícita compatible con el grano definido y sin convertir columnas auxiliares en requisitos implícitos.

# 5. Estado de cierre

<<Ficha en revisión>>