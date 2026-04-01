# src/etl_idi/repositories/dim_fecha_repository.py
"""Acceso a dim_fecha."""

from __future__ import annotations

import pandas as pd


def read_existing_dim_fecha(connection, schema: str) -> pd.DataFrame:
    return connection.execute(f"SELECT * FROM {schema}.dim_fecha").df()
