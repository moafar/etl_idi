# 1. Definición actual

## Grano

Una fila por `UPSolicitantCorregida`.

## Clave natural

`UPSolicitantCorregida`

## Clave sustituta

`SolicitantKey`

## Atributos mínimos

- `SolicitantKey`
- `UPSolicitantCorregida`
- `UPSolicitantEntitatCorregida`
- `ResumSolicitant`

## Semántica de atributos

- `UPSolicitantCorregida`: unidad solicitante conformada que actúa como identificador natural de la dimensión.
- `UPSolicitantEntitatCorregida`: entidad agregadora estable asociada a `UPSolicitantCorregida`.
- `ResumSolicitant`: clasificación resumida derivada a nivel de `UPSolicitantCorregida`, calculada mediante reglas explícitas sobre `UPSolicitantEntitatCorregida` y el texto normalizado de `UPSolicitantCorregida`.
- `SolicitantKey`: clave técnica de la dimensión para relacionar con tablas de hechos.

# 2. Columnas requeridas para construir la dimensión

## Columnas mínimas obligatorias

Para construir `DimSolicitant` en su definición actual son obligatorias estas columnas de entrada:

- `UPSolicitantCorregida` → Define el grano y la clave natural de la dimensión.
- `UPSolicitantEntitatCorregida` → Es un atributo mínimo de la dimensión y además forma parte de la lógica de derivación de `ResumSolicitant`.

## Restricción explícita

Las demás columnas que puedan estar presentes en la fuente no son requeridas para la definición actual de `DimSolicitant`.

En particular:

- `UtSolicitantDesc` puede estar presente pero no es columna requerida para construir la dimensión en su versión vigente.

# 3. Reglas de derivación de `ResumSolicitant`

`ResumSolicitant` es un atributo derivado y estable a nivel de `UPSolicitantCorregida`.

Su cálculo debe realizarse a partir de:

- `UPSolicitantEntitatCorregida`
- `UPSolicitantCorregida` normalizada a minúsculas

La derivación debe seguir estas reglas:

| Condición | Resultado |
| --- | --- |
| `UPSolicitantEntitatCorregida` = `Institut Català de la Salut` y `UPSolicitantCorregida` contiene `hospital` y no contiene `hospitalet` | **[ResumSolicitant]** = `ICS - Hospital` |
| `UPSolicitantEntitatCorregida` = `Institut Català de la Salut` y (no contiene `hospital` o contiene `hospitalet`) | **[ResumSolicitant]** = `ICS - Atenció Primària` |
| `UPSolicitantEntitatCorregida` = `Institut Català d'Oncologia` | **[ResumSolicitant]** = `ICO` |
| `UPSolicitantEntitatCorregida` = `Institut d'Assistència Sanitària` y `UPSolicitantCorregida` = `hospital santa caterina` | **[ResumSolicitant]** = `IAS - Hospital` |
| `UPSolicitantEntitatCorregida` = `Institut d'Assistència Sanitària` y `UPSolicitantCorregida` contiene `csm` | **[ResumSolicitant]** = `IAS - Salut Mental` |
| `UPSolicitantEntitatCorregida` = `Institut d'Assistència Sanitària` y `UPSolicitantCorregida` contiene `marti i julià` | **[ResumSolicitant]** = `IAS - Salut Mental` |
| `UPSolicitantEntitatCorregida` = `Institut d'Assistència Sanitària` y `UPSolicitantCorregida` contiene `martí i julia` | **[ResumSolicitant]** = `IAS - Salut Mental` |
| `UPSolicitantEntitatCorregida` = `Institut d'Assistència Sanitària` y `UPSolicitantCorregida` contiene `marti i julia` | **[ResumSolicitant]** = `IAS - Salut Mental` |
| `UPSolicitantEntitatCorregida` = `Institut d'Assistència Sanitària` y `UPSolicitantCorregida` contiene `martí i julià` | **[ResumSolicitant]** = `IAS - Salut Mental` |
| `UPSolicitantEntitatCorregida` = `Institut d'Assistència Sanitària` | **[ResumSolicitant]** = `IAS - Atenció Primària` |
| `UPSolicitantEntitatCorregida` = `Fundació Lliga per a la investigació i prevenció del càncer` | **[ResumSolicitant]** = `Programa de Cribatge` |
| Cualquier otro caso | **[ResumSolicitant]** = `Altres` |

