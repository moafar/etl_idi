# /home/rom/etl_idi/src/etl_idi/repositories/fact_demanda_repository.py
"""Acceso a tablas de hechos con comprobación de existencia mensual vía dim_fecha."""

from __future__ import annotations


def month_exists_for_fact_table(
    connection,
    schema: str,
    fact_table_name: str,
    anio_mes: str,
) -> bool:
    """Comprueba si existe al menos una fila del mes indicado en la tabla de hechos informada."""

    assert connection is not None, "'connection' no puede ser None."
    assert isinstance(schema, str) and schema.strip(), "'schema' debe ser un string no vacío."
    assert isinstance(fact_table_name, str) and fact_table_name.strip(), (
        "'fact_table_name' debe ser un string no vacío."
    )
    assert isinstance(anio_mes, str) and anio_mes.strip(), "'anio_mes' debe ser un string no vacío."

    sql = f"""
    SELECT COUNT(*)
    FROM {schema}.{fact_table_name} f
    JOIN {schema}.dim_fecha df ON f.FechaKey = df.FechaKey
    WHERE df.AnioMes = ?
    """

    return connection.execute(sql, [anio_mes]).fetchone()[0] > 0


def month_exists(connection, schema: str, anio_mes: str) -> bool:
    """Mantiene compatibilidad con DEMANDA comprobando el mes en fact_demanda."""

    return month_exists_for_fact_table(
        connection=connection,
        schema=schema,
        fact_table_name="fact_demanda",
        anio_mes=anio_mes,
    )