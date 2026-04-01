# %% [markdown]
# # 1 Prelim

# %%
# [P01-1]
"""Define imports y constantes base para la lectura del archivo fuente."""

from pathlib import Path

import pandas as pd

INPUT_FILE = Path("/mnt/c/data/etl_idi/input/demanda_detallada.xlsx")
SHEET_NAME = "Demanda"

assert INPUT_FILE.exists(), f"No existe el archivo fuente: {INPUT_FILE}"

# %% [markdown]
# # 2 Carga

# %%
# [P02-1]
"""Lee la hoja fuente usando la fila real de cabecera y elimina la primera columna vacía."""

df_base = pd.read_excel(
    INPUT_FILE,
    sheet_name=SHEET_NAME,
    header=1,
)

# Elimina la columna vacía inicial, si existe.
if "Unnamed: 0" in df_base.columns:
    df_base = df_base.drop(columns=["Unnamed: 0"])

assert isinstance(df_base, pd.DataFrame), "La lectura no devolvió un DataFrame."
assert df_base.shape[0] > 0, "El DataFrame leído está vacío."
assert df_base.shape[1] > 0, "El DataFrame leído no tiene columnas."
assert "Unnamed: 0" not in df_base.columns, "La columna vacía inicial no fue eliminada."

# %%
# [A02-1]
"""Inspecciona los nombres reales de columnas después de la lectura corregida."""

assert "df_base" in globals(), "No existe 'df_base'. Ejecuta antes la celda [P02-1]."

# Muestra el tamaño actual del DataFrame base.
print(f"Filas: {df_base.shape[0]}")
print(f"Columnas: {df_base.shape[1]}")
print()

# Enumera los nombres reales de columnas en el orden en que quedaron cargados.
print("Columnas:")
for i, col in enumerate(df_base.columns, start=1):
    print(f"{i:02d}. {repr(col)}")

# %% [markdown]
# # 3 df_work (técnico)

# %%
# [P03-1]
"""Crea df_work con las columnas fuente requeridas y nombres técnicos normalizados."""

# Define el mapeo explícito entre nombres del XLSX y nombres técnicos del proceso.
SOURCE_TO_TECHNICAL = {
    "Any prestació (YYYY)": "AnyPrestacio",
    "Mes prestació (MM)": "MesPrestacio",
    "Número de prestacions": "NumeroPrestacions",
    "Centre SAP codi (Hospital)": "CentreSapCodiHospital",
    "Centre Codi": "CentreCodi",
    "Institució": "Institucio",
    "Institució corregida": "InstitucioCorregida",
    "Màquina de la prestació codi": "MaquinaPrestacioCodi",
    "Màquina de la prestació desc": "MaquinaPrestacioDesc",
    "Màquina Descripció": "MaquinaDescripcio",
    "Prestació descripció": "PrestacioDescripcio",
    "Prestació nivell 9 codi": "PrestacioNivell9Codi",
    "Prestació nivell 9 desc": "PrestacioNivell9Desc",
    "Nivell 1 desc": "Nivell1Desc",
    "UP sol·licitant desc": "UpSolicitantDesc",
    "UP sol·licitant entitat proveïdora desc": "UpSolicitantEntitatProveidoraDesc",
    "UP Sol·licitant Corregida": "UpSolicitantCorregida",
    "UP Sol·licitant Entitat Corregida": "UpSolicitantEntitatCorregida",
    "UT sol·licitant desc": "UtSolicitantDesc",
    "Prestació estat codi": "PrestacioEstatCodi",
}

# Valida que todas las columnas requeridas existen en la fuente.
missing_source_columns = [
    source_col
    for source_col in SOURCE_TO_TECHNICAL
    if source_col not in df_base.columns
]

assert not missing_source_columns, (
    "Faltan columnas requeridas en df_base: "
    f"{missing_source_columns}"
)

# Selecciona únicamente las columnas requeridas en el orden definido.
df_work = df_base.loc[:, list(SOURCE_TO_TECHNICAL.keys())].copy()

# Renombra las columnas a nombres técnicos consistentes.
df_work = df_work.rename(columns=SOURCE_TO_TECHNICAL)

# Valida que el número de columnas es el esperado tras el renombrado.
assert df_work.shape[1] == len(SOURCE_TO_TECHNICAL), (
    "El número de columnas de df_work no coincide con el mapeo definido."
)

# Valida que los nombres técnicos finales son exactamente los esperados.
assert list(df_work.columns) == list(SOURCE_TO_TECHNICAL.values()), (
    "Los nombres técnicos finales de df_work no coinciden con lo definido."
)

# %% [markdown]
# # 4 dim_fecha

# %%
# [P04-1]
"""Deriva en df_work las columnas temporales base para la futura DimFecha."""

# Valida que existen las columnas fuente necesarias para derivar la fecha analítica.
required_columns = ["AnyPrestacio", "MesPrestacio"]
missing_required_columns = [
    col for col in required_columns
    if col not in df_work.columns
]

assert not missing_required_columns, (
    "Faltan columnas requeridas para derivar la fecha analítica en df_work: "
    f"{missing_required_columns}"
)

# Convierte año y mes a enteros de forma estricta.
df_work["Anio"] = pd.to_numeric(df_work["AnyPrestacio"], errors="raise").astype("int64")
df_work["Mes"] = pd.to_numeric(df_work["MesPrestacio"], errors="raise").astype("int64")

# Valida nulos prohibidos tras la conversión.
assert df_work["Anio"].notna().all(), "Hay valores nulos en 'Anio' tras derivarlo desde 'AnyPrestacio'."
assert df_work["Mes"].notna().all(), "Hay valores nulos en 'Mes' tras derivarlo desde 'MesPrestacio'."

# Valida rango permitido de mes.
invalid_months = sorted(df_work.loc[~df_work["Mes"].between(1, 12), "Mes"].unique().tolist())
assert not invalid_months, (
    "Se encontraron valores de 'Mes' fuera del rango 1..12: "
    f"{invalid_months}"
)

# Construye la clave natural mensual en formato YYYYMM.
df_work["AnioMes"] = (
    df_work["Anio"].astype(str)
    + df_work["Mes"].astype(str).str.zfill(2)
)

# Valida que AnioMes tiene exactamente 6 caracteres.
invalid_aniomes = df_work.loc[df_work["AnioMes"].str.len() != 6, "AnioMes"].unique().tolist()
assert not invalid_aniomes, (
    "Se encontraron valores inválidos en 'AnioMes' con longitud distinta de 6: "
    f"{invalid_aniomes}"
)

# %%
# [P04-2]
"""Construye dim_fecha desde df_work con clave natural mensual y clave sustituta."""

# Valida que existen las columnas requeridas para construir la dimensión.
required_columns = ["AnioMes", "Anio", "Mes"]
missing_required_columns = [
    col for col in required_columns
    if col not in df_work.columns
]

assert not missing_required_columns, (
    "Faltan columnas requeridas para construir dim_fecha: "
    f"{missing_required_columns}"
)

# Valida nulos prohibidos en las columnas base de la dimensión.
assert df_work["Anio"].notna().all(), "Hay valores nulos en 'Anio' al construir dim_fecha."
assert df_work["Mes"].notna().all(), "Hay valores nulos en 'Mes' al construir dim_fecha."
assert df_work["AnioMes"].notna().all(), "Hay valores nulos en 'AnioMes' al construir dim_fecha."

# Valida que Mes siga dentro del rango permitido.
invalid_months = sorted(df_work.loc[~df_work["Mes"].between(1, 12), "Mes"].unique().tolist())
assert not invalid_months, (
    "Se encontraron valores de 'Mes' fuera del rango 1..12 al construir dim_fecha: "
    f"{invalid_months}"
)

# Valida que AnioMes coincide exactamente con la composición Anio + Mes en formato YYYYMM.
anio_mes_expected = (
    df_work["Anio"].astype(str)
    + df_work["Mes"].astype(str).str.zfill(2)
)

invalid_aniomes_rows = df_work.loc[df_work["AnioMes"] != anio_mes_expected, ["Anio", "Mes", "AnioMes"]]
assert invalid_aniomes_rows.empty, (
    "Hay filas donde 'AnioMes' no coincide con la composición 'Anio' + 'Mes' en formato YYYYMM."
)

# Construye la dimensión con una fila por clave natural.
dim_fecha = (
    df_work.loc[:, ["AnioMes", "Anio", "Mes"]]
    .drop_duplicates()
    .sort_values(["Anio", "Mes"], kind="stable")
    .reset_index(drop=True)
)