# 4. Fórmula de cálculo actualmente usada en Power BI

```jsx
Table.AddColumn(
    Typed,
    "Resum Sol·licitant",
    each
        let
            entitat = [#"UP Sol·licitant Entitat Corregida"],
            up = Text.Lower([#"UP Sol·licitant Corregida"])
        in
            if entitat = "Institut Català de la Salut"
                and Text.Contains(up, "hospital")
                and not Text.Contains(up, "hospitalet")
            then "ICS - Hospital"

            else if entitat = "Institut Català de la Salut"
                and (
                    not Text.Contains(up, "hospital")
                    or Text.Contains(up, "hospitalet")
                )
            then "ICS - Atenció Primària"

            else if entitat = "Institut Català d'Oncologia"
            then "ICO"

            else if entitat = "Institut d'Assistència Sanitària"
                and up = "hospital santa caterina"
            then "IAS - Hospital"

            else if entitat = "Institut d'Assistència Sanitària"
                and (
                    Text.Contains(up, "csm")
                    or Text.Contains(up, "marti i julià")
                    or Text.Contains(up, "martí i julia")
                    or Text.Contains(up, "marti i julia")
                    or Text.Contains(up, "martí i julià")
                )
            then "IAS - Salut Mental"

            else if entitat = "Institut d'Assistència Sanitària"
            then "IAS - Atenció Primària"

            else if entitat = "Fundació Lliga per a la investigació i prevenció del càncer"
            then "Programa de Cribatge"

            else "Altres",
    type text
)
```

# 5. Reglas de calidad acordadas

- La construcción de `DimSolicitant` debe lanzar error si `UPSolicitantCorregida` es nula.
- La construcción de `DimSolicitant` debe lanzar error si `UPSolicitantCorregida` viene vacía.
- La construcción de `DimSolicitant` debe lanzar error si `UPSolicitantEntitatCorregida` es nula.
- La construcción de `DimSolicitant` debe lanzar error si `UPSolicitantEntitatCorregida` viene vacía.
- La construcción de `DimSolicitant` debe lanzar error si `ResumSolicitant` es nulo.
- La construcción de `DimSolicitant` debe lanzar error si `ResumSolicitant` viene vacío.
- La construcción de `DimSolicitant` debe lanzar error si una misma `UPSolicitantCorregida` aparece asociada a más de una `UPSolicitantEntitatCorregida`.
- La construcción de `DimSolicitant` debe lanzar error si una misma `UPSolicitantCorregida` aparece asociada a más de un `ResumSolicitant`.
- La construcción de `DimSolicitant` debe lanzar error si existe más de una fila para la misma `UPSolicitantCorregida`.
- La construcción de `DimSolicitant` debe lanzar error si falta cualquiera de las dos columnas mínimas obligatorias requeridas para construir la dimensión y calcular `ResumSolicitant`.

# 6. Observaciones técnicas

`DimSolicitant` es una dimensión compartida y conformada.

`ResumSolicitant` no se deriva únicamente desde `UPSolicitantEntitatCorregida`, sino desde la combinación de:

- `UPSolicitantEntitatCorregida`
- `UPSolicitantCorregida` normalizada

`UtSolicitantDesc` no forma parte de la definición actual de `DimSolicitant` como atributo estable simple y no debe tratarse como columna requerida de construcción.

`UpSolicitantTipus` no forma parte de la definición actual de `DimSolicitant`.

Si más adelante se decide incorporar otros atributos de solicitante, deberá hacerse mediante una regla explícita compatible con el grano definido y sin convertir columnas auxiliares en requisitos implícitos.

# 7. Estado de cierre

<<Ficha en revisión>>