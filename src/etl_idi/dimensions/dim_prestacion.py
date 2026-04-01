# src/etl_idi/dimensions/dim_prestacion.py
"""Construye dim_prestacion desde df_work con validaciones estrictas."""

from __future__ import annotations

import pandas as pd


def build_dim_prestacion(df_work: pd.DataFrame) -> pd.DataFrame:
    """Construye dim_prestacion con clave natural basada en PrestacioNivell9Desc."""

    assert isinstance(df_work, pd.DataFrame), "'df_work' debe ser un DataFrame."
    assert not df_work.empty, "'df_work' no puede estar vacío."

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

    assert df_work["PrestacioDescripcio"].notna().all(), (
        "Hay valores nulos en 'PrestacioDescripcio' al construir dim_prestacion."
    )
    assert df_work["PrestacioNivell9Desc"].notna().all(), (
        "Hay valores nulos en 'PrestacioNivell9Desc' al construir dim_prestacion."
    )

    assert (df_work["PrestacioDescripcio"].astype(str).str.strip() != "").all(), (
        "Hay valores vacíos en 'PrestacioDescripcio' al construir dim_prestacion."
    )
    assert (df_work["PrestacioNivell9Desc"].astype(str).str.strip() != "").all(), (
        "Hay valores vacíos en 'PrestacioNivell9Desc' al construir dim_prestacion."
    )

    df_prestacion_source = df_work.loc[
        :,
        [
            "PrestacioDescripcio",
            "PrestacioNivell9Desc",
            "Nivell1Desc",
        ],
    ].copy()

    df_prestacion_source = df_prestacion_source.rename(
        columns={"Nivell1Desc": "PrestacioNivell1Desc"}
    )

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

    dim_prestacion = (
        df_prestacion_source
        .drop_duplicates()
        .sort_values(
            ["PrestacioDescripcio", "PrestacioNivell9Desc"],
            kind="stable",
        )
        .reset_index(drop=True)
    )

    dim_prestacion.insert(0, "PrestacionKey", range(1, len(dim_prestacion) + 1))

    duplicated_prestaciones = dim_prestacion.loc[
        dim_prestacion["PrestacioNivell9Desc"].duplicated(),
        "PrestacioNivell9Desc",
    ].tolist()

    assert not duplicated_prestaciones, (
        "Se detectaron claves naturales duplicadas en dim_prestacion: "
        f"{duplicated_prestaciones}"
    )

    expected_columns = [
        "PrestacionKey",
        "PrestacioDescripcio",
        "PrestacioNivell9Desc",
        "PrestacioNivell1Desc",
    ]
    assert list(dim_prestacion.columns) == expected_columns, (
        "El esquema final de dim_prestacion no coincide con el esperado."
    )

    return dim_prestacion