# Valida unicidad de la clave natural en la dimensión construida.
duplicated_aniomes = dim_fecha.loc[dim_fecha["AnioMes"].duplicated(), "AnioMes"].tolist()
assert not duplicated_aniomes, (
    "Se detectaron valores duplicados de 'AnioMes' en dim_fecha: "
    f"{duplicated_aniomes}"
)

# Genera la clave sustituta secuencial de la dimensión.
dim_fecha.insert(0, "FechaKey", range(1, len(dim_fecha) + 1))

# Valida el esquema final esperado.
expected_columns = ["FechaKey", "AnioMes", "Anio", "Mes"]
assert list(dim_fecha.columns) == expected_columns, (
    "El esquema final de dim_fecha no coincide con el esperado."
)

# %%
# [A04-2]
"""Audita la estructura y el contenido básico de dim_fecha."""

assert "dim_fecha" in globals(), "No existe 'dim_fecha'. Ejecuta antes la celda [P04-2]."

# Muestra el tamaño y el esquema de la dimensión construida.
print(f"Filas: {dim_fecha.shape[0]}")
print(f"Columnas: {dim_fecha.shape[1]}")
print()
print("Columnas:")
for i, col in enumerate(dim_fecha.columns, start=1):
    print(f"{i:02d}. {col}")

print()
print("Primeras filas de dim_fecha:")
print(dim_fecha.head(12))

# Muestra la cardinalidad de la clave natural para revisión rápida.
print()
print(f"Valores únicos de AnioMes: {dim_fecha['AnioMes'].nunique()}")
print(f"Valores únicos de FechaKey: {dim_fecha['FechaKey'].nunique()}")

# %% [markdown]
# # 5 dim_centro

# %%
# [P05-1]
"""Construye dim_centro desde df_work con clave natural de hospital y atributo de grupo conformado."""

# Valida que existen las columnas requeridas para construir la dimensión.
required_columns = ["CentreSapCodiHospital", "InstitucioCorregida"]
missing_required_columns = [
    col for col in required_columns
    if col not in df_work.columns
]

assert not missing_required_columns, (
    "Faltan columnas requeridas para construir dim_centro: "
    f"{missing_required_columns}"
)

# Valida nulos prohibidos en la clave natural y en el atributo conformado.
assert df_work["CentreSapCodiHospital"].notna().all(), (
    "Hay valores nulos en 'CentreSapCodiHospital' al construir dim_centro."
)
assert df_work["InstitucioCorregida"].notna().all(), (
    "Hay valores nulos en 'InstitucioCorregida' al construir dim_centro."
)

# Valida que no existan cadenas vacías en la clave natural ni en el atributo conformado.
assert (df_work["CentreSapCodiHospital"].astype(str).str.strip() != "").all(), (
    "Hay valores vacíos en 'CentreSapCodiHospital' al construir dim_centro."
)
assert (df_work["InstitucioCorregida"].astype(str).str.strip() != "").all(), (
    "Hay valores vacíos en 'InstitucioCorregida' al construir dim_centro."
)

# Valida consistencia semántica: un hospital no puede pertenecer a más de una institución corregida.
hospital_to_institucio_counts = (
    df_work.loc[:, ["CentreSapCodiHospital", "InstitucioCorregida"]]
    .drop_duplicates()
    .groupby("CentreSapCodiHospital")["InstitucioCorregida"]
    .nunique()
)

inconsistent_hospitals = hospital_to_institucio_counts.loc[hospital_to_institucio_counts > 1]
assert inconsistent_hospitals.empty, (
    "Hay hospitales que mapean a más de una 'InstitucioCorregida': "
    f"{inconsistent_hospitals.to_dict()}"
)

# Construye la dimensión con una fila por hospital.
dim_centro = (
    df_work.loc[:, ["CentreSapCodiHospital", "InstitucioCorregida"]]
    .drop_duplicates()
    .sort_values(["InstitucioCorregida", "CentreSapCodiHospital"], kind="stable")
    .reset_index(drop=True)
)

# Genera la clave sustituta secuencial.
dim_centro.insert(0, "CentroKey", range(1, len(dim_centro) + 1))

# Valida unicidad de la clave natural en la dimensión final.
duplicated_hospitals = dim_centro.loc[
    dim_centro["CentreSapCodiHospital"].duplicated(),
    "CentreSapCodiHospital"
].tolist()

assert not duplicated_hospitals, (
    "Se detectaron hospitales duplicados en dim_centro: "
    f"{duplicated_hospitals}"
)

# Valida el esquema final esperado.
expected_columns = ["CentroKey", "CentreSapCodiHospital", "InstitucioCorregida"]
assert list(dim_centro.columns) == expected_columns, (
    "El esquema final de dim_centro no coincide con el esperado."
)

# %%
# [A05-1]
"""Audita la estructura y el contenido básico de dim_centro."""

assert "dim_centro" in globals(), "No existe 'dim_centro'. Ejecuta antes la celda [P05-1]."

# Muestra el tamaño actual de la dimensión.
print(f"Filas: {dim_centro.shape[0]}")
print(f"Columnas: {dim_centro.shape[1]}")
print()

# Enumera las columnas finales de la dimensión.
print("Columnas:")
for i, col in enumerate(dim_centro.columns, start=1):
    print(f"{i:02d}. {col}")

print()

# Muestra una muestra de filas para revisión rápida.
print("Primeras filas de dim_centro:")
print(dim_centro.head(20))

print()

# Muestra cardinalidad básica de la clave sustituta y la clave natural.
print(f"Valores únicos de CentroKey: {dim_centro['CentroKey'].nunique()}")
print(f"Valores únicos de CentreSapCodiHospital: {dim_centro['CentreSapCodiHospital'].nunique()}")
print(f"Valores únicos de InstitucioCorregida: {dim_centro['InstitucioCorregida'].nunique()}")

# %% [markdown]
# # 6 dim_prestacion

# %%
# [P06-1]
"""Construye dim_prestacion desde df_work con clave natural basada en PrestacioNivell9Desc."""

# Valida que existen las columnas requeridas para construir la dimensión.
required_columns = [
    "PrestacioDescripcio",
    "PrestacioNivell9Desc",
    "Nivell1Desc",
]
missing_required_columns = [
    col for col in required_columns
    if col not in df_work.columns
]

assert not missing_required_columns, (
    "Faltan columnas requeridas para construir dim_prestacion: "
    f"{missing_required_columns}"
)

# Valida nulos prohibidos en los atributos obligatorios.
assert df_work["PrestacioDescripcio"].notna().all(), (
    "Hay valores nulos en 'PrestacioDescripcio' al construir dim_prestacion."
)
assert df_work["PrestacioNivell9Desc"].notna().all(), (
    "Hay valores nulos en 'PrestacioNivell9Desc' al construir dim_prestacion."
)

# Valida que los atributos obligatorios no vengan vacíos.
assert (df_work["PrestacioDescripcio"].astype(str).str.strip() != "").all(), (
    "Hay valores vacíos en 'PrestacioDescripcio' al construir dim_prestacion."
)
assert (df_work["PrestacioNivell9Desc"].astype(str).str.strip() != "").all(), (
    "Hay valores vacíos en 'PrestacioNivell9Desc' al construir dim_prestacion."
)

# Prepara la fuente de la dimensión con los atributos acordados.
df_prestacion_source = df_work.loc[
    :,
    [
        "PrestacioDescripcio",
        "PrestacioNivell9Desc",
        "Nivell1Desc",
    ],
].copy()

# Renombra el atributo histórico al nombre técnico acordado en la dimensión.
df_prestacion_source = df_prestacion_source.rename(
    columns={"Nivell1Desc": "PrestacioNivell1Desc"}
)

# Valida consistencia semántica:
# una misma PrestacioNivell9Desc no puede mapear a más de una combinación
# de PrestacioDescripcio y PrestacioNivell1Desc.
prestacion_attribute_counts = (
    df_prestacion_source
    .drop_duplicates()
    .groupby("PrestacioNivell9Desc")[
        ["PrestacioDescripcio", "PrestacioNivell1Desc"]
    ]
    .nunique(dropna=False)
)

inconsistent_prestaciones = prestacion_attribute_counts.loc[
    (prestacion_attribute_counts["PrestacioDescripcio"] > 1)
    | (prestacion_attribute_counts["PrestacioNivell1Desc"] > 1)
]

assert inconsistent_prestaciones.empty, (
    "Hay valores de 'PrestacioNivell9Desc' asociados a más de una combinación de "
    "'PrestacioDescripcio' y 'PrestacioNivell1Desc' en dim_prestacion."
)

