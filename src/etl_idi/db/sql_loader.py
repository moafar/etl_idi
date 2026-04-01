# src/etl_idi/db/sql_loader.py
"""Carga SQL desde archivos."""

from __future__ import annotations

from pathlib import Path


def load_sql(sql_path: str | Path) -> str:
    path = Path(sql_path)
    if not path.exists():
        raise FileNotFoundError(f"No existe el archivo SQL: {path}")
    return path.read_text(encoding="utf-8")
