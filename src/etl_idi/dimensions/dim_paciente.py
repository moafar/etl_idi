# src/etl_idi/dimensions/dim_paciente.py
"""Construye dim_paciente desde df_work con validaciones estrictas."""

from __future__ import annotations

import pandas as pd


def build_dim_paciente(df_work: pd.DataFrame) -> pd.DataFrame:
    """Construye dim_paciente con una fila por PacientNHC."""

    assert isinstance(df_work, pd.DataFrame), (
        "'df_work' debe ser un pandas.DataFrame."
    )
    assert df_work.shape[0] > 0, (
        "'df_work' está vacío."
    )
    assert df_work.shape[1] > 0, (
        "'df_work' no tiene columnas."
    )

    required_columns = ["PacientNHC"]
    missing_columns = [col for col in required_columns if col not in df_work.columns]
    assert not missing_columns, (
        "Faltan columnas requeridas en df_work para construir dim_paciente: "
        f"{missing_columns}"
    )

    df_src = df_work.loc[:, required_columns].copy()

    assert df_src["PacientNHC"].notna().all(), (
        "Hay valores nulos en 'PacientNHC' al construir dim_paciente."
    )
    assert (df_src["PacientNHC"].astype(str).str.strip() != "").all(), (
        "Hay valores vacíos en 'PacientNHC' al construir dim_paciente."
    )

    dim_paciente = (
        df_src
        .drop_duplicates()
        .sort_values(by=["PacientNHC"], kind="stable")
        .reset_index(drop=True)
    )

    dim_paciente.insert(0, "PacienteKey", range(1, len(dim_paciente) + 1))

    duplicated_natural_keys = dim_paciente.loc[
        dim_paciente["PacientNHC"].duplicated(),
        "PacientNHC",
    ].tolist()
    assert not duplicated_natural_keys, (
        "Se detectaron claves naturales duplicadas en dim_paciente: "
        f"{duplicated_natural_keys}"
    )

    expected_columns = [
        "PacienteKey",
        "PacientNHC",
    ]
    assert dim_paciente.columns.tolist() == expected_columns, (
        "Las columnas finales de dim_paciente no coinciden con lo esperado. "
        f"Esperadas: {expected_columns}. "
        f"Obtenidas: {dim_paciente.columns.tolist()}"
    )

    assert dim_paciente["PacienteKey"].is_unique, (
        "'PacienteKey' no es única en dim_paciente."
    )
    assert dim_paciente["PacientNHC"].is_unique, (
        "'PacientNHC' no es única en dim_paciente."
    )

    return dim_paciente