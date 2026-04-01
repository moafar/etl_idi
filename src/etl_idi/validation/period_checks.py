# src/etl_idi/validation/period_checks.py
"""Validaciones y derivaciones reutilizables de período para datasets analíticos."""

from __future__ import annotations

import pandas as pd

from etl_idi.validation.business_rules import assert_single_month
from etl_idi.validation.schema_checks import assert_required_columns


def derive_single_anio_mes_from_df_work(df_work: pd.DataFrame) -> str:
    """Deriva y valida un único AnioMes desde DataPrestacio en df_work."""

    assert isinstance(df_work, pd.DataFrame), "'df_work' debe ser un DataFrame."
    assert not df_work.empty, "'df_work' no puede estar vacío."

    required_columns = ["DataPrestacio"]
    assert_required_columns(df_work, required_columns, "df_work")

    df_period = df_work.loc[:, required_columns].copy()

    assert df_period["DataPrestacio"].notna().all(), (
        "Hay nulos en 'DataPrestacio'."
    )

    fecha_series = pd.to_datetime(
        df_period["DataPrestacio"],
        errors="raise",
    ).dt.normalize()

    assert fecha_series.notna().all(), (
        "Hay valores nulos en la fecha normalizada derivada desde 'DataPrestacio'."
    )

    anio_mes_values = (
        fecha_series.dt.strftime("%Y%m")
        .drop_duplicates()
        .sort_values()
        .tolist()
    )

    assert_single_month(anio_mes_values)

    anio_mes = str(anio_mes_values[0])
    assert anio_mes.strip(), "El AnioMes derivado no puede ser vacío."

    return anio_mes