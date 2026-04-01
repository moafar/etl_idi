# src/etl_idi/dimensions/dim_solicitant.py
"""Construye dim_solicitant compartida desde df_work con validaciones estrictas."""

from __future__ import annotations

import pandas as pd


def build_dim_solicitant(df_work: pd.DataFrame) -> pd.DataFrame:
    """Construye dim_solicitant con grano una fila por UPSolicitantCorregida."""

    assert isinstance(df_work, pd.DataFrame), "'df_work' debe ser un DataFrame."
    assert not df_work.empty, "'df_work' no puede estar vacío."

    required_columns = [
        "UpSolicitantCorregida",
        "UpSolicitantEntitatCorregida",
        "ResumSolicitant",
    ]
    missing_columns = [col for col in required_columns if col not in df_work.columns]

    assert not missing_columns, (
        "Faltan columnas requeridas en df_work para construir dim_solicitant: "
        f"{missing_columns}"
    )

    df_solicitant_src = df_work.loc[:, required_columns].copy()

    assert df_solicitant_src["UpSolicitantCorregida"].notna().all(), (
        "Hay valores nulos en 'UpSolicitantCorregida' al construir dim_solicitant."
    )
    assert df_solicitant_src["UpSolicitantEntitatCorregida"].notna().all(), (
        "Hay valores nulos en 'UpSolicitantEntitatCorregida' al construir dim_solicitant."
    )
    assert df_solicitant_src["ResumSolicitant"].notna().all(), (
        "Hay valores nulos en 'ResumSolicitant' al construir dim_solicitant."
    )

    assert (df_solicitant_src["UpSolicitantCorregida"].astype(str).str.strip() != "").all(), (
        "Hay valores vacíos en 'UpSolicitantCorregida' al construir dim_solicitant."
    )
    assert (df_solicitant_src["UpSolicitantEntitatCorregida"].astype(str).str.strip() != "").all(), (
        "Hay valores vacíos en 'UpSolicitantEntitatCorregida' al construir dim_solicitant."
    )
    assert (df_solicitant_src["ResumSolicitant"].astype(str).str.strip() != "").all(), (
        "Hay valores vacíos en 'ResumSolicitant' al construir dim_solicitant."
    )

    entity_per_up = (
        df_solicitant_src
        .drop_duplicates()
        .groupby("UpSolicitantCorregida", dropna=False)["UpSolicitantEntitatCorregida"]
        .nunique(dropna=False)
    )

    conflicting_up_entity = entity_per_up[entity_per_up > 1]

    assert conflicting_up_entity.empty, (
        "Una misma 'UpSolicitantCorregida' aparece asociada a más de una "
        "'UpSolicitantEntitatCorregida'. Casos conflictivos: "
        f"{conflicting_up_entity.index.tolist()[:10]}"
    )

    resum_per_up = (
        df_solicitant_src
        .drop_duplicates()
        .groupby("UpSolicitantCorregida", dropna=False)["ResumSolicitant"]
        .nunique(dropna=False)
    )

    conflicting_up_resum = resum_per_up[resum_per_up > 1]

    assert conflicting_up_resum.empty, (
        "Una misma 'UpSolicitantCorregida' aparece asociada a más de un "
        "'ResumSolicitant'. Casos conflictivos: "
        f"{conflicting_up_resum.index.tolist()[:10]}"
    )

    dim_solicitant = (
        df_solicitant_src
        .drop_duplicates()
        .sort_values(
            by=[
                "UpSolicitantCorregida",
                "UpSolicitantEntitatCorregida",
                "ResumSolicitant",
            ],
            kind="stable",
        )
        .reset_index(drop=True)
    )

    dim_solicitant = dim_solicitant.rename(columns={
        "UpSolicitantCorregida": "UPSolicitantCorregida",
        "UpSolicitantEntitatCorregida": "UPSolicitantEntitatCorregida",
        "ResumSolicitant": "ResumSolicitant",
    })

    dim_solicitant.insert(0, "SolicitantKey", range(1, len(dim_solicitant) + 1))

    expected_columns = [
        "SolicitantKey",
        "UPSolicitantCorregida",
        "UPSolicitantEntitatCorregida",
        "ResumSolicitant",
    ]

    assert dim_solicitant.columns.tolist() == expected_columns, (
        "Las columnas finales de dim_solicitant no coinciden con lo esperado. "
        f"Esperadas: {expected_columns}. "
        f"Obtenidas: {dim_solicitant.columns.tolist()}"
    )

    assert dim_solicitant["SolicitantKey"].is_unique, (
        "'SolicitantKey' no es única en dim_solicitant."
    )
    assert dim_solicitant["UPSolicitantCorregida"].is_unique, (
        "'UPSolicitantCorregida' no es única en dim_solicitant."
    )

    return dim_solicitant