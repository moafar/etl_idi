# src/etl_idi/dimensions/dim_maquina.py
"""Construye dim_maquina desde df_work con validaciones estrictas."""

from __future__ import annotations

import pandas as pd

SIN_MAQUINA_CODI = "__SIN_MAQUINA__"
SIN_MAQUINA_DESCRIPCIO = "Sin máquina informada"


def build_dim_maquina(df_work: pd.DataFrame) -> pd.DataFrame:
    """Construye dim_maquina con una fila por MaquinaPrestacioCodi."""

    assert isinstance(df_work, pd.DataFrame), (
        "'df_work' debe ser un pandas.DataFrame."
    )
    assert df_work.shape[0] > 0, (
        "'df_work' está vacío."
    )
    assert df_work.shape[1] > 0, (
        "'df_work' no tiene columnas."
    )

    required_columns = [
        "MaquinaPrestacioCodi",
        "MaquinaDescripcio",
    ]
    missing_columns = [col for col in required_columns if col not in df_work.columns]
    assert not missing_columns, (
        "Faltan columnas requeridas en df_work para construir dim_maquina: "
        f"{missing_columns}"
    )

    df_src = df_work.loc[:, required_columns].copy()

    missing_machine_mask = (
        df_src["MaquinaPrestacioCodi"].isna()
        | (df_src["MaquinaPrestacioCodi"].astype(str).str.strip() == "")
    )

    df_src.loc[missing_machine_mask, "MaquinaPrestacioCodi"] = SIN_MAQUINA_CODI
    df_src.loc[missing_machine_mask, "MaquinaDescripcio"] = SIN_MAQUINA_DESCRIPCIO

    assert df_src["MaquinaPrestacioCodi"].notna().all(), (
        "Hay valores nulos en 'MaquinaPrestacioCodi' al construir dim_maquina."
    )
    assert df_src["MaquinaDescripcio"].notna().all(), (
        "Hay valores nulos en 'MaquinaDescripcio' al construir dim_maquina."
    )

    assert (df_src["MaquinaPrestacioCodi"].astype(str).str.strip() != "").all(), (
        "Hay valores vacíos en 'MaquinaPrestacioCodi' al construir dim_maquina."
    )
    assert (df_src["MaquinaDescripcio"].astype(str).str.strip() != "").all(), (
        "Hay valores vacíos en 'MaquinaDescripcio' al construir dim_maquina."
    )

    machine_attribute_counts = (
        df_src
        .drop_duplicates()
        .groupby("MaquinaPrestacioCodi")["MaquinaDescripcio"]
        .nunique(dropna=False)
    )

    inconsistent_machines = machine_attribute_counts.loc[machine_attribute_counts > 1]
    assert inconsistent_machines.empty, (
        "Hay valores de 'MaquinaPrestacioCodi' asociados a más de una "
        "'MaquinaDescripcio': "
        f"{inconsistent_machines.to_dict()}"
    )

    dim_maquina = (
        df_src
        .drop_duplicates()
        .sort_values(
            by=["MaquinaPrestacioCodi", "MaquinaDescripcio"],
            kind="stable",
        )
        .reset_index(drop=True)
    )

    dim_maquina.insert(0, "MaquinaKey", range(1, len(dim_maquina) + 1))

    duplicated_natural_keys = dim_maquina.loc[
        dim_maquina["MaquinaPrestacioCodi"].duplicated(),
        "MaquinaPrestacioCodi",
    ].tolist()
    assert not duplicated_natural_keys, (
        "Se detectaron claves naturales duplicadas en dim_maquina: "
        f"{duplicated_natural_keys}"
    )

    expected_columns = [
        "MaquinaKey",
        "MaquinaPrestacioCodi",
        "MaquinaDescripcio",
    ]
    assert dim_maquina.columns.tolist() == expected_columns, (
        "Las columnas finales de dim_maquina no coinciden con lo esperado. "
        f"Esperadas: {expected_columns}. "
        f"Obtenidas: {dim_maquina.columns.tolist()}"
    )

    assert dim_maquina["MaquinaKey"].is_unique, (
        "'MaquinaKey' no es única en dim_maquina."
    )
    assert dim_maquina["MaquinaPrestacioCodi"].is_unique, (
        "'MaquinaPrestacioCodi' no es única en dim_maquina."
    )

    return dim_maquina