# Construye la dimensión con una fila por clave natural.
dim_prestacion = (
    df_prestacion_source
    .drop_duplicates()
    .sort_values(
        ["PrestacioDescripcio", "PrestacioNivell9Desc"],
        kind="stable",
    )
    .reset_index(drop=True)
)

# Genera la clave sustituta secuencial.
dim_prestacion.insert(0, "PrestacionKey", range(1, len(dim_prestacion) + 1))

# Valida unicidad de la clave natural en la dimensión final.
duplicated_prestaciones = dim_prestacion.loc[
    dim_prestacion["PrestacioNivell9Desc"].duplicated(),
    "PrestacioNivell9Desc",
].tolist()

assert not duplicated_prestaciones, (
    "Se detectaron claves naturales duplicadas en dim_prestacion: "
    f"{duplicated_prestaciones}"
)

# Valida el esquema final esperado.
expected_columns = [
    "PrestacionKey",
    "PrestacioDescripcio",
    "PrestacioNivell9Desc",
    "PrestacioNivell1Desc",
]
assert list(dim_prestacion.columns) == expected_columns, (
    "El esquema final de dim_prestacion no coincide con el esperado."
)

# %%
# [A06-1]
"""Audita la estructura y el contenido básico de dim_prestacion."""

assert "dim_prestacion" in globals(), (
    "No existe 'dim_prestacion'. Ejecuta antes la celda [P06-1]."
)

# Muestra el tamaño actual de la dimensión.
print(f"Filas: {dim_prestacion.shape[0]}")
print(f"Columnas: {dim_prestacion.shape[1]}")
print()

# Enumera las columnas finales de la dimensión.
print("Columnas:")
for i, col in enumerate(dim_prestacion.columns, start=1):
    print(f"{i:02d}. {col}")

print()

# Muestra una muestra de filas para revisión rápida.
print("Primeras filas de dim_prestacion:")
print(dim_prestacion.head(20).to_string(index=False))

print()

# Muestra cardinalidad básica de la clave sustituta y la clave natural.
print(f"Valores únicos de PrestacionKey: {dim_prestacion['PrestacionKey'].nunique()}")
print(f"Valores únicos de PrestacioNivell9Desc: {dim_prestacion['PrestacioNivell9Desc'].nunique()}")
print(f"Valores únicos de PrestacioDescripcio: {dim_prestacion['PrestacioDescripcio'].nunique()}")
print(f"Valores únicos de PrestacioNivell1Desc: {dim_prestacion['PrestacioNivell1Desc'].nunique(dropna=False)}")

# %% [markdown]
# # 7 dim_solicitant

# %%
# [P07-1] notebooks/01_read_demanda_detallada.ipynb
"""Construye dim_solicitant con grano una fila por UpSolicitantCorregida y consolida UtSolicitantDesc de forma determinista."""

import pandas as pd

# Valida que exista el dataframe de trabajo.
assert "df_work" in globals(), "No existe 'df_work'. Ejecuta antes las celdas de construcción de df_work."

# Define las columnas técnicas requeridas para construir la dimensión.
required_columns = [
    "UpSolicitantCorregida",
    "UtSolicitantDesc",
    "UpSolicitantEntitatCorregida",
]

# Valida que todas las columnas requeridas existen en df_work.
missing_columns = [col for col in required_columns if col not in df_work.columns]
assert not missing_columns, (
    "Faltan columnas requeridas en df_work para construir dim_solicitant: "
    f"{missing_columns}"
)

# Selecciona únicamente las columnas necesarias.
df_solicitant_src = df_work.loc[:, required_columns].copy()

# Valida que la clave natural no tenga nulos.
assert df_solicitant_src["UpSolicitantCorregida"].notna().all(), (
    "Hay valores nulos en 'UpSolicitantCorregida' al construir dim_solicitant."
)

# Valida que el agrupador obligatorio no tenga nulos.
assert df_solicitant_src["UpSolicitantEntitatCorregida"].notna().all(), (
    "Hay valores nulos en 'UpSolicitantEntitatCorregida' al construir dim_solicitant."
)

# Valida que una misma UP corregida no quede asociada a más de una entidad corregida.
entity_per_up = (
    df_solicitant_src
    .groupby("UpSolicitantCorregida", dropna=False)["UpSolicitantEntitatCorregida"]
    .nunique(dropna=False)
)

conflicting_up = entity_per_up[entity_per_up > 1]

assert conflicting_up.empty, (
    "Una misma 'UpSolicitantCorregida' aparece asociada a más de una "
    "'UpSolicitantEntitatCorregida'. Casos conflictivos: "
    f"{conflicting_up.index.tolist()[:10]}"
)

# Consolida los valores de UT de forma robusta ante nulos y tipos mixtos.
def consolidate_ut_values(series: pd.Series):
    """Devuelve un único valor canónico por UP a partir de UtSolicitantDesc."""
    
    normalized_values = []

    for value in series.tolist():
        # Trata NaN, None y equivalentes de pandas como ausentes.
        if pd.isna(value):
            continue

        # Convierte a texto de forma explícita para evitar mezcla de tipos.
        normalized_value = str(value).strip()

        # Descarta cadenas vacías.
        if normalized_value == "":
            continue

        normalized_values.append(normalized_value)

    # Elimina duplicados y ordena de forma estable y reproducible.
    distinct_values = sorted(set(normalized_values))

    # Si no queda ningún valor informado, devuelve nulo.
    if len(distinct_values) == 0:
        return None

    # Si solo queda un valor, devuelve ese valor.
    if len(distinct_values) == 1:
        return distinct_values[0]

    # Si hay varios valores, los concatena de forma determinista.
    return " | ".join(distinct_values)

# Agrupa por la clave natural y consolida los atributos según las reglas acordadas.
dim_solicitant = (
    df_solicitant_src
    .groupby("UpSolicitantCorregida", dropna=False, as_index=False)
    .agg({
        "UtSolicitantDesc": consolidate_ut_values,
        "UpSolicitantEntitatCorregida": "first",
    })
)

# Ordena la dimensión para garantizar estabilidad reproducible.
dim_solicitant = (
    dim_solicitant
    .sort_values(by=["UpSolicitantCorregida"], na_position="last")
    .reset_index(drop=True)
)

# Renombra las columnas al esquema final acordado.
dim_solicitant = dim_solicitant.rename(columns={
    "UpSolicitantCorregida": "UPSolicitantCorregida",
    "UtSolicitantDesc": "UTSolicitantDesc",
    "UpSolicitantEntitatCorregida": "UPSolicitantEntitatCorregida",
})

# Inserta la clave sustituta secuencial.
dim_solicitant.insert(0, "SolicitantKey", range(1, len(dim_solicitant) + 1))

# Valida la estructura final esperada.
expected_columns = [
    "SolicitantKey",
    "UPSolicitantCorregida",
    "UTSolicitantDesc",
    "UPSolicitantEntitatCorregida",
]

assert dim_solicitant.columns.tolist() == expected_columns, (
    "Las columnas finales de dim_solicitant no coinciden con lo esperado. "
    f"Esperadas: {expected_columns}. "
    f"Obtenidas: {dim_solicitant.columns.tolist()}"
)

# Valida unicidad de clave sustituta.
assert dim_solicitant["SolicitantKey"].is_unique, (
    "'SolicitantKey' no es única en dim_solicitant."
)

# Valida unicidad de la clave natural.
assert dim_solicitant["UPSolicitantCorregida"].is_unique, (
    "'UPSolicitantCorregida' no es única en dim_solicitant."
)

# Valida que el agrupador obligatorio siga informado tras la agregación.
assert dim_solicitant["UPSolicitantEntitatCorregida"].notna().all(), (
    "Hay valores nulos en 'UPSolicitantEntitatCorregida' tras la agregación de dim_solicitant."
)

# %%
# [A07-4] notebooks/01_read_demanda_detallada.ipynb
"""Audita la estructura y una muestra de dim_solicitant tras su construcción."""

# Valida que exista la dimensión construida.
assert "dim_solicitant" in globals(), (
    "No existe 'dim_solicitant'. Ejecuta antes la celda [P07-1]."
)

# Muestra dimensiones básicas.
print(f"Filas: {dim_solicitant.shape[0]}")
print(f"Columnas: {dim_solicitant.shape[1]}")

# Muestra nombres de columnas finales.
print("\nColumnas:")
print(dim_solicitant.columns.tolist())

