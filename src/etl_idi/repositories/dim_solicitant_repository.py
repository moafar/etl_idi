# src/etl_idi/repositories/dim_solicitant_repository.py
"""Acceso a dim_solicitant."""

from __future__ import annotations

import pandas as pd


def read_existing_dim_solicitant(connection, schema: str) -> pd.DataFrame:
    return connection.execute(f"SELECT * FROM {schema}.dim_solicitant").df()
