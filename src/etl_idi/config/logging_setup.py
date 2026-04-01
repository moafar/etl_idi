# src/etl_idi/config/logging_setup.py
"""Inicializa logging desde YAML con fichero por ejecución y contexto por defecto."""

from __future__ import annotations

import logging
import logging.config
import os
from copy import deepcopy
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml


DEFAULT_LOG_CONTEXT: dict[str, str] = {
    "run_id": "-",
    "process_name": "-",
    "input_file": "-",
    "sheet_name": "-",
    "anio_mes": "-",
    "source_hash": "-",
}


class DefaultContextFilter(logging.Filter):
    """Inyecta claves de contexto por defecto si aún no existen en el LogRecord."""

    def filter(self, record: logging.LogRecord) -> bool:
        for key, default_value in DEFAULT_LOG_CONTEXT.items():
            if not hasattr(record, key):
                setattr(record, key, default_value)
        return True


def _load_logging_config(logging_path: str | None = None) -> dict[str, Any]:
    """Carga el YAML de logging y valida su estructura base."""

    resolved_path = logging_path or os.getenv("ETL_IDI_LOGGING_PATH", "configs/logging.yaml")
    path = Path(resolved_path)

    assert path.exists(), f"No existe el archivo de logging: {path}"
    assert path.is_file(), f"La ruta de logging no es un archivo válido: {path}"

    with path.open("r", encoding="utf-8") as fh:
        config = yaml.safe_load(fh)

    assert isinstance(config, dict), "El archivo de logging no contiene un objeto YAML válido."
    assert "handlers" in config, "La configuración de logging debe contener 'handlers'."
    assert "root" in config, "La configuración de logging debe contener 'root'."

    return config


def _build_log_file_path(log_file_dir: str | Path, process_name: str, run_id: str) -> Path:
    """Construye la ruta del fichero de log por ejecución."""

    log_dir = Path(log_file_dir)
    log_dir.mkdir(parents=True, exist_ok=True)

    assert process_name.strip(), "'process_name' no puede ser vacío."
    assert run_id.strip(), "'run_id' no puede ser vacío."

    return log_dir / f"{process_name}_{run_id}.log"


def setup_logging(
    *,
    process_name: str,
    run_id: str | None = None,
    logging_path: str | None = None,
    log_file_dir: str | Path = "logs",
) -> str:
    """Inicializa logging con fichero por ejecución y devuelve el run_id efectivo."""

    assert isinstance(process_name, str) and process_name.strip(), "'process_name' debe ser un string no vacío."

    effective_run_id = run_id or datetime.now().strftime("%Y%m%d_%H%M%S")
    assert isinstance(effective_run_id, str) and effective_run_id.strip(), "'run_id' debe ser un string no vacío."

    config = deepcopy(_load_logging_config(logging_path=logging_path))

    log_file_path = _build_log_file_path(
        log_file_dir=log_file_dir,
        process_name=process_name.strip(),
        run_id=effective_run_id,
    )

    handlers = config["handlers"]
    assert isinstance(handlers, dict), "'handlers' debe ser un diccionario en logging.yaml."
    assert "file" in handlers, "La configuración de logging debe definir el handler 'file'."

    handlers["file"]["filename"] = str(log_file_path)

    logging.config.dictConfig(config)

    context_filter = DefaultContextFilter()

    root_logger = logging.getLogger()
    for handler in root_logger.handlers:
        handler.addFilter(context_filter)

    logging.getLogger(__name__).info(
        "Logging inicializado.",
        extra={
            "run_id": effective_run_id,
            "process_name": process_name.strip(),
        },
    )

    return effective_run_id