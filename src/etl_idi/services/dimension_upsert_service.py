# src/etl_idi/services/dimension_upsert_service.py
"""Servicio de upsert simple para dimensiones por clave natural."""

from __future__ import annotations

import pandas as pd


def identify_new_dimension_rows(existing_df: pd.DataFrame, incoming_df: pd.DataFrame, natural_key: str) -> pd.DataFrame:
    if existing_df.empty:
        return incoming_df.copy()
    existing_keys = set(existing_df[natural_key].tolist())
    return incoming_df.loc[~incoming_df[natural_key].isin(existing_keys)].copy()
