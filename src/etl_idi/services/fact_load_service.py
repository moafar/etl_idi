# src/etl_idi/services/fact_load_service.py
"""Servicio de carga incremental mensual del hecho DEMANDA."""

from __future__ import annotations

import pandas as pd


def validate_single_month_fact(dim_fecha_enriched_fact: pd.DataFrame) -> str:
    months = dim_fecha_enriched_fact["AnioMes"].drop_duplicates().tolist()
    assert len(months) == 1, f"La carga mensual debe contener un único AnioMes. Meses detectados: {months}"
    return str(months[0])
