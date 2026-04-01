# src/etl_idi/io/xlsx_reader.py
"""Lectura genérica y estricta de archivos XLSX."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd


def read_xlsx(
    input_file: str | Path,
    *,
    sheet_name: str | int = 0,
    header: int | list[int] | None = 0,
    usecols: str | list[int] | list[str] | None = None,
    dtype: dict[str, Any] | None = None,
) -> pd.DataFrame:
    """Lee un archivo XLSX con parámetros explícitos y validación estricta."""

    path = Path(input_file)
    assert path.exists(), f"No existe el archivo XLSX: {path}"
    assert path.is_file(), f"La ruta no es un archivo válido: {path}"

    df = pd.read_excel(
        path,
        sheet_name=sheet_name,
        header=header,
        usecols=usecols,
        dtype=dtype,
        engine="openpyxl",
    )

    assert isinstance(df, pd.DataFrame), "La lectura del XLSX no devolvió un DataFrame."
    assert not df.empty, f"El XLSX no contiene filas de datos: {path}"
    assert df.shape[1] > 0, f"El XLSX no contiene columnas: {path}"

    return df