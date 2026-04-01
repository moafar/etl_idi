# src/etl_idi/repositories/dim_estado_prestacion_repository.py
"""Acceso a dim_estado_prestacion."""

from __future__ import annotations

import pandas as pd


def read_existing_dim_estado_prestacion(connection, schema: str) -> pd.DataFrame:
    return connection.execute(f"SELECT * FROM {schema}.dim_estado_prestacion").df()
