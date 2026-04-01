# src/etl_idi/db/transaction.py
"""Context manager de transacción para DuckDB."""

from __future__ import annotations

from contextlib import contextmanager


@contextmanager
def db_transaction(connection):
    connection.execute("BEGIN TRANSACTION")
    try:
        yield
    except Exception:
        connection.execute("ROLLBACK")
        raise
    else:
        connection.execute("COMMIT")
