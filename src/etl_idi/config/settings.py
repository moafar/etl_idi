# src/etl_idi/config/settings.py
"""Carga configuración centralizada desde YAML y variables de entorno."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml


def load_settings(settings_path: str | None = None) -> dict[str, Any]:
    resolved_path = settings_path or os.getenv("ETL_IDI_SETTINGS_PATH", "configs/settings.yaml")
    path = Path(resolved_path)
    if not path.exists():
        raise FileNotFoundError(f"No existe el archivo de settings: {path}")

    with path.open("r", encoding="utf-8") as fh:
        settings = yaml.safe_load(fh)

    if not isinstance(settings, dict):
        raise ValueError("El archivo de settings no contiene un objeto YAML válido.")

    return settings