# Muestra una muestra ordenada del resultado final.
display(dim_solicitant.head(20))

# %% [markdown]
# # 8 dim_estado_prestacion

# %%
# [P08-1] notebooks/01_read_demanda_detallada.ipynb
"""Construye dim_estado_prestacion desde df_work con validaciones estrictas y clave sustituta estable."""

# Valida que exista el dataframe de trabajo.
assert "df_work" in globals(), "No existe 'df_work'. Ejecuta antes las celdas de construcción de df_work."

# Define la columna técnica requerida para construir la dimensión.
required_columns = [
    "PrestacioEstatCodi",
]

# Valida que la columna requerida existe en df_work.
missing_columns = [col for col in required_columns if col not in df_work.columns]
assert not missing_columns, (
    "Faltan columnas requeridas en df_work para construir dim_estado_prestacion: "
    f"{missing_columns}"
)

# Selecciona únicamente la columna necesaria.
df_estado_src = df_work.loc[:, required_columns].copy()

# Valida que la clave natural no tenga nulos.
assert df_estado_src["PrestacioEstatCodi"].notna().all(), (
    "Hay valores nulos en 'PrestacioEstatCodi' al construir dim_estado_prestacion."
)

# Elimina duplicados para obtener una fila por estado de prestación.
dim_estado_prestacion = (
    df_estado_src
    .drop_duplicates()
    .sort_values(by=["PrestacioEstatCodi"], na_position="last")
    .reset_index(drop=True)
)

# Renombra la columna al nombre final acordado para la dimensión.
dim_estado_prestacion = dim_estado_prestacion.rename(columns={
    "PrestacioEstatCodi": "PrestacioEstatCodi"
})

# Inserta la clave sustituta secuencial.
dim_estado_prestacion.insert(0, "EstadoPrestacionKey", range(1, len(dim_estado_prestacion) + 1))

# Valida la estructura final esperada.
expected_columns = [
    "EstadoPrestacionKey",
    "PrestacioEstatCodi",
]

assert dim_estado_prestacion.columns.tolist() == expected_columns, (
    "Las columnas finales de dim_estado_prestacion no coinciden con lo esperado. "
    f"Esperadas: {expected_columns}. "
    f"Obtenidas: {dim_estado_prestacion.columns.tolist()}"
)

# Valida unicidad de clave sustituta.
assert dim_estado_prestacion["EstadoPrestacionKey"].is_unique, (
    "'EstadoPrestacionKey' no es única en dim_estado_prestacion."
)

# Valida unicidad de la clave natural.
assert dim_estado_prestacion["PrestacioEstatCodi"].is_unique, (
    "'PrestacioEstatCodi' no es única en dim_estado_prestacion."
)

# %%
# [A08-1] notebooks/01_read_demanda_detallada.ipynb
"""Audita la estructura y una muestra de dim_estado_prestacion tras su construcción."""

# Valida que exista la dimensión construida.
assert "dim_estado_prestacion" in globals(), (
    "No existe 'dim_estado_prestacion'. Ejecuta antes la celda [P08-1]."
)

# Muestra dimensiones básicas.
print(f"Filas: {dim_estado_prestacion.shape[0]}")
print(f"Columnas: {dim_estado_prestacion.shape[1]}")

# Muestra nombres de columnas finales.
print("\nColumnas:")
print(dim_estado_prestacion.columns.tolist())

# Muestra una muestra ordenada del resultado final.
display(dim_estado_prestacion.head(20))

# %% [markdown]
# # 9 Construcción de FactDemanda

# %%
# [A09-1] Auditoría previa 1: columnas disponibles en dimensiones
"""Audita las columnas disponibles en las dimensiones requeridas antes de construir fact_demanda."""

# Valida existencia de todas las dimensiones requeridas.
required_dimensions = [
    "dim_fecha",
    "dim_centro",
    "dim_prestacion",
    "dim_solicitant",
    "dim_estado_prestacion",
]

missing_dimensions = [name for name in required_dimensions if name not in globals()]
assert not missing_dimensions, (
    "Faltan dimensiones requeridas antes de construir fact_demanda: "
    f"{missing_dimensions}"
)

# Muestra columnas reales de cada dimensión.
for dim_name in required_dimensions:
    print(f"\n{dim_name}")
    print(globals()[dim_name].columns.tolist())

# %%
# [A09-2] Auditoría previa 2: tipos y valores de columnas clave en dimensiones antes de construir fact_demanda
"""Audita tipos y valores de las columnas puente necesarias para construir fact_demanda."""

# Valida existencia de df_work y de todas las dimensiones requeridas.
required_objects = [
    "df_work",
    "dim_fecha",
    "dim_centro",
    "dim_prestacion",
    "dim_solicitant",
    "dim_estado_prestacion",
]

missing_objects = [name for name in required_objects if name not in globals()]
assert not missing_objects, (
    "Faltan objetos requeridos para auditar la construcción de fact_demanda: "
    f"{missing_objects}"
)

print("df_work")
print(df_work[
    [
        "AnyPrestacio",
        "MesPrestacio",
        "CentreSapCodiHospital",
        "PrestacioDescripcio",
        "UpSolicitantCorregida",
        "PrestacioEstatCodi",
        "NumeroPrestacions",
    ]
].dtypes)

print("\ndim_fecha")
print(dim_fecha[["FechaKey", "AnioMes", "Anio", "Mes"]].dtypes)
display(dim_fecha.head(10))

print("\ndim_centro")
print(dim_centro[["CentroKey", "CentreSapCodiHospital", "InstitucioCorregida"]].dtypes)
display(dim_centro.head(10))

print("\ndim_prestacion")
print(dim_prestacion[["PrestacionKey", "PrestacioDescripcio", "PrestacioNivell9Desc", "PrestacioNivell1Desc"]].dtypes)
display(dim_prestacion.head(10))

print("\ndim_solicitant")
print(dim_solicitant[["SolicitantKey", "UPSolicitantCorregida"]].dtypes)
display(dim_solicitant.head(10))

print("\ndim_estado_prestacion")
print(dim_estado_prestacion[["EstadoPrestacionKey", "PrestacioEstatCodi"]].dtypes)
display(dim_estado_prestacion.head(10))

# %%
# [P09-1] 
"""Construye fact_demanda resolviendo claves de dimensión y agregando NumeroPrestacions por el grano acordado."""

# Valida existencia de los objetos requeridos.
required_objects = [
    "df_work",
    "dim_fecha",
    "dim_centro",
    "dim_prestacion",
    "dim_solicitant",
    "dim_estado_prestacion",
]

missing_objects = [name for name in required_objects if name not in globals()]
assert not missing_objects, (
    "Faltan objetos requeridos para construir fact_demanda: "
    f"{missing_objects}"
)

# Define las columnas requeridas en df_work para resolver las claves del hecho.
required_df_work_columns = [
    "AnyPrestacio",
    "MesPrestacio",
    "CentreSapCodiHospital",
    "PrestacioNivell9Desc",
    "UpSolicitantCorregida",
    "PrestacioEstatCodi",
    "NumeroPrestacions",
]

missing_df_work_columns = [
    col for col in required_df_work_columns if col not in df_work.columns
]
assert not missing_df_work_columns, (
    "Faltan columnas requeridas en df_work para construir fact_demanda: "
    f"{missing_df_work_columns}"
)

# Construye una base de trabajo específica del hecho.
fact_demanda_src = df_work.loc[:, required_df_work_columns].copy()

# Valida nulos en las columnas puente obligatorias.
bridge_columns_must_not_be_null = [
    "AnyPrestacio",
    "MesPrestacio",
    "CentreSapCodiHospital",
    "PrestacioNivell9Desc",
    "UpSolicitantCorregida",
    "PrestacioEstatCodi",
    "NumeroPrestacions",
]

for col in bridge_columns_must_not_be_null:
    assert fact_demanda_src[col].notna().all(), (
        f"Hay valores nulos en '{col}' al construir fact_demanda."
    )

# Valida que la medida tenga valores válidos.
assert (fact_demanda_src["NumeroPrestacions"] >= 0).all(), (
    "Hay valores negativos en 'NumeroPrestacions' al construir fact_demanda."
)

# Construye AnioMes con formato YYYYMM para enlazar con dim_fecha.
fact_demanda_src["AnioMes"] = (
    fact_demanda_src["AnyPrestacio"].astype(str)
    + fact_demanda_src["MesPrestacio"].astype(str).str.zfill(2)
)

