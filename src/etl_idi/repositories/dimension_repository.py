# /home/rom/etl_idi/src/etl_idi/repositories/dimension_repository.py
"""Operaciones genéricas de upsert para dimensiones en DuckDB."""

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
    """Valida que un valor sea una lista de strings no vacíos."""
    assert isinstance(values, list), (
        f"'{field_name}' debe ser list. Tipo recibido: {type(values).__name__}."
    )

    normalized_values: list[str] = []
    for index, value in enumerate(values):
        normalized_values.append(_assert_non_empty_str(value, f"{field_name}[{index}]"))

    return normalized_values


def _assert_dataframe_for_dimension(df: Any, natural_key_col: str) -> pd.DataFrame:
    """Valida que el dataframe de dimensión sea apto para persistencia."""
    assert isinstance(df, pd.DataFrame), (
        f"'df_dim' debe ser un pandas.DataFrame. Tipo recibido: {type(df).__name__}."
    )
    assert not df.empty, "La dimensión no puede persistirse porque el DataFrame está vacío."
    assert natural_key_col in df.columns, (
        f"No existe la columna de clave natural '{natural_key_col}' en la dimensión. "
        f"Columnas disponibles: {list(df.columns)}"
    )
    assert df[natural_key_col].notna().all(), (
        f"La clave natural '{natural_key_col}' contiene nulos."
    )

    duplicated_keys = df[df[natural_key_col].duplicated()][natural_key_col].tolist()
    assert not duplicated_keys, (
        f"La clave natural '{natural_key_col}' contiene duplicados: {duplicated_keys[:10]}"
    )

    return df.copy()


def _quote_identifier(identifier: str) -> str:
    """Escapa identificadores SQL de DuckDB."""
    identifier = _assert_non_empty_str(identifier, "identifier")
    return '"' + identifier.replace('"', '""') + '"'


def upsert_dimension_by_natural_key(
    connection,
    schema: str,
    table_name: str,
    df_dim: pd.DataFrame,
    natural_key_col: str,
    surrogate_key_col: str,
    attribute_cols: list[str],
) -> None:
    """Inserta miembros nuevos de una dimensión y conserva los existentes."""
    schema = _assert_non_empty_str(schema, "schema")
    table_name = _assert_non_empty_str(table_name, "table_name")
    natural_key_col = _assert_non_empty_str(natural_key_col, "natural_key_col")
    surrogate_key_col = _assert_non_empty_str(surrogate_key_col, "surrogate_key_col")
    attribute_cols = _assert_list_of_str(attribute_cols, "attribute_cols")

    df_dim = _assert_dataframe_for_dimension(df_dim, natural_key_col)

    missing_attribute_cols = [col for col in attribute_cols if col not in df_dim.columns]
    assert not missing_attribute_cols, (
        f"Faltan columnas de atributos requeridas en la dimensión: {missing_attribute_cols}. "
        f"Columnas disponibles: {list(df_dim.columns)}"
    )

    duplicated_payload_cols = [col for col in attribute_cols if col == natural_key_col]
    assert not duplicated_payload_cols, (
        f"'attribute_cols' no debe incluir la clave natural '{natural_key_col}'."
    )

    duplicated_surrogate_cols = [col for col in attribute_cols if col == surrogate_key_col]
    assert not duplicated_surrogate_cols, (
        f"'attribute_cols' no debe incluir la surrogate key '{surrogate_key_col}'."
    )

    # La surrogate key en memoria se ignora: la persistencia la resuelve contra DuckDB.
    ordered_incoming_cols = [natural_key_col, *attribute_cols]
    df_insert = df_dim.loc[:, ordered_incoming_cols].copy()

    temp_view_name = f"tmp_{table_name}_incoming_dim"
    connection.register(temp_view_name, df_insert)

    quoted_schema = _quote_identifier(schema)
    quoted_table = _quote_identifier(table_name)
    quoted_natural_key = _quote_identifier(natural_key_col)
    quoted_surrogate_key = _quote_identifier(surrogate_key_col)

    quoted_attribute_cols = [_quote_identifier(col) for col in attribute_cols]

    incoming_select_cols_sql = ", ".join(_quote_identifier(col) for col in ordered_incoming_cols)
    insert_columns_sql = ", ".join(
        [quoted_surrogate_key, quoted_natural_key, *quoted_attribute_cols]
    )

    if attribute_cols:
        new_members_select_attrs_sql = ", " + ", ".join(
            f"src.{_quote_identifier(col)}" for col in attribute_cols
        )
        numbered_members_select_attrs_sql = ", " + ", ".join(
            f"new_members.{_quote_identifier(col)}" for col in attribute_cols
        )
        final_select_attrs_sql = ", " + ", ".join(
            f"numbered_new_members.{_quote_identifier(col)}" for col in attribute_cols
        )
    else:
        new_members_select_attrs_sql = ""
        numbered_members_select_attrs_sql = ""
        final_select_attrs_sql = ""

    sql = f"""
    WITH max_key AS (
        SELECT COALESCE(MAX({quoted_surrogate_key}), 0) AS max_surrogate_key
        FROM {quoted_schema}.{quoted_table}
    ),
    incoming AS (
        SELECT {incoming_select_cols_sql}
        FROM {temp_view_name}
    ),
    new_members AS (
        SELECT
            src.{quoted_natural_key}
            {new_members_select_attrs_sql}
        FROM incoming AS src
        LEFT JOIN {quoted_schema}.{quoted_table} AS tgt
            ON src.{quoted_natural_key} = tgt.{quoted_natural_key}
        WHERE tgt.{quoted_natural_key} IS NULL
    ),
    numbered_new_members AS (
        SELECT
            ROW_NUMBER() OVER (ORDER BY new_members.{quoted_natural_key}) AS row_num,
            new_members.{quoted_natural_key}
            {numbered_members_select_attrs_sql}
        FROM new_members
    )
    INSERT INTO {quoted_schema}.{quoted_table} ({insert_columns_sql})
    SELECT
        max_key.max_surrogate_key + numbered_new_members.row_num AS {quoted_surrogate_key},
        numbered_new_members.{quoted_natural_key}
        {final_select_attrs_sql}
    FROM numbered_new_members
    CROSS JOIN max_key
    """

    try:
        connection.execute(sql)
    finally:
        connection.unregister(temp_view_name)