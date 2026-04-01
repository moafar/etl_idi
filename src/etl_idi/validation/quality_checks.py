# src/etl_idi/validation/quality_checks.py
"""Checks genéricos de calidad de datos."""

from __future__ import annotations


def assert_non_null(series, column_name: str) -> None:
    assert series.notna().all(), f"Hay valores nulos en '{column_name}'."


def assert_unique(series, column_name: str) -> None:
    assert series.is_unique, f"'{column_name}' no es única."