# Valida longitud y formato básico de AnioMes.
assert (fact_demanda_src["AnioMes"].str.len() == 6).all(), (
    "Hay valores inválidos en 'AnioMes' al construir fact_demanda."
)

assert fact_demanda_src["AnioMes"].str.isnumeric().all(), (
    "'AnioMes' contiene valores no numéricos al construir fact_demanda."
)

# Resuelve FechaKey.
fact_demanda_enriched = fact_demanda_src.merge(
    dim_fecha[["FechaKey", "AnioMes"]],
    on="AnioMes",
    how="left",
    validate="many_to_one",
)

assert fact_demanda_enriched["FechaKey"].notna().all(), (
    "No se pudo resolver 'FechaKey' para todos los registros de fact_demanda."
)

# Resuelve CentroKey.
fact_demanda_enriched = fact_demanda_enriched.merge(
    dim_centro[["CentroKey", "CentreSapCodiHospital"]],
    on="CentreSapCodiHospital",
    how="left",
    validate="many_to_one",
)

assert fact_demanda_enriched["CentroKey"].notna().all(), (
    "No se pudo resolver 'CentroKey' para todos los registros de fact_demanda."
)

# Resuelve PrestacionKey usando PrestacioNivell9Desc como puente confirmado.
fact_demanda_enriched = fact_demanda_enriched.merge(
    dim_prestacion[["PrestacionKey", "PrestacioNivell9Desc"]],
    on="PrestacioNivell9Desc",
    how="left",
    validate="many_to_one",
)

assert fact_demanda_enriched["PrestacionKey"].notna().all(), (
    "No se pudo resolver 'PrestacionKey' para todos los registros de fact_demanda."
)

# Resuelve SolicitantKey.
fact_demanda_enriched = fact_demanda_enriched.merge(
    dim_solicitant[["SolicitantKey", "UPSolicitantCorregida"]],
    left_on="UpSolicitantCorregida",
    right_on="UPSolicitantCorregida",
    how="left",
    validate="many_to_one",
)

assert fact_demanda_enriched["SolicitantKey"].notna().all(), (
    "No se pudo resolver 'SolicitantKey' para todos los registros de fact_demanda."
)

# Resuelve EstadoPrestacionKey.
fact_demanda_enriched = fact_demanda_enriched.merge(
    dim_estado_prestacion[["EstadoPrestacionKey", "PrestacioEstatCodi"]],
    on="PrestacioEstatCodi",
    how="left",
    validate="many_to_one",
)

assert fact_demanda_enriched["EstadoPrestacionKey"].notna().all(), (
    "No se pudo resolver 'EstadoPrestacionKey' para todos los registros de fact_demanda."
)

# Agrega la medida por el grano acordado del hecho.
fact_demanda = (
    fact_demanda_enriched
    .groupby(
        [
            "FechaKey",
            "CentroKey",
            "PrestacionKey",
            "SolicitantKey",
            "EstadoPrestacionKey",
        ],
        as_index=False,
        dropna=False,
    )["NumeroPrestacions"]
    .sum()
)

# Ordena el resultado para estabilidad reproducible.
fact_demanda = (
    fact_demanda
    .sort_values(
        by=[
            "FechaKey",
            "CentroKey",
            "PrestacionKey",
            "SolicitantKey",
            "EstadoPrestacionKey",
        ]
    )
    .reset_index(drop=True)
)

# Valida la estructura final esperada.
expected_columns = [
    "FechaKey",
    "CentroKey",
    "PrestacionKey",
    "SolicitantKey",
    "EstadoPrestacionKey",
    "NumeroPrestacions",
]

assert fact_demanda.columns.tolist() == expected_columns, (
    "Las columnas finales de fact_demanda no coinciden con lo esperado. "
    f"Esperadas: {expected_columns}. "
    f"Obtenidas: {fact_demanda.columns.tolist()}"
)

# Valida nulos en todas las claves y en la medida final.
for col in expected_columns:
    assert fact_demanda[col].notna().all(), (
        f"Hay valores nulos en '{col}' tras construir fact_demanda."
    )

# Valida unicidad del grano del hecho tras la agregación.
duplicated_grain = fact_demanda.duplicated(
    subset=[
        "FechaKey",
        "CentroKey",
        "PrestacionKey",
        "SolicitantKey",
        "EstadoPrestacionKey",
    ],
    keep=False,
)

assert not duplicated_grain.any(), (
    "Persisten duplicados en el grano de fact_demanda tras la agregación."
)

# %% [markdown]
# ## Auditorías expost

# %% [markdown]
# ### Estructura y grano 

# %%
# [A09-3] Auditoría de estructura, grano y muestra de fact_demanda tras su construcción
"""Audita la estructura, el grano y una muestra de fact_demanda tras su construcción."""

# Valida que exista la tabla de hechos construida.
assert "fact_demanda" in globals(), (
    "No existe 'fact_demanda'. Ejecuta antes la celda [P09-1]."
)

# Define el grano esperado del hecho.
grain_columns = [
    "FechaKey",
    "CentroKey",
    "PrestacionKey",
    "SolicitantKey",
    "EstadoPrestacionKey",
]

# Valida que las columnas esperadas existan.
expected_columns = grain_columns + ["NumeroPrestacions"]
missing_columns = [col for col in expected_columns if col not in fact_demanda.columns]
assert not missing_columns, (
    "Faltan columnas esperadas en fact_demanda: "
    f"{missing_columns}"
)

# Muestra dimensiones básicas.
print(f"Filas: {fact_demanda.shape[0]}")
print(f"Columnas: {fact_demanda.shape[1]}")

# Muestra nombres de columnas finales.
print("\nColumnas:")
print(fact_demanda.columns.tolist())

# Valida de nuevo unicidad del grano.
duplicated_grain_count = fact_demanda.duplicated(subset=grain_columns).sum()
print(f"\nDuplicados en el grano: {duplicated_grain_count}")

assert duplicated_grain_count == 0, (
    "Se detectaron duplicados en el grano de fact_demanda."
)

# Muestra suma total de la medida.
total_numero_prestacions = fact_demanda["NumeroPrestacions"].sum()
print(f"\nSuma total de NumeroPrestacions: {total_numero_prestacions}")

# Muestra una muestra ordenada del resultado final.
display(fact_demanda.head(20))

# %% [markdown]
# ### Comparación totales source - fact

# %%
# [A09-6] notebooks/01_read_demanda_detallada.ipynb
"""Reconcilia la suma de NumeroPrestacions entre df_work y fact_demanda."""

# Valida existencia de los objetos requeridos.
required_objects = ["df_work", "fact_demanda"]
missing_objects = [name for name in required_objects if name not in globals()]
assert not missing_objects, (
    "Faltan objetos requeridos para reconciliar fact_demanda: "
    f"{missing_objects}"
)

# Valida existencia de la medida en ambos dataframes.
assert "NumeroPrestacions" in df_work.columns, (
    "No existe 'NumeroPrestacions' en df_work."
)

assert "NumeroPrestacions" in fact_demanda.columns, (
    "No existe 'NumeroPrestacions' en fact_demanda."
)

# Calcula ambas sumas.
total_df_work = df_work["NumeroPrestacions"].sum()
total_fact_demanda = fact_demanda["NumeroPrestacions"].sum()

print(f"Suma NumeroPrestacions en df_work: {total_df_work}")
print(f"Suma NumeroPrestacions en fact_demanda: {total_fact_demanda}")

# Valida reconciliación exacta.
assert total_df_work == total_fact_demanda, (
    "La suma de 'NumeroPrestacions' no cuadra entre df_work y fact_demanda. "
    f"df_work={total_df_work}, fact_demanda={total_fact_demanda}"
)

# %% [markdown]
# ### Comparación por ```InstitucioCorregida```

# %%
# [A09-7] notebooks/01_read_demanda_detallada.ipynb
"""Compara el total de NumeroPrestacions por InstitucioCorregida entre df_work y fact_demanda."""

# Valida existencia de los objetos requeridos.
required_objects = [
    "df_work",
    "fact_demanda",
    "dim_centro",
]

missing_objects = [name for name in required_objects if name not in globals()]
assert not missing_objects, (
    "Faltan objetos requeridos para comparar reporte por InstitucioCorregida: "
    f"{missing_objects}"
)

# Valida existencia de las columnas requeridas en la fuente.
required_df_work_columns = [
    "InstitucioCorregida",
    "NumeroPrestacions",
]

missing_df_work_columns = [
    col for col in required_df_work_columns
    if col not in df_work.columns
]

