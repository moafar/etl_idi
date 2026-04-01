# src/etl_idi/dimensions/dim_fecha.py
"""Construye dim_fecha compartida desde DataPrestacio con validaciones estrictas."""

from __future__ import annotations

import pandas as pd


def build_dim_fecha(df_work: pd.DataFrame) -> pd.DataFrame:
    """Construye dim_fecha con una fila por FechaNatural y clave sustituta secuencial."""

    assert isinstance(df_work, pd.DataFrame), "'df_work' debe ser un DataFrame."
    assert not df_work.empty, "'df_work' no puede estar vacío."

    required_columns = ["DataPrestacio"]
    missing_required_columns = [
        col for col in required_columns
        if col not in df_work.columns
    ]
    assert not missing_required_columns, (
        "Faltan columnas requeridas para construir dim_fecha: "
        f"{missing_required_columns}"
    )

    df_fecha_src = df_work.loc[:, ["DataPrestacio"]].copy()

    assert df_fecha_src["DataPrestacio"].notna().all(), (
        "Hay valores nulos en 'DataPrestacio' al construir dim_fecha."
    )

    df_fecha_src["Fecha"] = pd.to_datetime(
        df_fecha_src["DataPrestacio"],
        errors="raise",
    ).dt.normalize()

    assert df_fecha_src["Fecha"].notna().all(), (
        "Hay valores nulos en 'Fecha' tras convertir 'DataPrestacio'."
    )

    df_fecha_src["FechaNatural"] = df_fecha_src["Fecha"].dt.strftime("%Y-%m-%d")
    df_fecha_src["Anio"] = df_fecha_src["Fecha"].dt.year.astype("int64")
    df_fecha_src["Mes"] = df_fecha_src["Fecha"].dt.month.astype("int64")
    df_fecha_src["Dia"] = df_fecha_src["Fecha"].dt.day.astype("int64")
    df_fecha_src["AnioMes"] = (
        df_fecha_src["Anio"].astype(str)
        + df_fecha_src["Mes"].astype(str).str.zfill(2)
    )

    assert df_fecha_src["FechaNatural"].notna().all(), (
        "Hay valores nulos en 'FechaNatural' al construir dim_fecha."
    )
    assert df_fecha_src["Anio"].notna().all(), (
        "Hay valores nulos en 'Anio' al construir dim_fecha."
    )
    assert df_fecha_src["Mes"].notna().all(), (
        "Hay valores nulos en 'Mes' al construir dim_fecha."
    )
    assert df_fecha_src["Dia"].notna().all(), (
        "Hay valores nulos en 'Dia' al construir dim_fecha."
    )

    invalid_months = sorted(
        df_fecha_src.loc[
            ~df_fecha_src["Mes"].between(1, 12),
            "Mes",
        ].unique().tolist()
    )
    assert not invalid_months, (
        "Se encontraron valores de 'Mes' fuera del rango 1..12 al construir dim_fecha: "
        f"{invalid_months}"
    )

    fecha_natural_expected = df_fecha_src["Fecha"].dt.strftime("%Y-%m-%d")
    invalid_fecha_natural_rows = df_fecha_src.loc[
        df_fecha_src["FechaNatural"] != fecha_natural_expected,
        ["Fecha", "FechaNatural"],
    ]
    assert invalid_fecha_natural_rows.empty, (
        "Hay filas donde 'FechaNatural' no coincide con 'Fecha' en formato YYYY-MM-DD."
    )

    aniomes_expected = (
        df_fecha_src["Anio"].astype(str)
        + df_fecha_src["Mes"].astype(str).str.zfill(2)
    )
    invalid_aniomes_rows = df_fecha_src.loc[
        df_fecha_src["AnioMes"] != aniomes_expected,
        ["Anio", "Mes", "AnioMes"],
    ]
    assert invalid_aniomes_rows.empty, (
        "Hay filas donde 'AnioMes' no coincide con la composición 'Anio' + 'Mes' en formato YYYYMM."
    )

    dim_fecha = (
        df_fecha_src.loc[
            :,
            ["Fecha", "FechaNatural", "Anio", "Mes", "Dia", "AnioMes"],
        ]
        .drop_duplicates()
        .sort_values(["Fecha"], kind="stable")
        .reset_index(drop=True)
    )

    duplicated_fecha_natural = dim_fecha.loc[
        dim_fecha["FechaNatural"].duplicated(),
        "FechaNatural",
    ].tolist()
    assert not duplicated_fecha_natural, (
        "Se detectaron valores duplicados de 'FechaNatural' en dim_fecha: "
        f"{duplicated_fecha_natural}"
    )

    dim_fecha.insert(0, "FechaKey", range(1, len(dim_fecha) + 1))

    expected_columns = [
        "FechaKey",
        "Fecha",
        "FechaNatural",
        "Anio",
        "Mes",
        "Dia",
        "AnioMes",
    ]
    assert list(dim_fecha.columns) == expected_columns, (
        "El esquema final de dim_fecha no coincide con el esperado."
    )

    return dim_fecha