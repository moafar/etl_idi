# src/etl_idi/dimensions/dim_estado_prestacion.py
"""Construye dim_estado_prestacion desde df_work con validaciones estrictas."""

from __future__ import annotations

import pandas as pd


def build_dim_estado_prestacion(df_work: pd.DataFrame) -> pd.DataFrame:
    """Construye dim_estado_prestacion con una fila por PrestacioEstatCodi."""

    assert isinstance(df_work, pd.DataFrame), "'df_work' debe ser un DataFrame."
    assert not df_work.empty, "'df_work' no puede estar vacío."

    required_columns = ["PrestacioEstatCodi"]
    missing_columns = [col for col in required_columns if col not in df_work.columns]

    assert not missing_columns, (
        "Faltan columnas requeridas en df_work para construir dim_estado_prestacion: "
        f"{missing_columns}"
    )

    df_estado_src = df_work.loc[:, required_columns].copy()

    assert df_estado_src["PrestacioEstatCodi"].notna().all(), (
        "Hay valores nulos en 'PrestacioEstatCodi' al construir dim_estado_prestacion."
    )

    dim_estado_prestacion = (
        df_estado_src
        .drop_duplicates()
        .sort_values(by=["PrestacioEstatCodi"], na_position="last")
        .reset_index(drop=True)
    )

    dim_estado_prestacion = dim_estado_prestacion.rename(columns={
        "PrestacioEstatCodi": "PrestacioEstatCodi"
    })

    dim_estado_prestacion.insert(
        0,
        "EstadoPrestacionKey",
        range(1, len(dim_estado_prestacion) + 1),
    )

    expected_columns = [
        "EstadoPrestacionKey",
        "PrestacioEstatCodi",
    ]

    assert dim_estado_prestacion.columns.tolist() == expected_columns, (
        "Las columnas finales de dim_estado_prestacion no coinciden con lo esperado. "
        f"Esperadas: {expected_columns}. "
        f"Obtenidas: {dim_estado_prestacion.columns.tolist()}"
    )

    assert dim_estado_prestacion["EstadoPrestacionKey"].is_unique, (
        "'EstadoPrestacionKey' no es única en dim_estado_prestacion."
    )
    assert dim_estado_prestacion["PrestacioEstatCodi"].is_unique, (
        "'PrestacioEstatCodi' no es única en dim_estado_prestacion."
    )

    return dim_estado_prestacion