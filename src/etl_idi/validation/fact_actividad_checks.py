# /home/rom/etl_idi/src/etl_idi/validation/fact_actividad_checks.py
"""Validaciones de estructura, grano y reconciliación para fact_actividad con claves ya resueltas."""

from __future__ import annotations

import pandas as pd


def _assert_required_columns(
    df: pd.DataFrame,
    required_columns: list[str],
    df_name: str,
) -> None:
    """Valida que un DataFrame contenga todas las columnas requeridas."""

    assert isinstance(df, pd.DataFrame), f"'{df_name}' debe ser un DataFrame."

    missing_columns = [col for col in required_columns if col not in df.columns]
    assert not missing_columns, (
        f"Faltan columnas requeridas en {df_name}: {missing_columns}"
    )


def _validate_reconciliation_report(
    *,
    source_df: pd.DataFrame,
    source_group_col: str,
    fact_df: pd.DataFrame,
    fact_group_col: str,
    report_name: str,
) -> None:
    """Reconcilia NumeroPrestacions entre df_work y fact_actividad por una columna de negocio."""

    _assert_required_columns(
        source_df,
        [source_group_col, "NumeroPrestacions"],
        "df_work",
    )
    _assert_required_columns(
        fact_df,
        [fact_group_col, "NumeroPrestacions"],
        "fact_actividad_enriched",
    )

    report_source = (
        source_df
        .groupby(source_group_col, as_index=False, dropna=False)["NumeroPrestacions"]
        .sum()
        .rename(columns={"NumeroPrestacions": "NumeroPrestacions_source"})
        .sort_values(by=source_group_col)
        .reset_index(drop=True)
    )

    report_fact = (
        fact_df
        .groupby(fact_group_col, as_index=False, dropna=False)["NumeroPrestacions"]
        .sum()
        .rename(columns={"NumeroPrestacions": "NumeroPrestacions_fact"})
        .sort_values(by=fact_group_col)
        .reset_index(drop=True)
    )

    report_compare = report_source.merge(
        report_fact,
        left_on=source_group_col,
        right_on=fact_group_col,
        how="outer",
        validate="one_to_one",
    )

    if source_group_col != fact_group_col:
        assert source_group_col in report_compare.columns, (
            f"No existe la columna '{source_group_col}' en el reporte comparado."
        )
        assert fact_group_col in report_compare.columns, (
            f"No existe la columna '{fact_group_col}' en el reporte comparado."
        )

        report_compare[source_group_col] = report_compare[source_group_col].fillna(
            report_compare[fact_group_col]
        )
        report_compare = report_compare.drop(columns=[fact_group_col])

    report_compare["NumeroPrestacions_source"] = (
        report_compare["NumeroPrestacions_source"].fillna(0)
    )
    report_compare["NumeroPrestacions_fact"] = (
        report_compare["NumeroPrestacions_fact"].fillna(0)
    )
    report_compare["Diferencia"] = (
        report_compare["NumeroPrestacions_source"]
        - report_compare["NumeroPrestacions_fact"]
    )

    report_compare = (
        report_compare
        .sort_values(
            by=["Diferencia", source_group_col],
            ascending=[False, True],
        )
        .reset_index(drop=True)
    )

    assert (report_compare["Diferencia"] == 0).all(), (
        f"El reporte por {report_name} no cuadra entre df_work y fact_actividad. "
        f"Casos con diferencia: "
        f"{report_compare.loc[report_compare['Diferencia'] != 0].to_dict(orient='records')}"
    )


