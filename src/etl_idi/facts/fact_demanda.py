# /home/rom/etl_idi/src/etl_idi/facts/fact_demanda.py
"""Construye fact_demanda a grano natural diario, sin resolver surrogate keys."""

from __future__ import annotations

import pandas as pd


def build_fact_demanda(
    df_work: pd.DataFrame,
) -> pd.DataFrame:
    """Construye el hecho a grano natural diario para resolver keys después en persistencia."""

    assert isinstance(df_work, pd.DataFrame), (
        "'df_work' debe ser un pandas.DataFrame."
    )
    assert not df_work.empty, (
        "'df_work' no puede estar vacío."
    )

    required_df_work_columns = [
        "DataPrestacio",
        "CentroTerritorial",
        "PrestacioNivell9Desc",
        "UPSolicitantCorregida",
        "PrestacioEstatCodi",
        "NumeroPrestacions",
    ]

    missing = [col for col in required_df_work_columns if col not in df_work.columns]
    assert not missing, (
        "Faltan columnas requeridas en df_work para construir fact_demanda: "
        f"{missing}"
    )

    fact_src = df_work.loc[:, required_df_work_columns].copy()

    for col in required_df_work_columns:
        assert fact_src[col].notna().all(), (
            f"Hay valores nulos en '{col}' al construir fact_demanda."
        )

    assert (fact_src["CentroTerritorial"].astype(str).str.strip() != "").all(), (
        "Hay valores vacíos en 'CentroTerritorial' al construir fact_demanda."
    )
    assert (fact_src["PrestacioNivell9Desc"].astype(str).str.strip() != "").all(), (
        "Hay valores vacíos en 'PrestacioNivell9Desc' al construir fact_demanda."
    )
    assert (fact_src["UPSolicitantCorregida"].astype(str).str.strip() != "").all(), (
        "Hay valores vacíos en 'UPSolicitantCorregida' al construir fact_demanda."
    )
    assert (fact_src["PrestacioEstatCodi"].astype(str).str.strip() != "").all(), (
        "Hay valores vacíos en 'PrestacioEstatCodi' al construir fact_demanda."
    )

    assert (fact_src["NumeroPrestacions"] >= 0).all(), (
        "Hay valores negativos en 'NumeroPrestacions'."
    )

    fact_src["Fecha"] = pd.to_datetime(
        fact_src["DataPrestacio"],
        errors="raise",
    ).dt.normalize()

    assert fact_src["Fecha"].notna().all(), (
        "Hay valores nulos en 'Fecha' tras convertir 'DataPrestacio'."
    )

    fact_src["FechaNatural"] = fact_src["Fecha"].dt.strftime("%Y-%m-%d")

    assert fact_src["FechaNatural"].notna().all(), (
        "Hay valores nulos en 'FechaNatural' al construir fact_demanda."
    )

    grain_columns = [
        "FechaNatural",
        "CentroTerritorial",
        "PrestacioNivell9Desc",
        "UPSolicitantCorregida",
        "PrestacioEstatCodi",
    ]

    fact = (
        fact_src
        .groupby(grain_columns, as_index=False, dropna=False)["NumeroPrestacions"]
        .sum()
        .sort_values(grain_columns, kind="stable")
        .reset_index(drop=True)
    )

    assert not fact.duplicated(subset=grain_columns).any(), (
        "Persisten duplicados en el grano natural diario de fact_demanda."
    )

    expected_columns = grain_columns + ["NumeroPrestacions"]
    assert fact.columns.tolist() == expected_columns, (
        "Las columnas finales de fact_demanda no coinciden con lo esperado. "
        f"Esperadas: {expected_columns}. "
        f"Obtenidas: {fact.columns.tolist()}"
    )

    return fact