# scripts/init_duckdb.py
"""Inicializa DuckDB ejecutando los DDL en orden controlado."""

from __future__ import annotations

from pathlib import Path

from etl_idi.config.settings import load_settings
from etl_idi.db.duckdb_client import DuckDBClient


def load_sql(path: Path) -> str:
    """Carga el contenido SQL de un archivo."""
    assert path.exists(), f"No existe el archivo SQL: {path}"
    assert path.is_file(), f"La ruta no es un archivo SQL válido: {path}"
    return path.read_text(encoding="utf-8")


def main() -> None:
    """Inicializa esquema y tablas base en DuckDB."""

    settings = load_settings()
    db_path = settings["paths"]["duckdb_path"]
    ddl_dir = Path("sql/ddl")

    assert ddl_dir.exists(), f"No existe el directorio DDL: {ddl_dir}"
    assert ddl_dir.is_dir(), f"La ruta DDL no es un directorio válido: {ddl_dir}"

    schema_file = ddl_dir / "create_schema.sql"
    other_sql_files = sorted(
        path
        for path in ddl_dir.glob("*.sql")
        if path.name != "create_schema.sql"
    )

    client = DuckDBClient(db_path)
    try:
        client.execute(load_sql(schema_file))

        for sql_file in other_sql_files:
            client.execute(load_sql(sql_file))
    finally:
        client.close()


if __name__ == "__main__":
    main()