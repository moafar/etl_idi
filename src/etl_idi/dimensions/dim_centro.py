# src/etl_idi/dimensions/dim_centro.py
"""Construye dim_centro compartida desde CentroTerritorial con validaciones estrictas."""

from __future__ import annotations

import pandas as pd


CATALOGO_CENTRO_TERRITORIAL = {
    "IDI Barcelona",
    "IDI Girona",
    "IDI Lleida",
    "IDI Metropolitana Nord",
    "IDI Metropolitana Sud",
    "IDI Tarragona",
    "IDI Terres de l'Ebre",
    "IDI Vall d'Hebron",
}


def build_dim_centro(df_work: pd.DataFrame) -> pd.DataFrame:
    """Construye dim_centro con una fila por CentroTerritorial."""

    assert isinstance(df_work, pd.DataFrame), "'df_work' debe ser un DataFrame."
    assert not df_work.empty, "'df_work' no puede estar vacío."

    required_columns = ["CentroTerritorial"]
    missing_required_columns = [
        col for col in required_columns
        if col not in df_work.columns
    ]

    assert not missing_required_columns, (
        "Faltan columnas requeridas para construir dim_centro: "
        f"{missing_required_columns}"
    )

    df_centro_src = df_work.loc[:, ["CentroTerritorial"]].copy()

    assert df_centro_src["CentroTerritorial"].notna().all(), (
        "Hay valores nulos en 'CentroTerritorial' al construir dim_centro."
    )
    assert (df_centro_src["CentroTerritorial"].astype(str).str.strip() != "").all(), (
        "Hay valores vacíos en 'CentroTerritorial' al construir dim_centro."
    )

    invalid_values = sorted(
        set(df_centro_src["CentroTerritorial"].astype(str).str.strip())
        - CATALOGO_CENTRO_TERRITORIAL
    )
    assert not invalid_values, (
        "Se encontraron valores de 'CentroTerritorial' fuera del catálogo válido: "
        f"{invalid_values}"
    )

    dim_centro = (
        df_centro_src
        .assign(
            CentroTerritorial=df_centro_src["CentroTerritorial"].astype(str).str.strip()
        )
        .drop_duplicates()
        .sort_values(["CentroTerritorial"], kind="stable")
        .reset_index(drop=True)
    )

    dim_centro.insert(0, "CentroKey", range(1, len(dim_centro) + 1))

    duplicated_centros = dim_centro.loc[
        dim_centro["CentroTerritorial"].duplicated(),
        "CentroTerritorial",
    ].tolist()

    assert not duplicated_centros, (
        "Se detectaron valores duplicados de 'CentroTerritorial' en dim_centro: "
        f"{duplicated_centros}"
    )

    expected_columns = ["CentroKey", "CentroTerritorial"]
    assert list(dim_centro.columns) == expected_columns, (
        "El esquema final de dim_centro no coincide con el esperado."
    )

    return dim_centro