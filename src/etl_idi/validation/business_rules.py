# src/etl_idi/validation/business_rules.py
"""Reglas de negocio reutilizables para la PoC."""

from __future__ import annotations


def assert_single_month(anio_mes_values: list[str]) -> None:
    assert len(anio_mes_values) == 1, f"Se esperaba un único AnioMes y se detectaron: {anio_mes_values}"
