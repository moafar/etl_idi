# src/etl_idi/repositories/base.py
"""Funciones comunes para repositories simples."""

from __future__ import annotations

import pandas as pd


def fetch_df(connection, sql: str, params: tuple | None = None) -> pd.DataFrame:
    return connection.execute(sql, params or ()).df()
