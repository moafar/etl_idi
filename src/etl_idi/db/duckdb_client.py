# src/etl_idi/db/duckdb_client.py
"""Cliente simple de DuckDB para la PoC."""

from __future__ import annotations

from pathlib import Path

import duckdb


class DuckDBClient:
    def __init__(self, db_path: str | Path) -> None:
        self.db_path = str(db_path)
        self.connection = duckdb.connect(self.db_path)

    def execute(self, sql: str, params: tuple | None = None):
        return self.connection.execute(sql, params or ())

    def close(self) -> None:
        self.connection.close()
