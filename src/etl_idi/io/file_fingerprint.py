# src/etl_idi/io/file_fingerprint.py
"""Calcula huellas de archivos fuente para control de carga."""

from __future__ import annotations

import hashlib
from pathlib import Path


def sha256_file(file_path: str | Path) -> str:
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"No existe el archivo para hash: {path}")

    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(8192), b""):
            digest.update(chunk)
    return digest.hexdigest()
