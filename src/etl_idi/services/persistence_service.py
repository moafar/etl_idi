# /home/rom/etl_idi/src/etl_idi/services/persistence_service.py
"""Orquestación genérica de persistencia transaccional para datasets dimensionales."""

from __future__ import annotations

from typing import Any

import pandas as pd

from etl_idi.repositories.dimension_repository import upsert_dimension_by_natural_key
from etl_idi.repositories.fact_repository import (
    append_fact_rows_pre_resolved,
    append_fact_rows_resolving_dimension_keys,
)
from etl_idi.repositories.load_control_repository import insert_load_control_success


def _assert_non_empty_str(value: Any, field_name: str) -> str:
    """Valida que un valor obligatorio sea texto no vacío."""
    assert value is not None, f"'{field_name}' no puede ser None."
    assert isinstance(value, str), (
        f"'{field_name}' debe ser str. Tipo recibido: {type(value).__name__}."
    )

    normalized = value.strip()
    assert normalized != "", f"'{field_name}' no puede venir vacío."

    return normalized


def _assert_dataframe(value: Any, field_name: str) -> pd.DataFrame:
    """Valida que el objeto recibido sea un DataFrame no vacío."""
    assert isinstance(value, pd.DataFrame), (
        f"'{field_name}' debe ser pandas.DataFrame. "
        f"Tipo recibido: {type(value).__name__}."
    )
    assert not value.empty, f"'{field_name}' no puede estar vacío."

    return value


def _assert_dimension_specs(dimension_specs: Any) -> list[dict[str, Any]]:
    """Valida la estructura de especificaciones de dimensiones."""
    assert isinstance(dimension_specs, list), (
        f"'dimension_specs' debe ser list. "
        f"Tipo recibido: {type(dimension_specs).__name__}."
    )
    assert dimension_specs, "'dimension_specs' no puede estar vacío."

    validated_specs: list[dict[str, Any]] = []

    for index, spec in enumerate(dimension_specs):
        assert isinstance(spec, dict), (
            f"'dimension_specs[{index}]' debe ser dict. "
            f"Tipo recibido: {type(spec).__name__}."
        )

        required_keys = {
            "table_name",
            "df_dim",
            "natural_key_col",
            "surrogate_key_col",
            "attribute_cols",
        }
        missing_keys = required_keys - set(spec.keys())
        assert not missing_keys, (
            f"Faltan claves en 'dimension_specs[{index}]': {sorted(missing_keys)}."
        )

        table_name = _assert_non_empty_str(
            spec["table_name"],
            f"dimension_specs[{index}].table_name",
        )
        df_dim = _assert_dataframe(
            spec["df_dim"],
            f"dimension_specs[{index}].df_dim",
        )
        natural_key_col = _assert_non_empty_str(
            spec["natural_key_col"],
            f"dimension_specs[{index}].natural_key_col",
        )
        surrogate_key_col = _assert_non_empty_str(
            spec["surrogate_key_col"],
            f"dimension_specs[{index}].surrogate_key_col",
        )

        attribute_cols = spec["attribute_cols"]
        assert isinstance(attribute_cols, list), (
            f"'dimension_specs[{index}].attribute_cols' debe ser list. "
            f"Tipo recibido: {type(attribute_cols).__name__}."
        )

        normalized_attribute_cols: list[str] = []
        for attr_index, attribute_col in enumerate(attribute_cols):
            normalized_attribute_cols.append(
                _assert_non_empty_str(
                    attribute_col,
                    f"dimension_specs[{index}].attribute_cols[{attr_index}]",
                )
            )

        validated_specs.append(
            {
                "table_name": table_name,
                "df_dim": df_dim,
                "natural_key_col": natural_key_col,
                "surrogate_key_col": surrogate_key_col,
                "attribute_cols": normalized_attribute_cols,
            }
        )

    return validated_specs