def _build_fact_actividad_enriched_for_checks(
    *,
    fact_actividad: pd.DataFrame,
    dim_fecha: pd.DataFrame,
    dim_centro: pd.DataFrame,
    dim_prestacion: pd.DataFrame,
    dim_solicitant: pd.DataFrame,
    dim_maquina: pd.DataFrame,
    dim_paciente: pd.DataFrame,
) -> pd.DataFrame:
    """Enriquece fact_actividad con claves naturales para reconciliaciones de validación."""

    _assert_required_columns(
        fact_actividad,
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
        "fact_actividad",
    )

    _assert_required_columns(
        dim_fecha,
        ["FechaKey", "FechaNatural"],
        "dim_fecha",
    )
    _assert_required_columns(
        dim_centro,
        ["CentroKey", "CentroTerritorial"],
        "dim_centro",
    )
    _assert_required_columns(
        dim_prestacion,
        ["PrestacionKey", "PrestacioNivell9Desc"],
        "dim_prestacion",
    )
    _assert_required_columns(
        dim_solicitant,
        ["SolicitantKey", "UPSolicitantCorregida"],
        "dim_solicitant",
    )
    _assert_required_columns(
        dim_maquina,
        ["MaquinaKey", "MaquinaPrestacioCodi"],
        "dim_maquina",
    )
    _assert_required_columns(
        dim_paciente,
        ["PacienteKey", "PacientNHC"],
        "dim_paciente",
    )

    fact_enriched = fact_actividad.copy()

    fact_enriched = fact_enriched.merge(
        dim_fecha[["FechaKey", "FechaNatural"]],
        on="FechaKey",
        how="left",
        validate="many_to_one",
    )
    fact_enriched = fact_enriched.merge(
        dim_centro[["CentroKey", "CentroTerritorial"]],
        on="CentroKey",
        how="left",
        validate="many_to_one",
    )
    fact_enriched = fact_enriched.merge(
        dim_prestacion[["PrestacionKey", "PrestacioNivell9Desc"]],
        on="PrestacionKey",
        how="left",
        validate="many_to_one",
    )
    fact_enriched = fact_enriched.merge(
        dim_solicitant[["SolicitantKey", "UPSolicitantCorregida"]],
        on="SolicitantKey",
        how="left",
        validate="many_to_one",
    )
    fact_enriched = fact_enriched.merge(
        dim_maquina[["MaquinaKey", "MaquinaPrestacioCodi"]],
        on="MaquinaKey",
        how="left",
        validate="many_to_one",
    )
    fact_enriched = fact_enriched.merge(
        dim_paciente[["PacienteKey", "PacientNHC"]],
        on="PacienteKey",
        how="left",
        validate="many_to_one",
    )

    required_enriched_columns = [
        "FechaNatural",
        "HoraPrestacio",
        "CentroTerritorial",
        "UPSolicitantCorregida",
        "PrestacioNivell9Desc",
        "MaquinaPrestacioCodi",
        "PacientNHC",
        "NumeroPrestacions",
    ]
    for col in required_enriched_columns:
        assert fact_enriched[col].notna().all(), (
            f"No se pudo enriquecer '{col}' en fact_actividad para validación."
        )

    return fact_enriched


def validate_fact_actividad_structure_and_grain(
    *,
    fact_actividad: pd.DataFrame,
) -> None:
    """Valida estructura, nulos y unicidad del grano de fact_actividad."""

    assert isinstance(fact_actividad, pd.DataFrame), (
        "'fact_actividad' debe ser un DataFrame."
    )
    assert not fact_actividad.empty, "'fact_actividad' no puede estar vacío."

    grain_columns = [
        "FechaKey",
        "HoraPrestacio",
        "CentroKey",
        "SolicitantKey",
        "PrestacionKey",
        "MaquinaKey",
        "PacienteKey",
    ]
    expected_columns = grain_columns + ["NumeroPrestacions"]

    _assert_required_columns(fact_actividad, expected_columns, "fact_actividad")

    assert fact_actividad.columns.tolist() == expected_columns, (
        "Las columnas finales de fact_actividad no coinciden con lo esperado. "
        f"Esperadas: {expected_columns}. "
        f"Obtenidas: {fact_actividad.columns.tolist()}"
    )

    for col in expected_columns:
        assert fact_actividad[col].notna().all(), (
            f"Hay valores nulos en '{col}' tras construir fact_actividad."
        )

    assert (fact_actividad["NumeroPrestacions"] >= 0).all(), (
        "Hay valores negativos en 'NumeroPrestacions' tras construir fact_actividad."
    )

    duplicated_grain = fact_actividad.duplicated(
        subset=grain_columns,
        keep=False,
    )

    assert not duplicated_grain.any(), (
        "Persisten duplicados en el grano de fact_actividad tras resolver claves."
    )


