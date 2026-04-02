# /home/rom/etl_idi/src/etl_idi/validation/fact_demanda_checks.py
"""Validaciones de estructura, grano y reconciliación para fact_demanda a grano natural diario."""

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


def _validate_reconciliation_report_natural(
    *,
    source_df: pd.DataFrame,
    source_group_col: str,
    fact_df: pd.DataFrame,
    fact_group_col: str,
    report_name: str,
) -> None:
    """Reconcilia NumeroPrestacions entre df_work y fact_demanda natural por una columna de negocio."""

    _assert_required_columns(
        source_df,
        [source_group_col, "NumeroPrestacions"],
        "df_work",
    )
    _assert_required_columns(
        fact_df,
        [fact_group_col, "NumeroPrestacions"],
        "fact_demanda",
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
        f"El reporte por {report_name} no cuadra entre df_work y fact_demanda. "
        f"Casos con diferencia: "
        f"{report_compare.loc[report_compare['Diferencia'] != 0].to_dict(orient='records')}"
    )


def validate_fact_demanda_structure_and_grain(
    *,
    fact_demanda: pd.DataFrame,
) -> None:
    """Valida estructura, nulos y unicidad del grano natural diario de fact_demanda."""

    assert isinstance(fact_demanda, pd.DataFrame), "'fact_demanda' debe ser un DataFrame."
    assert not fact_demanda.empty, "'fact_demanda' no puede estar vacío."

    grain_columns = [
        "FechaNatural",
        "CentroTerritorial",
        "PrestacioNivell9Desc",
        "UPSolicitantCorregida",
        "PrestacioEstatCodi",
    ]
    expected_columns = grain_columns + ["NumeroPrestacions"]

    _assert_required_columns(fact_demanda, expected_columns, "fact_demanda")

    assert fact_demanda.columns.tolist() == expected_columns, (
        "Las columnas finales de fact_demanda no coinciden con lo esperado. "
        f"Esperadas: {expected_columns}. "
        f"Obtenidas: {fact_demanda.columns.tolist()}"
    )

    for col in expected_columns:
        assert fact_demanda[col].notna().all(), (
            f"Hay valores nulos en '{col}' tras construir fact_demanda."
        )

    assert (fact_demanda["NumeroPrestacions"] >= 0).all(), (
        "Hay valores negativos en 'NumeroPrestacions' tras construir fact_demanda."
    )

    duplicated_grain = fact_demanda.duplicated(
        subset=grain_columns,
        keep=False,
    )

    assert not duplicated_grain.any(), (
        "Persisten duplicados en el grano natural diario de fact_demanda tras la agregación."
    )


def validate_fact_demanda_total(
    *,
    df_work: pd.DataFrame,
    fact_demanda: pd.DataFrame,
) -> None:
    """Reconcilia la suma total de NumeroPrestacions entre df_work y fact_demanda."""

    _assert_required_columns(df_work, ["NumeroPrestacions"], "df_work")
    _assert_required_columns(fact_demanda, ["NumeroPrestacions"], "fact_demanda")

    total_df_work = df_work["NumeroPrestacions"].sum()
    total_fact_demanda = fact_demanda["NumeroPrestacions"].sum()

    assert total_df_work == total_fact_demanda, (
        "La suma de 'NumeroPrestacions' no cuadra entre df_work y fact_demanda. "
        f"df_work={total_df_work}, fact_demanda={total_fact_demanda}"
    )


def validate_fact_demanda_by_centro_territorial(
    *,
    df_work: pd.DataFrame,
    fact_demanda: pd.DataFrame,
) -> None:
    """Compara el total de NumeroPrestacions por CentroTerritorial."""

    _validate_reconciliation_report_natural(
        source_df=df_work,
        source_group_col="CentroTerritorial",
        fact_df=fact_demanda,
        fact_group_col="CentroTerritorial",
        report_name="CentroTerritorial",
    )


def validate_fact_demanda_by_prestacio_nivell9_desc(
    *,
    df_work: pd.DataFrame,
    fact_demanda: pd.DataFrame,
) -> None:
    """Compara el total de NumeroPrestacions por PrestacioNivell9Desc."""

    _validate_reconciliation_report_natural(
        source_df=df_work,
        source_group_col="PrestacioNivell9Desc",
        fact_df=fact_demanda,
        fact_group_col="PrestacioNivell9Desc",
        report_name="PrestacioNivell9Desc",
    )


def validate_fact_demanda_by_up_solicitant_corregida(
    *,
    df_work: pd.DataFrame,
    fact_demanda: pd.DataFrame,
) -> None:
    """Compara el total de NumeroPrestacions por UPSolicitantCorregida."""

    _validate_reconciliation_report_natural(
        source_df=df_work,
        source_group_col="UPSolicitantCorregida",
        fact_df=fact_demanda,
        fact_group_col="UPSolicitantCorregida",
        report_name="UPSolicitantCorregida",
    )


def validate_fact_demanda_by_prestacio_estat_codi(
    *,
    df_work: pd.DataFrame,
    fact_demanda: pd.DataFrame,
) -> None:
    """Compara el total de NumeroPrestacions por PrestacioEstatCodi."""

    _validate_reconciliation_report_natural(
        source_df=df_work,
        source_group_col="PrestacioEstatCodi",
        fact_df=fact_demanda,
        fact_group_col="PrestacioEstatCodi",
        report_name="PrestacioEstatCodi",
    )


def validate_fact_demanda_all(
    *,
    df_work: pd.DataFrame,
    fact_demanda: pd.DataFrame,
) -> None:
    """Ejecuta las validaciones del hecho natural de demanda."""

    validate_fact_demanda_structure_and_grain(
        fact_demanda=fact_demanda,
    )
    validate_fact_demanda_total(
        df_work=df_work,
        fact_demanda=fact_demanda,
    )
    validate_fact_demanda_by_centro_territorial(
        df_work=df_work,
        fact_demanda=fact_demanda,
    )
    validate_fact_demanda_by_prestacio_nivell9_desc(
        df_work=df_work,
        fact_demanda=fact_demanda,
    )
    validate_fact_demanda_by_up_solicitant_corregida(
        df_work=df_work,
        fact_demanda=fact_demanda,
    )
    validate_fact_demanda_by_prestacio_estat_codi(
        df_work=df_work,
        fact_demanda=fact_demanda,
    )