assert not missing_df_work_columns, (
    "Faltan columnas requeridas en df_work para comparar reporte por InstitucioCorregida: "
    f"{missing_df_work_columns}"
)

# Valida existencia de las columnas requeridas en la tabla de hechos y dimensión.
required_fact_columns = [
    "CentroKey",
    "NumeroPrestacions",
]

missing_fact_columns = [
    col for col in required_fact_columns
    if col not in fact_demanda.columns
]

assert not missing_fact_columns, (
    "Faltan columnas requeridas en fact_demanda para comparar reporte por InstitucioCorregida: "
    f"{missing_fact_columns}"
)

required_dim_columns = [
    "CentroKey",
    "InstitucioCorregida",
]

missing_dim_columns = [
    col for col in required_dim_columns
    if col not in dim_centro.columns
]

assert not missing_dim_columns, (
    "Faltan columnas requeridas en dim_centro para comparar reporte por InstitucioCorregida: "
    f"{missing_dim_columns}"
)

# Construye el reporte actual desde la tabla fuente transformada.
report_source_institucio = (
    df_work
    .groupby("InstitucioCorregida", as_index=False, dropna=False)["NumeroPrestacions"]
    .sum()
    .rename(columns={"NumeroPrestacions": "NumeroPrestacions_source"})
    .sort_values(by="InstitucioCorregida")
    .reset_index(drop=True)
)

# Reconstruye el mismo reporte desde la tabla de hechos.
fact_with_centro = fact_demanda.merge(
    dim_centro[["CentroKey", "InstitucioCorregida"]],
    on="CentroKey",
    how="left",
    validate="many_to_one",
)

assert fact_with_centro["InstitucioCorregida"].notna().all(), (
    "Hay CentroKey en fact_demanda sin correspondencia en dim_centro."
)

report_fact_institucio = (
    fact_with_centro
    .groupby("InstitucioCorregida", as_index=False, dropna=False)["NumeroPrestacions"]
    .sum()
    .rename(columns={"NumeroPrestacions": "NumeroPrestacions_fact"})
    .sort_values(by="InstitucioCorregida")
    .reset_index(drop=True)
)

# Compara ambos resultados.
report_compare_institucio = report_source_institucio.merge(
    report_fact_institucio,
    on="InstitucioCorregida",
    how="outer",
    validate="one_to_one",
)

report_compare_institucio["NumeroPrestacions_source"] = report_compare_institucio["NumeroPrestacions_source"].fillna(0)
report_compare_institucio["NumeroPrestacions_fact"] = report_compare_institucio["NumeroPrestacions_fact"].fillna(0)
report_compare_institucio["Diferencia"] = (
    report_compare_institucio["NumeroPrestacions_source"]
    - report_compare_institucio["NumeroPrestacions_fact"]
)

# Ordena para revisión.
report_compare_institucio = (
    report_compare_institucio
    .sort_values(by=["Diferencia", "InstitucioCorregida"], ascending=[False, True])
    .reset_index(drop=True)
)

# Valida conciliación exacta por categoría.
assert (report_compare_institucio["Diferencia"] == 0).all(), (
    "El reporte por InstitucioCorregida no cuadra entre df_work y fact_demanda. "
    f"Casos con diferencia: "
    f"{report_compare_institucio.loc[report_compare_institucio['Diferencia'] != 0].to_dict(orient='records')}"
)

display(report_compare_institucio)

# %% [markdown]
# ### Comparación por ```PrestacioDescripcio```

# %%
# [A09-8] notebooks/01_read_demanda_detallada.ipynb
"""Compara el total de NumeroPrestacions por PrestacioDescripcio entre df_work y fact_demanda."""

# Valida existencia de los objetos requeridos.
required_objects = [
    "df_work",
    "fact_demanda",
    "dim_prestacion",
]

missing_objects = [name for name in required_objects if name not in globals()]
assert not missing_objects, (
    "Faltan objetos requeridos para comparar reporte por PrestacioDescripcio: "
    f"{missing_objects}"
)

# Valida existencia de las columnas requeridas en la fuente.
required_df_work_columns = [
    "PrestacioDescripcio",
    "NumeroPrestacions",
]

missing_df_work_columns = [
    col for col in required_df_work_columns
    if col not in df_work.columns
]

assert not missing_df_work_columns, (
    "Faltan columnas requeridas en df_work para comparar reporte por PrestacioDescripcio: "
    f"{missing_df_work_columns}"
)

# Valida existencia de las columnas requeridas en la tabla de hechos y dimensión.
required_fact_columns = [
    "PrestacionKey",
    "NumeroPrestacions",
]

missing_fact_columns = [
    col for col in required_fact_columns
    if col not in fact_demanda.columns
]

assert not missing_fact_columns, (
    "Faltan columnas requeridas en fact_demanda para comparar reporte por PrestacioDescripcio: "
    f"{missing_fact_columns}"
)

required_dim_columns = [
    "PrestacionKey",
    "PrestacioDescripcio",
]

missing_dim_columns = [
    col for col in required_dim_columns
    if col not in dim_prestacion.columns
]

assert not missing_dim_columns, (
    "Faltan columnas requeridas en dim_prestacion para comparar reporte por PrestacioDescripcio: "
    f"{missing_dim_columns}"
)

# Construye el reporte actual desde la tabla fuente transformada.
report_source_prestacio = (
    df_work
    .groupby("PrestacioDescripcio", as_index=False, dropna=False)["NumeroPrestacions"]
    .sum()
    .rename(columns={"NumeroPrestacions": "NumeroPrestacions_source"})
    .sort_values(by="PrestacioDescripcio")
    .reset_index(drop=True)
)

# Reconstruye el mismo reporte desde la tabla de hechos.
fact_with_prestacion = fact_demanda.merge(
    dim_prestacion[["PrestacionKey", "PrestacioDescripcio"]],
    on="PrestacionKey",
    how="left",
    validate="many_to_one",
)

assert fact_with_prestacion["PrestacioDescripcio"].notna().all(), (
    "Hay PrestacionKey en fact_demanda sin correspondencia en dim_prestacion."
)

report_fact_prestacio = (
    fact_with_prestacion
    .groupby("PrestacioDescripcio", as_index=False, dropna=False)["NumeroPrestacions"]
    .sum()
    .rename(columns={"NumeroPrestacions": "NumeroPrestacions_fact"})
    .sort_values(by="PrestacioDescripcio")
    .reset_index(drop=True)
)

# Compara ambos resultados.
report_compare_prestacio = report_source_prestacio.merge(
    report_fact_prestacio,
    on="PrestacioDescripcio",
    how="outer",
    validate="one_to_one",
)

report_compare_prestacio["NumeroPrestacions_source"] = report_compare_prestacio["NumeroPrestacions_source"].fillna(0)
report_compare_prestacio["NumeroPrestacions_fact"] = report_compare_prestacio["NumeroPrestacions_fact"].fillna(0)
report_compare_prestacio["Diferencia"] = (
    report_compare_prestacio["NumeroPrestacions_source"]
    - report_compare_prestacio["NumeroPrestacions_fact"]
)

# Ordena para revisión.
report_compare_prestacio = (
    report_compare_prestacio
    .sort_values(by=["Diferencia", "PrestacioDescripcio"], ascending=[False, True])
    .reset_index(drop=True)
)

# Valida conciliación exacta por categoría.
assert (report_compare_prestacio["Diferencia"] == 0).all(), (
    "El reporte por PrestacioDescripcio no cuadra entre df_work y fact_demanda. "
    f"Casos con diferencia: "
    f"{report_compare_prestacio.loc[report_compare_prestacio['Diferencia'] != 0].to_dict(orient='records')}"
)

display(report_compare_prestacio)

# %% [markdown]
# ### Comparación por ```UPSolicitantCorregida```

# %%
# [A09-9] notebooks/01_read_demanda_detallada.ipynb
"""Compara el total de NumeroPrestacions por UPSolicitantCorregida entre df_work y fact_demanda."""

# Valida existencia de los objetos requeridos.
required_objects = [
    "df_work",
    "fact_demanda",
    "dim_solicitant",
]

missing_objects = [name for name in required_objects if name not in globals()]
assert not missing_objects, (
    "Faltan objetos requeridos para comparar reporte por UPSolicitantCorregida: "
    f"{missing_objects}"
)

# Valida existencia de las columnas requeridas en la fuente.
required_df_work_columns = [
    "UpSolicitantCorregida",
    "NumeroPrestacions",
]

missing_df_work_columns = [
    col for col in required_df_work_columns
    if col not in df_work.columns
]

