# /home/rom/etl_idi/src/etl_idi/facts/fact_actividad.py
"""Construye FactActividad resolviendo claves de dimensión con validaciones estrictas."""

from __future__ import annotations

import pandas as pd

from etl_idi.dimensions.dim_maquina import SIN_MAQUINA_CODI


def build_fact_actividad(
    df_work: pd.DataFrame,
    dim_fecha: pd.DataFrame,
    dim_centro: pd.DataFrame,
    dim_prestacion: pd.DataFrame,
    dim_solicitant: pd.DataFrame,
    dim_maquina: pd.DataFrame,
    dim_paciente: pd.DataFrame,
) -> pd.DataFrame:
    """Construye fact_actividad al grano evento acordado."""

    assert isinstance(df_work, pd.DataFrame), (
        "'df_work' debe ser un pandas.DataFrame."
    )

    required_df_work_columns = [
        "FechaNatural",
        "HoraPrestacio",
        "CentroTerritorial",
        "UPSolicitantCorregida",
        "PrestacioNivell9Desc",
        "MaquinaPrestacioCodi",
        "PacientNHC",
        "NumeroPrestacions",
    ]
    missing_df_work_columns = [
        col for col in required_df_work_columns
        if col not in df_work.columns
    ]
    assert not missing_df_work_columns, (
        "Faltan columnas requeridas en df_work para construir fact_actividad: "
        f"{missing_df_work_columns}"
    )

    required_dim_objects = {
        "dim_fecha": dim_fecha,
        "dim_centro": dim_centro,
        "dim_prestacion": dim_prestacion,
        "dim_solicitant": dim_solicitant,
        "dim_maquina": dim_maquina,
        "dim_paciente": dim_paciente,
    }

    for dim_name, dim_df in required_dim_objects.items():
        assert isinstance(dim_df, pd.DataFrame), (
            f"'{dim_name}' debe ser un pandas.DataFrame."
        )
        assert dim_df.shape[0] > 0, (
            f"'{dim_name}' está vacío."
        )
        assert dim_df.shape[1] > 0, (
            f"'{dim_name}' no tiene columnas."
        )

    fact_src = df_work.loc[:, required_df_work_columns].copy()

    missing_machine_mask = (
        fact_src["MaquinaPrestacioCodi"].isna()
        | (fact_src["MaquinaPrestacioCodi"].astype(str).str.strip() == "")
    )

    fact_src.loc[missing_machine_mask, "MaquinaPrestacioCodi"] = SIN_MAQUINA_CODI

    for col in required_df_work_columns:
        if col == "MaquinaPrestacioCodi":
            continue

        assert fact_src[col].notna().all(), (
            f"Hay valores nulos en '{col}' al construir fact_actividad."
        )

    assert (fact_src["HoraPrestacio"].astype(str).str.strip() != "").all(), (
        "Hay valores vacíos en 'HoraPrestacio' al construir fact_actividad."
    )
    assert (fact_src["CentroTerritorial"].astype(str).str.strip() != "").all(), (
        "Hay valores vacíos en 'CentroTerritorial' al construir fact_actividad."
    )
    assert (fact_src["UPSolicitantCorregida"].astype(str).str.strip() != "").all(), (
        "Hay valores vacíos en 'UPSolicitantCorregida' al construir fact_actividad."
    )
    assert (fact_src["PrestacioNivell9Desc"].astype(str).str.strip() != "").all(), (
        "Hay valores vacíos en 'PrestacioNivell9Desc' al construir fact_actividad."
    )
    assert (fact_src["PacientNHC"].astype(str).str.strip() != "").all(), (
        "Hay valores vacíos en 'PacientNHC' al construir fact_actividad."
    )

    assert (fact_src["NumeroPrestacions"] >= 0).all(), (
        "Hay valores negativos en 'NumeroPrestacions' al construir fact_actividad."
    )

    fact_enriched = fact_src.merge(
        dim_fecha[["FechaKey", "FechaNatural"]],
        on="FechaNatural",
        how="left",
        validate="many_to_one",
    )
    assert fact_enriched["FechaKey"].notna().all(), (
        "No se pudo resolver 'FechaKey' para todos los registros de fact_actividad."
    )

    fact_enriched = fact_enriched.merge(
        dim_centro[["CentroKey", "CentroTerritorial"]],
        on="CentroTerritorial",
        how="left",
        validate="many_to_one",
    )
    assert fact_enriched["CentroKey"].notna().all(), (
        "No se pudo resolver 'CentroKey' para todos los registros de fact_actividad."
    )

    fact_enriched = fact_enriched.merge(
        dim_prestacion[["PrestacionKey", "PrestacioNivell9Desc"]],
        on="PrestacioNivell9Desc",
        how="left",
        validate="many_to_one",
    )
    assert fact_enriched["PrestacionKey"].notna().all(), (
        "No se pudo resolver 'PrestacionKey' para todos los registros de fact_actividad."
    )

    fact_enriched["PacientNHC"] = fact_enriched["PacientNHC"].astype(str).str.strip()

    dim_paciente_for_join = dim_paciente[["PacienteKey", "PacientNHC"]].copy()
    dim_paciente_for_join["PacientNHC"] = (
        dim_paciente_for_join["PacientNHC"].astype(str).str.strip()
    )

    fact_enriched = fact_enriched.merge(
        dim_paciente_for_join,
        on="PacientNHC",
        how="left",
        validate="many_to_one",
    )
    assert fact_enriched["PacienteKey"].notna().all(), (
        "No se pudo resolver 'PacienteKey' para todos los registros de fact_actividad."
    )

    fact_enriched = fact_enriched.merge(
        dim_solicitant[["SolicitantKey", "UPSolicitantCorregida"]],
        on="UPSolicitantCorregida",
        how="left",
        validate="many_to_one",
    )
    assert fact_enriched["SolicitantKey"].notna().all(), (
        "No se pudo resolver 'SolicitantKey' para todos los registros de fact_actividad."
    )

    fact_enriched = fact_enriched.merge(
        dim_maquina[["MaquinaKey", "MaquinaPrestacioCodi"]],
        on="MaquinaPrestacioCodi",
        how="left",
        validate="many_to_one",
    )
    assert fact_enriched["MaquinaKey"].notna().all(), (
        "No se pudo resolver 'MaquinaKey' para todos los registros de fact_actividad."
    )

    fact_actividad = fact_enriched.loc[
        :,
        [
            "FechaKey",
            "HoraPrestacio",
            "CentroKey",
            "SolicitantKey",
            "PrestacionKey",
            "MaquinaKey",
            "PacienteKey",
            "NumeroPrestacions",
        ],
    ].copy()

    expected_columns = [
        "FechaKey",
        "HoraPrestacio",
        "CentroKey",
        "SolicitantKey",
        "PrestacionKey",
        "MaquinaKey",
        "PacienteKey",
        "NumeroPrestacions",
    ]
    assert fact_actividad.columns.tolist() == expected_columns, (
        "Las columnas finales de fact_actividad no coinciden con lo esperado. "
        f"Esperadas: {expected_columns}. "
        f"Obtenidas: {fact_actividad.columns.tolist()}"
    )

    for col in expected_columns:
        assert fact_actividad[col].notna().all(), (
            f"Hay valores nulos en '{col}' tras construir fact_actividad."
        )

    duplicated_grain = fact_actividad.duplicated(
        subset=[
            "FechaKey",
            "HoraPrestacio",
            "CentroKey",
            "SolicitantKey",
            "PrestacionKey",
            "MaquinaKey",
            "PacienteKey",
        ],
        keep=False,
    )
    assert not duplicated_grain.any(), (
        "Existen duplicados en el grano de fact_actividad tras resolver claves."
    )

    return fact_actividad