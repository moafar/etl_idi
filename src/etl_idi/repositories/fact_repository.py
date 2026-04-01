# /home/rom/etl_idi/src/etl_idi/repositories/fact_repository.py
"""Operaciones de persistencia append para tablas de hechos."""

from __future__ import annotations

from typing import Any

import pandas as pd


def _assert_non_empty_str(value: Any, field_name: str) -> str:
    """Valida que un valor obligatorio sea texto no vacío."""
    assert value is not None, f"'{field_name}' no puede ser None."
    assert isinstance(value, str), (
        f"'{field_name}' debe ser str. Tipo recibido: {type(value).__name__}."
    )

    normalized = value.strip()
    assert normalized != "", f"'{field_name}' no puede venir vacío."

    return normalized


def _assert_list_of_str(values: Any, field_name: str) -> list[str]:
    """Valida que una lista obligatoria exista y no esté vacía."""
    assert isinstance(values, list), (
        f"'{field_name}' debe ser list. Tipo recibido: {type(values).__name__}."
    )
    assert values, f"'{field_name}' no puede estar vacío."

    normalized_values: list[str] = []
    for index, value in enumerate(values):
        normalized_values.append(_assert_non_empty_str(value, f"{field_name}[{index}]"))

    return normalized_values


def _quote_identifier(identifier: str) -> str:
    """Escapa identificadores SQL de DuckDB."""
    identifier = _assert_non_empty_str(identifier, "identifier")
    return '"' + identifier.replace('"', '""') + '"'


def _assert_fact_dataframe(df_fact: Any) -> pd.DataFrame:
    """Valida que el dataframe del hecho sea apto para persistencia."""
    assert isinstance(df_fact, pd.DataFrame), (
        f"'df_fact' debe ser un pandas.DataFrame. Tipo recibido: {type(df_fact).__name__}."
    )
    assert not df_fact.empty, "El DataFrame de hechos está vacío y no puede persistirse."
    return df_fact.copy()


def _assert_dimension_join_specs(dimension_join_specs: Any) -> list[dict[str, str]]:
    """Valida la especificación de joins entre hecho natural y dimensiones persistidas."""
    assert isinstance(dimension_join_specs, list), (
        f"'dimension_join_specs' debe ser list. Tipo recibido: {type(dimension_join_specs).__name__}."
    )
    assert dimension_join_specs, "'dimension_join_specs' no puede estar vacío."

    validated_specs: list[dict[str, str]] = []

    required_keys = {
        "dimension_table",
        "fact_join_col",
        "dimension_join_col",
        "dimension_key_col",
    }

    for index, spec in enumerate(dimension_join_specs):
        assert isinstance(spec, dict), (
            f"'dimension_join_specs[{index}]' debe ser dict. "
            f"Tipo recibido: {type(spec).__name__}."
        )

        missing_keys = required_keys - set(spec.keys())
        assert not missing_keys, (
            f"Faltan claves en 'dimension_join_specs[{index}]': {sorted(missing_keys)}."
        )

        validated_specs.append(
            {
                "dimension_table": _assert_non_empty_str(
                    spec["dimension_table"],
                    f"dimension_join_specs[{index}].dimension_table",
                ),
                "fact_join_col": _assert_non_empty_str(
                    spec["fact_join_col"],
                    f"dimension_join_specs[{index}].fact_join_col",
                ),
                "dimension_join_col": _assert_non_empty_str(
                    spec["dimension_join_col"],
                    f"dimension_join_specs[{index}].dimension_join_col",
                ),
                "dimension_key_col": _assert_non_empty_str(
                    spec["dimension_key_col"],
                    f"dimension_join_specs[{index}].dimension_key_col",
                ),
            }
        )

    return validated_specs


