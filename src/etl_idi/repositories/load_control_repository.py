# /home/rom/etl_idi/src/etl_idi/repositories/load_control_repository.py
"""Acceso a tabla de control de cargas."""

from __future__ import annotations

from typing import Any


def _assert_non_empty_str(value: Any, field_name: str) -> str:
    """Valida que un valor obligatorio sea texto no vacío."""
    assert value is not None, f"'{field_name}' no puede ser None."
    assert isinstance(value, str), (
        f"'{field_name}' debe ser str. Tipo recibido: {type(value).__name__}."
    )

    normalized = value.strip()
    assert normalized != "", f"'{field_name}' no puede venir vacío."

    return normalized


def _assert_anio_mes(anio_mes: str) -> str:
    """Valida formato YYYYMM para AnioMes."""
    anio_mes = _assert_non_empty_str(anio_mes, "anio_mes")

    assert len(anio_mes) == 6 and anio_mes.isdigit(), (
        f"'anio_mes' debe venir en formato YYYYMM. Valor recibido: {anio_mes!r}"
    )

    return anio_mes


def file_hash_exists(connection, schema: str, file_hash: str) -> bool:
    """Indica si ya existe una carga exitosa previa para el hash informado."""
    schema = _assert_non_empty_str(schema, "schema")
    file_hash = _assert_non_empty_str(file_hash, "file_hash")

    sql = f"""
    SELECT COUNT(*)
    FROM {schema}.etl_load_control
    WHERE SourceFileHash = ?
      AND LoadStatus = 'SUCCESS'
    """

    result = connection.execute(sql, [file_hash]).fetchone()
    assert result is not None, "La consulta de verificación por hash no devolvió resultado."

    return result[0] > 0


def anio_mes_exists(connection, schema: str, process_name: str, anio_mes: str) -> bool:
    """Indica si ya existe una carga exitosa previa para el proceso y mes informados."""
    schema = _assert_non_empty_str(schema, "schema")
    process_name = _assert_non_empty_str(process_name, "process_name")
    anio_mes = _assert_anio_mes(anio_mes)

    sql = f"""
    SELECT COUNT(*)
    FROM {schema}.etl_load_control
    WHERE ProcessName = ?
      AND AnioMes = ?
      AND LoadStatus = 'SUCCESS'
    """

    result = connection.execute(sql, [process_name, anio_mes]).fetchone()
    assert result is not None, "La consulta de verificación por mes no devolvió resultado."

    return result[0] > 0


def insert_load_control_success(
    connection,
    schema: str,
    process_name: str,
    anio_mes: str,
    file_hash: str,
    input_file: str,
    sheet_name: str,
    run_id: str,
) -> None:
    """Inserta el registro de carga exitosa en etl_load_control."""
    schema = _assert_non_empty_str(schema, "schema")
    process_name = _assert_non_empty_str(process_name, "process_name")
    anio_mes = _assert_anio_mes(anio_mes)
    file_hash = _assert_non_empty_str(file_hash, "file_hash")
    input_file = _assert_non_empty_str(input_file, "input_file")
    sheet_name = _assert_non_empty_str(sheet_name, "sheet_name")
    run_id = _assert_non_empty_str(run_id, "run_id")

    sql = f"""
    INSERT INTO {schema}.etl_load_control (
        ProcessName,
        AnioMes,
        SourceFileHash,
        InputFile,
        SheetName,
        RunId,
        LoadStatus
    )
    VALUES (?, ?, ?, ?, ?, ?, 'SUCCESS')
    """

    connection.execute(
        sql,
        [process_name, anio_mes, file_hash, input_file, sheet_name, run_id],
    )