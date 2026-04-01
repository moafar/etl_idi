# /home/rom/etl_idi/src/etl_idi/scripts/init_dw.py
"""Inicializa el esquema DW ejecutando los DDL versionados."""

from __future__ import annotations

from pathlib import Path

from etl_idi.config.settings import load_settings
from etl_idi.db.duckdb_client import DuckDBClient
from etl_idi.db.sql_loader import load_sql


DDL_FILES_IN_ORDER = [
    "sql/ddl/create_schema.sql",
    "sql/ddl/create_dim_fecha.sql",
    "sql/ddl/create_dim_centro.sql",
    "sql/ddl/create_dim_prestacion.sql",
    "sql/ddl/create_dim_solicitant.sql",
    "sql/ddl/create_dim_estado_prestacion.sql",
    "sql/ddl/create_dim_maquina.sql",
    "sql/ddl/create_dim_paciente.sql",
    "sql/ddl/create_fact_demanda.sql",
    "sql/ddl/create_etl_load_control.sql",
    "sql/ddl/create_fact_actividad.sql",
    
]


def run_init_dw() -> None:
    """Ejecuta los DDL del data warehouse en el orden definido."""

    settings = load_settings()
    db_path = settings["paths"]["duckdb_path"]

    client = DuckDBClient(db_path)
    try:
        for ddl_path_str in DDL_FILES_IN_ORDER:
            ddl_path = Path(ddl_path_str)
            sql = load_sql(ddl_path)
            client.connection.execute(sql)
    finally:
        client.close()


if __name__ == "__main__":
    run_init_dw()