# src/etl_idi/validation/schema_checks.py
"""Checks genéricos de esquema."""

from __future__ import annotations


def assert_required_columns(df, required_columns, object_name: str) -> None:
    missing = [col for col in required_columns if col not in df.columns]
    assert not missing, f"Faltan columnas requeridas en {object_name}: {missing}"