def validate_fact_actividad_total(
    *,
    df_work: pd.DataFrame,
    fact_actividad: pd.DataFrame,
) -> None:
    """Reconcilia la suma total de NumeroPrestacions entre df_work y fact_actividad."""

    _assert_required_columns(df_work, ["NumeroPrestacions"], "df_work")
    _assert_required_columns(fact_actividad, ["NumeroPrestacions"], "fact_actividad")

    total_df_work = df_work["NumeroPrestacions"].sum()
    total_fact_actividad = fact_actividad["NumeroPrestacions"].sum()

    assert total_df_work == total_fact_actividad, (
        "La suma de 'NumeroPrestacions' no cuadra entre df_work y fact_actividad. "
        f"df_work={total_df_work}, fact_actividad={total_fact_actividad}"
    )


def validate_fact_actividad_by_centro_territorial(
    *,
    df_work: pd.DataFrame,
    fact_actividad: pd.DataFrame,
    dim_fecha: pd.DataFrame,
    dim_centro: pd.DataFrame,
    dim_prestacion: pd.DataFrame,
    dim_solicitant: pd.DataFrame,
    dim_maquina: pd.DataFrame,
    dim_paciente: pd.DataFrame,
) -> None:
    """Compara el total de NumeroPrestacions por CentroTerritorial."""

    fact_enriched = _build_fact_actividad_enriched_for_checks(
        fact_actividad=fact_actividad,
        dim_fecha=dim_fecha,
        dim_centro=dim_centro,
        dim_prestacion=dim_prestacion,
        dim_solicitant=dim_solicitant,
        dim_maquina=dim_maquina,
        dim_paciente=dim_paciente,
    )

    _validate_reconciliation_report(
        source_df=df_work,
        source_group_col="CentroTerritorial",
        fact_df=fact_enriched,
        fact_group_col="CentroTerritorial",
        report_name="CentroTerritorial",
    )


def validate_fact_actividad_by_prestacio_nivell9_desc(
    *,
    df_work: pd.DataFrame,
    fact_actividad: pd.DataFrame,
    dim_fecha: pd.DataFrame,
    dim_centro: pd.DataFrame,
    dim_prestacion: pd.DataFrame,
    dim_solicitant: pd.DataFrame,
    dim_maquina: pd.DataFrame,
    dim_paciente: pd.DataFrame,
) -> None:
    """Compara el total de NumeroPrestacions por PrestacioNivell9Desc."""

    fact_enriched = _build_fact_actividad_enriched_for_checks(
        fact_actividad=fact_actividad,
        dim_fecha=dim_fecha,
        dim_centro=dim_centro,
        dim_prestacion=dim_prestacion,
        dim_solicitant=dim_solicitant,
        dim_maquina=dim_maquina,
        dim_paciente=dim_paciente,
    )

    _validate_reconciliation_report(
        source_df=df_work,
        source_group_col="PrestacioNivell9Desc",
        fact_df=fact_enriched,
        fact_group_col="PrestacioNivell9Desc",
        report_name="PrestacioNivell9Desc",
    )