def append_fact_rows_resolving_dimension_keys(
    connection,
    schema: str,
    table_name: str,
    df_fact: pd.DataFrame,
    insert_cols: list[str],
    measure_cols: list[str],
    dimension_join_specs: list[dict[str, str]],
) -> None:
    """Resuelve surrogate keys contra dimensiones persistidas y hace append del hecho."""
    schema = _assert_non_empty_str(schema, "schema")
    table_name = _assert_non_empty_str(table_name, "table_name")
    insert_cols = _assert_list_of_str(insert_cols, "insert_cols")
    measure_cols = _assert_list_of_str(measure_cols, "measure_cols")
    dimension_join_specs = _assert_dimension_join_specs(dimension_join_specs)

    df_fact = _assert_fact_dataframe(df_fact)

    expected_fact_input_cols = set(measure_cols)
    for spec in dimension_join_specs:
        expected_fact_input_cols.add(spec["fact_join_col"])

    missing_fact_cols = [col for col in expected_fact_input_cols if col not in df_fact.columns]
    assert not missing_fact_cols, (
        f"Faltan columnas requeridas en el hecho natural: {missing_fact_cols}. "
        f"Columnas disponibles: {list(df_fact.columns)}"
    )

    null_fact_cols = [col for col in expected_fact_input_cols if df_fact[col].isna().any()]
    assert not null_fact_cols, (
        f"Hay nulos en columnas obligatorias del hecho natural: {null_fact_cols}."
    )

    duplicated_insert_cols = [col for col in measure_cols if col in insert_cols and col not in measure_cols]
    assert not duplicated_insert_cols, (
        f"Configuración inconsistente en columnas de inserción: {duplicated_insert_cols}"
    )

    temp_view_name = f"tmp_{table_name}_incoming_fact"
    connection.register(temp_view_name, df_fact)

    quoted_schema = _quote_identifier(schema)
    quoted_table = _quote_identifier(table_name)

    join_sql_parts: list[str] = []
    select_sql_parts: list[str] = []

    resolved_key_cols: list[str] = []

    for index, spec in enumerate(dimension_join_specs, start=1):
        dim_alias = f"d{index}"
        quoted_dim_table = _quote_identifier(spec["dimension_table"])
        quoted_fact_join_col = _quote_identifier(spec["fact_join_col"])
        quoted_dim_join_col = _quote_identifier(spec["dimension_join_col"])
        quoted_dim_key_col = _quote_identifier(spec["dimension_key_col"])

        join_sql_parts.append(
            f"""
            LEFT JOIN {quoted_schema}.{quoted_dim_table} AS {dim_alias}
                ON src.{quoted_fact_join_col} = {dim_alias}.{quoted_dim_join_col}
            """
        )
        select_sql_parts.append(
            f'{dim_alias}.{quoted_dim_key_col} AS {quoted_dim_key_col}'
        )
        resolved_key_cols.append(spec["dimension_key_col"])

    for measure_col in measure_cols:
        quoted_measure_col = _quote_identifier(measure_col)
        select_sql_parts.append(f"src.{quoted_measure_col}")

    unresolved_checks = []
    for spec in dimension_join_specs:
        unresolved_checks.append(
            f"{_quote_identifier(spec['dimension_key_col'])} IS NULL"
        )

    unresolved_where_sql = " OR ".join(unresolved_checks)

    resolved_cte_sql = ",\n            ".join(select_sql_parts)
    joins_sql = "\n".join(join_sql_parts)

    validation_sql = f"""
    WITH resolved_fact AS (
        SELECT
            {resolved_cte_sql}
        FROM {temp_view_name} AS src
        {joins_sql}
    )
    SELECT COUNT(*)
    FROM resolved_fact
    WHERE {unresolved_where_sql}
    """

    insert_columns_sql = ", ".join(_quote_identifier(col) for col in insert_cols)

    final_select_cols: list[str] = []
    for insert_col in insert_cols:
        quoted_insert_col = _quote_identifier(insert_col)
        final_select_cols.append(f"resolved_fact.{quoted_insert_col}")

    final_select_sql = ", ".join(final_select_cols)

    insert_sql = f"""
    WITH resolved_fact AS (
        SELECT
            {resolved_cte_sql}
        FROM {temp_view_name} AS src
        {joins_sql}
    )
    INSERT INTO {quoted_schema}.{quoted_table} ({insert_columns_sql})
    SELECT {final_select_sql}
    FROM resolved_fact
    """

    try:
        unresolved_count = connection.execute(validation_sql).fetchone()[0]
        assert unresolved_count == 0, (
            "No se pudieron resolver todas las surrogate keys del hecho contra las "
            f"dimensiones persistidas. Filas no resueltas: {unresolved_count}."
        )

        connection.execute(insert_sql)
    finally:
        connection.unregister(temp_view_name)


def append_fact_rows_pre_resolved(
    connection,
    schema: str,
    table_name: str,
    df_fact: pd.DataFrame,
    insert_cols: list[str],
) -> None:
    """Hace append de un hecho cuyas claves de dimensión ya vienen resueltas."""
    schema = _assert_non_empty_str(schema, "schema")
    table_name = _assert_non_empty_str(table_name, "table_name")
    insert_cols = _assert_list_of_str(insert_cols, "insert_cols")

    df_fact = _assert_fact_dataframe(df_fact)

    missing_fact_cols = [col for col in insert_cols if col not in df_fact.columns]
    assert not missing_fact_cols, (
        f"Faltan columnas requeridas para insertar el hecho pre-resuelto: {missing_fact_cols}. "
        f"Columnas disponibles: {list(df_fact.columns)}"
    )

    null_fact_cols = [col for col in insert_cols if df_fact[col].isna().any()]
    assert not null_fact_cols, (
        f"Hay nulos en columnas obligatorias del hecho pre-resuelto: {null_fact_cols}."
    )

    df_to_insert = df_fact.loc[:, insert_cols].copy()

    temp_view_name = f"tmp_{table_name}_incoming_fact_preresolved"
    connection.register(temp_view_name, df_to_insert)

    quoted_schema = _quote_identifier(schema)
    quoted_table = _quote_identifier(table_name)
    insert_columns_sql = ", ".join(_quote_identifier(col) for col in insert_cols)
    select_columns_sql = ", ".join(f"src.{_quote_identifier(col)}" for col in insert_cols)

    insert_sql = f"""
    INSERT INTO {quoted_schema}.{quoted_table} ({insert_columns_sql})
    SELECT {select_columns_sql}
    FROM {temp_view_name} AS src
    """

    try:
        connection.execute(insert_sql)
    finally:
        connection.unregister(temp_view_name)