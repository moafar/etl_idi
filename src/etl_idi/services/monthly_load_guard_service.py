# /home/rom/etl_idi/src/etl_idi/services/monthly_load_guard_service.py
"""Guardas de control previas a la carga mensual."""

from __future__ import annotations


def assert_month_not_loaded(
    month_exists: bool,
    anio_mes: str,
    fact_table_name: str,
) -> None:
    """Falla si el mes ya existe en la tabla de hechos indicada."""

    assert isinstance(month_exists, bool), "'month_exists' debe ser bool."
    assert isinstance(anio_mes, str) and anio_mes.strip(), "'anio_mes' debe ser un string no vacío."
    assert isinstance(fact_table_name, str) and fact_table_name.strip(), (
        "'fact_table_name' debe ser un string no vacío."
    )

    assert not month_exists, (
        f"El mes {anio_mes} ya existe en {fact_table_name}. "
        "La carga incremental normal no permite duplicar períodos."
    )


def assert_file_not_loaded(file_hash_exists: bool) -> None:
    """Falla si el hash del archivo fuente ya fue cargado previamente."""

    assert isinstance(file_hash_exists, bool), "'file_hash_exists' debe ser bool."
    assert not file_hash_exists, "La base fuente ya fue cargada anteriormente."