def validate_fact_actividad_by_up_solicitant_corregida(
    *,
    df_work: pd.DataFrame,
    fact_actividad: pd.DataFrame,
    dim_fecha: pd.DataFrame,
    dim_centro: pd.DataFrame,
    dim_prestacion: pd.DataFrame,
    dim_solicitant: pd.DataFrame,
    dim_maquina: pd.DataFrame,
    dim_paciente: pd.DataFrame,
) -> None:
    """Compara el total de NumeroPrestacions por UPSolicitantCorregida."""

    fact_enriched = _build_fact_actividad_enriched_for_checks(
        fact_actividad=fact_actividad,
        dim_fecha=dim_fecha,
        dim_centro=dim_centro,
        dim_prestacion=dim_prestacion,
        dim_solicitant=dim_solicitant,
        dim_maquina=dim_maquina,
        dim_paciente=dim_paciente,
    )

    _validate_reconciliation_report(
        source_df=df_work,
        source_group_col="UPSolicitantCorregida",
        fact_df=fact_enriched,
        fact_group_col="UPSolicitantCorregida",
        report_name="UPSolicitantCorregida",
    )


def validate_fact_actividad_by_fecha_natural(
    *,
    df_work: pd.DataFrame,
    fact_actividad: pd.DataFrame,
    dim_fecha: pd.DataFrame,
    dim_centro: pd.DataFrame,
    dim_prestacion: pd.DataFrame,
    dim_solicitant: pd.DataFrame,
    dim_maquina: pd.DataFrame,
    dim_paciente: pd.DataFrame,
) -> None:
    """Compara el total de NumeroPrestacions por FechaNatural."""

    fact_enriched = _build_fact_actividad_enriched_for_checks(
        fact_actividad=fact_actividad,
        dim_fecha=dim_fecha,
        dim_centro=dim_centro,
        dim_prestacion=dim_prestacion,
        dim_solicitant=dim_solicitant,
        dim_maquina=dim_maquina,
        dim_paciente=dim_paciente,
    )

    _validate_reconciliation_report(
        source_df=df_work,
        source_group_col="FechaNatural",
        fact_df=fact_enriched,
        fact_group_col="FechaNatural",
        report_name="FechaNatural",
    )


def validate_fact_actividad_all(
    *,
    df_work: pd.DataFrame,
    fact_actividad: pd.DataFrame,
    dim_fecha: pd.DataFrame,
    dim_centro: pd.DataFrame,
    dim_prestacion: pd.DataFrame,
    dim_solicitant: pd.DataFrame,
    dim_maquina: pd.DataFrame,
    dim_paciente: pd.DataFrame,
) -> None:
    """Ejecuta las validaciones del hecho resuelto de actividad."""

    validate_fact_actividad_structure_and_grain(
        fact_actividad=fact_actividad,
    )
    validate_fact_actividad_total(
        df_work=df_work,
        fact_actividad=fact_actividad,
    )
    validate_fact_actividad_by_fecha_natural(
        df_work=df_work,
        fact_actividad=fact_actividad,
        dim_fecha=dim_fecha,
        dim_centro=dim_centro,
        dim_prestacion=dim_prestacion,
        dim_solicitant=dim_solicitant,
        dim_maquina=dim_maquina,
        dim_paciente=dim_paciente,
    )
    validate_fact_actividad_by_centro_territorial(
        df_work=df_work,
        fact_actividad=fact_actividad,
        dim_fecha=dim_fecha,
        dim_centro=dim_centro,
        dim_prestacion=dim_prestacion,
        dim_solicitant=dim_solicitant,
        dim_maquina=dim_maquina,
        dim_paciente=dim_paciente,
    )
    validate_fact_actividad_by_prestacio_nivell9_desc(
        df_work=df_work,
        fact_actividad=fact_actividad,
        dim_fecha=dim_fecha,
        dim_centro=dim_centro,
        dim_prestacion=dim_prestacion,
        dim_solicitant=dim_solicitant,
        dim_maquina=dim_maquina,
        dim_paciente=dim_paciente,
    )
    validate_fact_actividad_by_up_solicitant_corregida(
        df_work=df_work,
        fact_actividad=fact_actividad,
        dim_fecha=dim_fecha,
        dim_centro=dim_centro,
        dim_prestacion=dim_prestacion,
        dim_solicitant=dim_solicitant,
        dim_maquina=dim_maquina,
        dim_paciente=dim_paciente,
    )