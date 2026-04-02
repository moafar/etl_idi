# 1. Definición actual

## Grano

Una fila por `CentroTerritorial`.

## Clave natural

`CentroTerritorial`

## Clave sustituta

`CentroKey`

## Atributos mínimos

- `CentroKey`
- `CentroTerritorial`

## Semántica de atributos

- `CentroTerritorial`: centro territorial conformado de la institución usado como eje analítico compartido entre hechos.
- `CentroKey`: clave técnica de la dimensión para relacionar con tablas de hechos.

# 2. Catálogo válido de valores

- `IDI Barcelona`
- `IDI Girona`
- `IDI Lleida`
- `IDI Metropolitana Nord`
- `IDI Metropolitana Sud`
- `IDI Tarragona`
- `IDI Terres de l'Ebre`
- `IDI Vall d'Hebron`

# 3. Columnas requeridas para construir la dimensión

## Columnas mínimas obligatorias por origen

Para construir `DimCentro` en su definición actual son obligatorias estas columnas de entrada, según el origen:

## Demanda

- `Centre Codi` → Es la columna mínima obligatoria para conformar `CentroTerritorial` mediante mapeo explícito.

## Actividad

- `Direcció Clínica` → Es la columna mínima obligatoria para conformar `CentroTerritorial` directamente desde el valor informado en origen.

## Restricción explícita

Las demás columnas que puedan estar presentes en la fuente no son requeridas para la definición actual de `DimCentro`.

En particular:

- En `DEMANDA`, `CentreSapCodiHospital` puede estar presente pero no es columna requerida para construir la dimensión en su versión vigente.
- En `DEMANDA`, `InstitucioCorregida` puede estar presente pero no es columna requerida para construir la dimensión en su versión vigente.
- En `ACTIVIDAD`, cualquier otra columna operativa adicional puede estar presente pero no es columna requerida para construir la dimensión en su versión vigente.

# 4. Reglas de calidad acordadas

- La construcción de `DimCentro` debe lanzar error si `CentroTerritorial` es nulo.
- La construcción de `DimCentro` debe lanzar error si `CentroTerritorial` viene vacío.
- La construcción de `DimCentro` debe lanzar error si `CentroTerritorial` toma un valor fuera del catálogo válido.
- La construcción de `DimCentro` debe lanzar error si existe más de una fila para el mismo `CentroTerritorial`.
- La construcción de `DimCentro` debe lanzar error si falta la columna mínima obligatoria requerida según el origen para conformar la dimensión.

# 5. Reglas de conformación desde orígenes

## Demanda

| Condición | Resultado |
| --- | --- |
| `Centre Codi` = `AE BCN` | **[CentroTerritorial]** = `IDI Barcelona` |
| `Centre Codi` = `AR` | **[CentroTerritorial]** = `IDI Lleida` |
| `Centre Codi` = `BE` | **[CentroTerritorial]** = `IDI Metropolitana Sud` |
| `Centre Codi` = `DT` | **[CentroTerritorial]** = `IDI Girona` |
| `Centre Codi` = `GT` | **[CentroTerritorial]** = `IDI Metropolitana Nord` |
| `Centre Codi` = `JX` | **[CentroTerritorial]** = `IDI Tarragona` |
| `Centre Codi` = `MA` | **[CentroTerritorial]** = `IDI Barcelona` |
| `Centre Codi` = `VC` | **[CentroTerritorial]** = `IDI Terres de l'Ebre` |
| `Centre Codi` = `VH` | **[CentroTerritorial]** = `IDI Vall d'Hebron` |
| Cualquier otro caso | **[CentroTerritorial]** = error explícito |

## Actividad

| Condición | Resultado |
| --- | --- |
| `Direcció Clínica` = `IDI Barcelona` | **[CentroTerritorial]** = `IDI Barcelona` |
| `Direcció Clínica` = `IDI Girona` | **[CentroTerritorial]** = `IDI Girona` |
| `Direcció Clínica` = `IDI Lleida` | **[CentroTerritorial]** = `IDI Lleida` |
| `Direcció Clínica` = `IDI Metropolitana Nord` | **[CentroTerritorial]** = `IDI Metropolitana Nord` |
| `Direcció Clínica` = `IDI Metropolitana Sud` | **[CentroTerritorial]** = `IDI Metropolitana Sud` |
| `Direcció Clínica` = `IDI Tarragona` | **[CentroTerritorial]** = `IDI Tarragona` |
| `Direcció Clínica` = `IDI Terres de l'Ebre` | **[CentroTerritorial]** = `IDI Terres de l'Ebre` |
| `Direcció Clínica` = `IDI Vall d'Hebron` | **[CentroTerritorial]** = `IDI Vall d'Hebron` |
| Cualquier otro caso | **[CentroTerritorial]** = error explícito |

# 6. Observaciones técnicas

`DimCentro` es una dimensión compartida y conformada.

Los identificadores operativos de origen no constituyen el grano analítico final de la dimensión.

En `DEMANDA`, el centro territorial se obtiene mediante mapeo explícito desde `Centre Codi`.

En `ACTIVIDAD`, el centro territorial se obtiene directamente desde `Direcció Clínica`.

La dimensión final no requiere conservar en su esquema los identificadores operativos del origen usados para la conformación.

La misma dimensión debe ser reutilizable por múltiples tablas de hechos aunque los orígenes lleguen con estructuras distintas.

# 7. Estado de cierre

<<Ficha en revisión>>