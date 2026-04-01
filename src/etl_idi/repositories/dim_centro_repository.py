# src/etl_idi/repositories/dim_centro_repository.py
"""Acceso a dim_centro."""

from __future__ import annotations

import pandas as pd


def read_existing_dim_centro(connection, schema: str) -> pd.DataFrame:
    return connection.execute(f"SELECT * FROM {schema}.dim_centro").df()