assert not missing_df_work_columns, (
    "Faltan columnas requeridas en df_work para comparar reporte por UPSolicitantCorregida: "
    f"{missing_df_work_columns}"
)

# Valida existencia de las columnas requeridas en la tabla de hechos y dimensión.
required_fact_columns = [
    "SolicitantKey",
    "NumeroPrestacions",
]

missing_fact_columns = [
    col for col in required_fact_columns
    if col not in fact_demanda.columns
]

assert not missing_fact_columns, (
    "Faltan columnas requeridas en fact_demanda para comparar reporte por UPSolicitantCorregida: "
    f"{missing_fact_columns}"
)

required_dim_columns = [
    "SolicitantKey",
    "UPSolicitantCorregida",
]

missing_dim_columns = [
    col for col in required_dim_columns
    if col not in dim_solicitant.columns
]

assert not missing_dim_columns, (
    "Faltan columnas requeridas en dim_solicitant para comparar reporte por UPSolicitantCorregida: "
    f"{missing_dim_columns}"
)

# Construye el reporte actual desde la tabla fuente transformada.
report_source_solicitant = (
    df_work
    .groupby("UpSolicitantCorregida", as_index=False, dropna=False)["NumeroPrestacions"]
    .sum()
    .rename(columns={
        "UpSolicitantCorregida": "UPSolicitantCorregida",
        "NumeroPrestacions": "NumeroPrestacions_source",
    })
    .sort_values(by="UPSolicitantCorregida")
    .reset_index(drop=True)
)

# Reconstruye el mismo reporte desde la tabla de hechos.
fact_with_solicitant = fact_demanda.merge(
    dim_solicitant[["SolicitantKey", "UPSolicitantCorregida"]],
    on="SolicitantKey",
    how="left",
    validate="many_to_one",
)

assert fact_with_solicitant["UPSolicitantCorregida"].notna().all(), (
    "Hay SolicitantKey en fact_demanda sin correspondencia en dim_solicitant."
)

report_fact_solicitant = (
    fact_with_solicitant
    .groupby("UPSolicitantCorregida", as_index=False, dropna=False)["NumeroPrestacions"]
    .sum()
    .rename(columns={"NumeroPrestacions": "NumeroPrestacions_fact"})
    .sort_values(by="UPSolicitantCorregida")
    .reset_index(drop=True)
)

# Compara ambos resultados.
report_compare_solicitant = report_source_solicitant.merge(
    report_fact_solicitant,
    on="UPSolicitantCorregida",
    how="outer",
    validate="one_to_one",
)

report_compare_solicitant["NumeroPrestacions_source"] = report_compare_solicitant["NumeroPrestacions_source"].fillna(0)
report_compare_solicitant["NumeroPrestacions_fact"] = report_compare_solicitant["NumeroPrestacions_fact"].fillna(0)
report_compare_solicitant["Diferencia"] = (
    report_compare_solicitant["NumeroPrestacions_source"]
    - report_compare_solicitant["NumeroPrestacions_fact"]
)

# Ordena para revisión.
report_compare_solicitant = (
    report_compare_solicitant
    .sort_values(by=["Diferencia", "UPSolicitantCorregida"], ascending=[False, True])
    .reset_index(drop=True)
)

# Valida conciliación exacta por categoría.
assert (report_compare_solicitant["Diferencia"] == 0).all(), (
    "El reporte por UPSolicitantCorregida no cuadra entre df_work y fact_demanda. "
    f"Casos con diferencia: "
    f"{report_compare_solicitant.loc[report_compare_solicitant['Diferencia'] != 0].to_dict(orient='records')}"
)

display(report_compare_solicitant)

# %% [markdown]
# ### Compración por ```CentreSapCodiHospital```

# %%
# [A09-10] notebooks/01_read_demanda_detallada.ipynb
"""Compara el total de NumeroPrestacions por CentreSapCodiHospital entre df_work y fact_demanda."""

# Valida existencia de los objetos requeridos.
required_objects = [
    "df_work",
    "fact_demanda",
    "dim_centro",
]

missing_objects = [name for name in required_objects if name not in globals()]
assert not missing_objects, (
    "Faltan objetos requeridos para comparar reporte por CentreSapCodiHospital: "
    f"{missing_objects}"
)

# Valida existencia de las columnas requeridas en la fuente.
required_df_work_columns = [
    "CentreSapCodiHospital",
    "NumeroPrestacions",
]

missing_df_work_columns = [
    col for col in required_df_work_columns
    if col not in df_work.columns
]

assert not missing_df_work_columns, (
    "Faltan columnas requeridas en df_work para comparar reporte por CentreSapCodiHospital: "
    f"{missing_df_work_columns}"
)

# Valida existencia de las columnas requeridas en la tabla de hechos y dimensión.
required_fact_columns = [
    "CentroKey",
    "NumeroPrestacions",
]

missing_fact_columns = [
    col for col in required_fact_columns
    if col not in fact_demanda.columns
]

assert not missing_fact_columns, (
    "Faltan columnas requeridas en fact_demanda para comparar reporte por CentreSapCodiHospital: "
    f"{missing_fact_columns}"
)

required_dim_columns = [
    "CentroKey",
    "CentreSapCodiHospital",
]

missing_dim_columns = [
    col for col in required_dim_columns
    if col not in dim_centro.columns
]

assert not missing_dim_columns, (
    "Faltan columnas requeridas en dim_centro para comparar reporte por CentreSapCodiHospital: "
    f"{missing_dim_columns}"
)

# Construye el reporte actual desde la tabla fuente transformada.
report_source_centro = (
    df_work
    .groupby("CentreSapCodiHospital", as_index=False, dropna=False)["NumeroPrestacions"]
    .sum()
    .rename(columns={"NumeroPrestacions": "NumeroPrestacions_source"})
    .sort_values(by="CentreSapCodiHospital")
    .reset_index(drop=True)
)

# Reconstruye el mismo reporte desde la tabla de hechos.
fact_with_centro = fact_demanda.merge(
    dim_centro[["CentroKey", "CentreSapCodiHospital"]],
    on="CentroKey",
    how="left",
    validate="many_to_one",
)

assert fact_with_centro["CentreSapCodiHospital"].notna().all(), (
    "Hay CentroKey en fact_demanda sin correspondencia en dim_centro."
)

report_fact_centro = (
    fact_with_centro
    .groupby("CentreSapCodiHospital", as_index=False, dropna=False)["NumeroPrestacions"]
    .sum()
    .rename(columns={"NumeroPrestacions": "NumeroPrestacions_fact"})
    .sort_values(by="CentreSapCodiHospital")
    .reset_index(drop=True)
)

# Compara ambos resultados.
report_compare_centro = report_source_centro.merge(
    report_fact_centro,
    on="CentreSapCodiHospital",
    how="outer",
    validate="one_to_one",
)

report_compare_centro["NumeroPrestacions_source"] = report_compare_centro["NumeroPrestacions_source"].fillna(0)
report_compare_centro["NumeroPrestacions_fact"] = report_compare_centro["NumeroPrestacions_fact"].fillna(0)
report_compare_centro["Diferencia"] = (
    report_compare_centro["NumeroPrestacions_source"]
    - report_compare_centro["NumeroPrestacions_fact"]
)

# Ordena para revisión.
report_compare_centro = (
    report_compare_centro
    .sort_values(by=["Diferencia", "CentreSapCodiHospital"], ascending=[False, True])
    .reset_index(drop=True)
)

# Valida conciliación exacta por categoría.
assert (report_compare_centro["Diferencia"] == 0).all(), (
    "El reporte por CentreSapCodiHospital no cuadra entre df_work y fact_demanda. "
    f"Casos con diferencia: "
    f"{report_compare_centro.loc[report_compare_centro['Diferencia'] != 0].to_dict(orient='records')}"
)

display(report_compare_centro)

# %% [markdown]
# ### Comparación por ```UPSolicitanteEntitatCorregida```

# %%
# [A09-11] notebooks/01_read_demanda_detallada.ipynb
"""Compara el total de NumeroPrestacions por UPSolicitantEntitatCorregida entre df_work y fact_demanda."""

# Valida existencia de los objetos requeridos.
required_objects = [
    "df_work",
    "fact_demanda",
    "dim_solicitant",
]

missing_objects = [name for name in required_objects if name not in globals()]
assert not missing_objects, (
    "Faltan objetos requeridos para comparar reporte por UPSolicitantEntitatCorregida: "
    f"{missing_objects}"
)

