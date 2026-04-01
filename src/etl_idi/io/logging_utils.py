# src/etl_idi/io/logging_utils.py
"""Utilidades para construir loggers con contexto de ejecución."""

from __future__ import annotations

import logging
from typing import Any


REQUIRED_LOG_CONTEXT_KEYS: tuple[str, ...] = (
    "run_id",
    "process_name",
    "input_file",
    "sheet_name",
    "anio_mes",
    "source_hash",
)


def build_log_context(
    *,
    run_id: str,
    process_name: str,
    input_file: str,
    sheet_name: str,
    anio_mes: str = "-",
    source_hash: str = "-",
) -> dict[str, Any]:
    """Construye y valida el contexto estándar de logging de una ejecución."""

    assert isinstance(run_id, str) and run_id.strip(), "'run_id' debe ser un string no vacío."
    assert isinstance(process_name, str) and process_name.strip(), "'process_name' debe ser un string no vacío."
    assert isinstance(input_file, str) and input_file.strip(), "'input_file' debe ser un string no vacío."
    assert isinstance(sheet_name, str) and sheet_name.strip(), "'sheet_name' debe ser un string no vacío."
    assert isinstance(anio_mes, str) and anio_mes.strip(), "'anio_mes' debe ser un string no vacío."
    assert isinstance(source_hash, str) and source_hash.strip(), "'source_hash' debe ser un string no vacío."

    context: dict[str, Any] = {
        "run_id": run_id.strip(),
        "process_name": process_name.strip(),
        "input_file": input_file.strip(),
        "sheet_name": sheet_name.strip(),
        "anio_mes": anio_mes.strip(),
        "source_hash": source_hash.strip(),
    }

    for key in REQUIRED_LOG_CONTEXT_KEYS:
        assert key in context, f"Falta la clave obligatoria de contexto: {key}"

    return context


def get_logger_adapter(logger_name: str, context: dict[str, Any]) -> logging.LoggerAdapter:
    """Crea un LoggerAdapter con validación estricta del contexto requerido."""

    assert isinstance(logger_name, str) and logger_name.strip(), "'logger_name' debe ser un string no vacío."
    assert isinstance(context, dict), "'context' debe ser un diccionario."

    for key in REQUIRED_LOG_CONTEXT_KEYS:
        assert key in context, f"Falta la clave obligatoria de contexto: {key}"
        assert isinstance(context[key], str), f"La clave '{key}' debe tener valor string."
        assert context[key].strip(), f"La clave '{key}' no puede ser vacía."

    base_logger = logging.getLogger(logger_name.strip())
    return logging.LoggerAdapter(base_logger, extra=context)


def update_logger_context(logger: logging.LoggerAdapter, **updates: str) -> None:
    """Actualiza claves existentes del contexto del LoggerAdapter con validación estricta."""

    assert isinstance(logger, logging.LoggerAdapter), "'logger' debe ser una instancia de LoggerAdapter."
    assert isinstance(logger.extra, dict), "El LoggerAdapter debe contener un contexto 'extra' tipo dict."
    assert updates, "Debe informarse al menos una clave a actualizar."

    for key, value in updates.items():
        assert key in REQUIRED_LOG_CONTEXT_KEYS, f"La clave '{key}' no forma parte del contexto permitido."
        assert isinstance(value, str), f"El valor de '{key}' debe ser string."
        assert value.strip(), f"El valor de '{key}' no puede ser vacío."
        logger.extra[key] = value.strip()


def set_anio_mes(logger: logging.LoggerAdapter, anio_mes: str) -> None:
    """Actualiza 'anio_mes' en el contexto del logger."""

    update_logger_context(logger, anio_mes=anio_mes)


def set_source_hash(logger: logging.LoggerAdapter, source_hash: str) -> None:
    """Actualiza 'source_hash' en el contexto del logger."""

    update_logger_context(logger, source_hash=source_hash)