def _assert_fact_spec(fact_spec: Any) -> dict[str, Any]:
    """Valida la estructura de especificación del hecho."""
    assert isinstance(fact_spec, dict), (
        f"'fact_spec' debe ser dict. Tipo recibido: {type(fact_spec).__name__}."
    )

    required_keys = {
        "table_name",
        "df_fact",
        "insert_cols",
        "fact_mode",
    }
    missing_keys = required_keys - set(fact_spec.keys())
    assert not missing_keys, f"Faltan claves en 'fact_spec': {sorted(missing_keys)}."

    table_name = _assert_non_empty_str(fact_spec["table_name"], "fact_spec.table_name")
    df_fact = _assert_dataframe(fact_spec["df_fact"], "fact_spec.df_fact")

    insert_cols = fact_spec["insert_cols"]
    assert isinstance(insert_cols, list), (
        f"'fact_spec.insert_cols' debe ser list. "
        f"Tipo recibido: {type(insert_cols).__name__}."
    )
    assert insert_cols, "'fact_spec.insert_cols' no puede estar vacío."

    normalized_insert_cols: list[str] = []
    for index, insert_col in enumerate(insert_cols):
        normalized_insert_cols.append(
            _assert_non_empty_str(insert_col, f"fact_spec.insert_cols[{index}]")
        )

    fact_mode = _assert_non_empty_str(fact_spec["fact_mode"], "fact_spec.fact_mode")
    assert fact_mode in {"resolve_keys", "pre_resolved"}, (
        "'fact_spec.fact_mode' debe ser 'resolve_keys' o 'pre_resolved'."
    )

    validated_fact_spec = {
        "table_name": table_name,
        "df_fact": df_fact,
        "insert_cols": normalized_insert_cols,
        "fact_mode": fact_mode,
    }

    if fact_mode == "resolve_keys":
        required_resolve_keys = {
            "measure_cols",
            "dimension_join_specs",
        }
        missing_resolve_keys = required_resolve_keys - set(fact_spec.keys())
        assert not missing_resolve_keys, (
            "Faltan claves obligatorias para 'fact_mode=resolve_keys' en "
            f"'fact_spec': {sorted(missing_resolve_keys)}."
        )

        measure_cols = fact_spec["measure_cols"]
        assert isinstance(measure_cols, list), (
            f"'fact_spec.measure_cols' debe ser list. "
            f"Tipo recibido: {type(measure_cols).__name__}."
        )
        assert measure_cols, "'fact_spec.measure_cols' no puede estar vacío."

        normalized_measure_cols: list[str] = []
        for index, measure_col in enumerate(measure_cols):
            normalized_measure_cols.append(
                _assert_non_empty_str(measure_col, f"fact_spec.measure_cols[{index}]")
            )

        dimension_join_specs = fact_spec["dimension_join_specs"]
        assert isinstance(dimension_join_specs, list), (
            f"'fact_spec.dimension_join_specs' debe ser list. "
            f"Tipo recibido: {type(dimension_join_specs).__name__}."
        )
        assert dimension_join_specs, "'fact_spec.dimension_join_specs' no puede estar vacío."

        validated_dimension_join_specs: list[dict[str, str]] = []
        required_join_keys = {
            "dimension_table",
            "fact_join_col",
            "dimension_join_col",
            "dimension_key_col",
        }

        for index, spec in enumerate(dimension_join_specs):
            assert isinstance(spec, dict), (
                f"'fact_spec.dimension_join_specs[{index}]' debe ser dict. "
                f"Tipo recibido: {type(spec).__name__}."
            )

            missing_join_keys = required_join_keys - set(spec.keys())
            assert not missing_join_keys, (
                "Faltan claves en "
                f"'fact_spec.dimension_join_specs[{index}]': {sorted(missing_join_keys)}."
            )

            validated_dimension_join_specs.append(
                {
                    "dimension_table": _assert_non_empty_str(
                        spec["dimension_table"],
                        f"fact_spec.dimension_join_specs[{index}].dimension_table",
                    ),
                    "fact_join_col": _assert_non_empty_str(
                        spec["fact_join_col"],
                        f"fact_spec.dimension_join_specs[{index}].fact_join_col",
                    ),
                    "dimension_join_col": _assert_non_empty_str(
                        spec["dimension_join_col"],
                        f"fact_spec.dimension_join_specs[{index}].dimension_join_col",
                    ),
                    "dimension_key_col": _assert_non_empty_str(
                        spec["dimension_key_col"],
                        f"fact_spec.dimension_join_specs[{index}].dimension_key_col",
                    ),
                }
            )

        validated_fact_spec["measure_cols"] = normalized_measure_cols
        validated_fact_spec["dimension_join_specs"] = validated_dimension_join_specs

    return validated_fact_spec


def persist_dataset_transactional(
    connection,
    dw_schema: str,
    process_name: str,
    anio_mes: str,
    file_hash: str,
    input_file: str,
    sheet_name: str,
    run_id: str,
    dimension_specs: list[dict[str, Any]],
    fact_spec: dict[str, Any],
) -> None:
    """Persiste dimensiones, hecho y control de carga en una sola transacción."""
    dw_schema = _assert_non_empty_str(dw_schema, "dw_schema")
    process_name = _assert_non_empty_str(process_name, "process_name")
    anio_mes = _assert_non_empty_str(anio_mes, "anio_mes")
    file_hash = _assert_non_empty_str(file_hash, "file_hash")
    input_file = _assert_non_empty_str(input_file, "input_file")
    sheet_name = _assert_non_empty_str(sheet_name, "sheet_name")
    run_id = _assert_non_empty_str(run_id, "run_id")

    dimension_specs = _assert_dimension_specs(dimension_specs)
    fact_spec = _assert_fact_spec(fact_spec)

    connection.execute("BEGIN TRANSACTION")

    try:
        for spec in dimension_specs:
            upsert_dimension_by_natural_key(
                connection=connection,
                schema=dw_schema,
                table_name=spec["table_name"],
                df_dim=spec["df_dim"],
                natural_key_col=spec["natural_key_col"],
                surrogate_key_col=spec["surrogate_key_col"],
                attribute_cols=spec["attribute_cols"],
            )

        if fact_spec["fact_mode"] == "resolve_keys":
            append_fact_rows_resolving_dimension_keys(
                connection=connection,
                schema=dw_schema,
                table_name=fact_spec["table_name"],
                df_fact=fact_spec["df_fact"],
                insert_cols=fact_spec["insert_cols"],
                measure_cols=fact_spec["measure_cols"],
                dimension_join_specs=fact_spec["dimension_join_specs"],
            )
        elif fact_spec["fact_mode"] == "pre_resolved":
            append_fact_rows_pre_resolved(
                connection=connection,
                schema=dw_schema,
                table_name=fact_spec["table_name"],
                df_fact=fact_spec["df_fact"],
                insert_cols=fact_spec["insert_cols"],
            )
        else:
            raise AssertionError(
                f"Modo de persistencia de hecho no soportado: {fact_spec['fact_mode']}"
            )

        insert_load_control_success(
            connection=connection,
            schema=dw_schema,
            process_name=process_name,
            anio_mes=anio_mes,
            file_hash=file_hash,
            input_file=input_file,
            sheet_name=sheet_name,
            run_id=run_id,
        )

        connection.execute("COMMIT")

    except Exception:
        connection.execute("ROLLBACK")
        raise