# Valida existencia de las columnas requeridas en la fuente.
required_df_work_columns = [
    "UpSolicitantEntitatCorregida",
    "NumeroPrestacions",
]

missing_df_work_columns = [
    col for col in required_df_work_columns
    if col not in df_work.columns
]

assert not missing_df_work_columns, (
    "Faltan columnas requeridas en df_work para comparar reporte por UPSolicitantEntitatCorregida: "
    f"{missing_df_work_columns}"
)

# Valida existencia de las columnas requeridas en la tabla de hechos y dimensión.
required_fact_columns = [
    "SolicitantKey",
    "NumeroPrestacions",
]

missing_fact_columns = [
    col for col in required_fact_columns
    if col not in fact_demanda.columns
]

assert not missing_fact_columns, (
    "Faltan columnas requeridas en fact_demanda para comparar reporte por UPSolicitantEntitatCorregida: "
    f"{missing_fact_columns}"
)

required_dim_columns = [
    "SolicitantKey",
    "UPSolicitantEntitatCorregida",
]

missing_dim_columns = [
    col for col in required_dim_columns
    if col not in dim_solicitant.columns
]

assert not missing_dim_columns, (
    "Faltan columnas requeridas en dim_solicitant para comparar reporte por UPSolicitantEntitatCorregida: "
    f"{missing_dim_columns}"
)

# Construye el reporte actual desde la tabla fuente transformada.
report_source_entitat_solicitant = (
    df_work
    .groupby("UpSolicitantEntitatCorregida", as_index=False, dropna=False)["NumeroPrestacions"]
    .sum()
    .rename(columns={
        "UpSolicitantEntitatCorregida": "UPSolicitantEntitatCorregida",
        "NumeroPrestacions": "NumeroPrestacions_source",
    })
    .sort_values(by="UPSolicitantEntitatCorregida")
    .reset_index(drop=True)
)

# Reconstruye el mismo reporte desde la tabla de hechos.
fact_with_solicitant = fact_demanda.merge(
    dim_solicitant[["SolicitantKey", "UPSolicitantEntitatCorregida"]],
    on="SolicitantKey",
    how="left",
    validate="many_to_one",
)

assert fact_with_solicitant["UPSolicitantEntitatCorregida"].notna().all(), (
    "Hay SolicitantKey en fact_demanda sin correspondencia en dim_solicitant."
)

report_fact_entitat_solicitant = (
    fact_with_solicitant
    .groupby("UPSolicitantEntitatCorregida", as_index=False, dropna=False)["NumeroPrestacions"]
    .sum()
    .rename(columns={"NumeroPrestacions": "NumeroPrestacions_fact"})
    .sort_values(by="UPSolicitantEntitatCorregida")
    .reset_index(drop=True)
)

# Compara ambos resultados.
report_compare_entitat_solicitant = report_source_entitat_solicitant.merge(
    report_fact_entitat_solicitant,
    on="UPSolicitantEntitatCorregida",
    how="outer",
    validate="one_to_one",
)

report_compare_entitat_solicitant["NumeroPrestacions_source"] = report_compare_entitat_solicitant["NumeroPrestacions_source"].fillna(0)
report_compare_entitat_solicitant["NumeroPrestacions_fact"] = report_compare_entitat_solicitant["NumeroPrestacions_fact"].fillna(0)
report_compare_entitat_solicitant["Diferencia"] = (
    report_compare_entitat_solicitant["NumeroPrestacions_source"]
    - report_compare_entitat_solicitant["NumeroPrestacions_fact"]
)

# Ordena para revisión.
report_compare_entitat_solicitant = (
    report_compare_entitat_solicitant
    .sort_values(by=["Diferencia", "UPSolicitantEntitatCorregida"], ascending=[False, True])
    .reset_index(drop=True)
)

# Valida conciliación exacta por categoría.
assert (report_compare_entitat_solicitant["Diferencia"] == 0).all(), (
    "El reporte por UPSolicitantEntitatCorregida no cuadra entre df_work y fact_demanda. "
    f"Casos con diferencia: "
    f"{report_compare_entitat_solicitant.loc[report_compare_entitat_solicitant['Diferencia'] != 0].to_dict(orient='records')}"
)

display(report_compare_entitat_solicitant)

# %% [markdown]
# ### Comparación por ```PrestacioEstatCodi```

# %%
# [A09-12] notebooks/01_read_demanda_detallada.ipynb
"""Compara el total de NumeroPrestacions por PrestacioEstatCodi entre df_work y fact_demanda."""

# Valida existencia de los objetos requeridos.
required_objects = [
    "df_work",
    "fact_demanda",
    "dim_estado_prestacion",
]

missing_objects = [name for name in required_objects if name not in globals()]
assert not missing_objects, (
    "Faltan objetos requeridos para comparar reporte por PrestacioEstatCodi: "
    f"{missing_objects}"
)

# Valida existencia de las columnas requeridas en la fuente.
required_df_work_columns = [
    "PrestacioEstatCodi",
    "NumeroPrestacions",
]

missing_df_work_columns = [
    col for col in required_df_work_columns
    if col not in df_work.columns
]

assert not missing_df_work_columns, (
    "Faltan columnas requeridas en df_work para comparar reporte por PrestacioEstatCodi: "
    f"{missing_df_work_columns}"
)

# Valida existencia de las columnas requeridas en la tabla de hechos y dimensión.
required_fact_columns = [
    "EstadoPrestacionKey",
    "NumeroPrestacions",
]

missing_fact_columns = [
    col for col in required_fact_columns
    if col not in fact_demanda.columns
]

assert not missing_fact_columns, (
    "Faltan columnas requeridas en fact_demanda para comparar reporte por PrestacioEstatCodi: "
    f"{missing_fact_columns}"
)

required_dim_columns = [
    "EstadoPrestacionKey",
    "PrestacioEstatCodi",
]

missing_dim_columns = [
    col for col in required_dim_columns
    if col not in dim_estado_prestacion.columns
]

assert not missing_dim_columns, (
    "Faltan columnas requeridas en dim_estado_prestacion para comparar reporte por PrestacioEstatCodi: "
    f"{missing_dim_columns}"
)

# Construye el reporte actual desde la tabla fuente transformada.
report_source_estado = (
    df_work
    .groupby("PrestacioEstatCodi", as_index=False, dropna=False)["NumeroPrestacions"]
    .sum()
    .rename(columns={"NumeroPrestacions": "NumeroPrestacions_source"})
    .sort_values(by="PrestacioEstatCodi")
    .reset_index(drop=True)
)

# Reconstruye el mismo reporte desde la tabla de hechos.
fact_with_estado = fact_demanda.merge(
    dim_estado_prestacion[["EstadoPrestacionKey", "PrestacioEstatCodi"]],
    on="EstadoPrestacionKey",
    how="left",
    validate="many_to_one",
)

assert fact_with_estado["PrestacioEstatCodi"].notna().all(), (
    "Hay EstadoPrestacionKey en fact_demanda sin correspondencia en dim_estado_prestacion."
)

report_fact_estado = (
    fact_with_estado
    .groupby("PrestacioEstatCodi", as_index=False, dropna=False)["NumeroPrestacions"]
    .sum()
    .rename(columns={"NumeroPrestacions": "NumeroPrestacions_fact"})
    .sort_values(by="PrestacioEstatCodi")
    .reset_index(drop=True)
)

# Compara ambos resultados.
report_compare_estado = report_source_estado.merge(
    report_fact_estado,
    on="PrestacioEstatCodi",
    how="outer",
    validate="one_to_one",
)

report_compare_estado["NumeroPrestacions_source"] = report_compare_estado["NumeroPrestacions_source"].fillna(0)
report_compare_estado["NumeroPrestacions_fact"] = report_compare_estado["NumeroPrestacions_fact"].fillna(0)
report_compare_estado["Diferencia"] = (
    report_compare_estado["NumeroPrestacions_source"]
    - report_compare_estado["NumeroPrestacions_fact"]
)

# Ordena para revisión.
report_compare_estado = (
    report_compare_estado
    .sort_values(by=["Diferencia", "PrestacioEstatCodi"], ascending=[False, True])
    .reset_index(drop=True)
)

# Valida conciliación exacta por categoría.
assert (report_compare_estado["Diferencia"] == 0).all(), (
    "El reporte por PrestacioEstatCodi no cuadra entre df_work y fact_demanda. "
    f"Casos con diferencia: "
    f"{report_compare_estado.loc[report_compare_estado['Diferencia'] != 0].to_dict(orient='records')}"
)

display(report_compare_estado)


