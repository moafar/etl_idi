# /home/rom/etl_idi/src/etl_idi/transforms/actividad_work.py
"""Construye df_work de ACTIVIDAD con mapping explícito y derivaciones conformadas compartidas."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import yaml


CENTRE_CODI_TO_CENTRO_TERRITORIAL = {
    "AE BCN": "IDI Barcelona",
    "AR": "IDI Lleida",
    "BE": "IDI Metropolitana Sud",
    "DT": "IDI Girona",
    "GT": "IDI Metropolitana Nord",
    "JX": "IDI Tarragona",
    "MA": "IDI Barcelona",
    "VC": "IDI Terres de l'Ebre",
    "VH": "IDI Vall d'Hebron",
}


def build_df_work(df_base: pd.DataFrame, mapping_path: str | Path) -> pd.DataFrame:
    """Construye df_work de ACTIVIDAD validando mapping y aplicando derivaciones conformadas compartidas."""

    assert isinstance(df_base, pd.DataFrame), (
        "'df_base' debe ser un pandas.DataFrame."
    )
    assert df_base.shape[0] > 0, (
        "'df_base' está vacío."
    )
    assert df_base.shape[1] > 0, (
        "'df_base' no tiene columnas."
    )

    path = Path(mapping_path)
    if not path.exists():
        raise FileNotFoundError(f"No existe el archivo de mapping: {path}")

    mapping_raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert isinstance(mapping_raw, dict), (
        f"El archivo de mapping no contiene un diccionario YAML válido: {path}"
    )
    assert "source_to_technical" in mapping_raw, (
        f"Falta la clave 'source_to_technical' en el archivo de mapping: {path}"
    )

    mapping = mapping_raw["source_to_technical"]
    assert isinstance(mapping, dict), (
        f"'source_to_technical' debe ser un diccionario en: {path}"
    )
    assert mapping, (
        f"'source_to_technical' está vacío en: {path}"
    )

    missing_source_columns = [col for col in mapping if col not in df_base.columns]
    assert not missing_source_columns, (
        "Faltan columnas requeridas en df_base: "
        f"{missing_source_columns}"
    )

    df_work = df_base.loc[:, list(mapping.keys())].copy()
    df_work = df_work.rename(columns=mapping)

    df_work = df_work.rename(columns={
        "UpSolicitantCorregida": "UPSolicitantCorregida",
        "UpSolicitantEntitatCorregida": "UPSolicitantEntitatCorregida",
    })    

    assert df_work.shape[1] == len(mapping), (
        "El número de columnas de df_work no coincide con el mapping definido."
    )

    expected_columns = list(mapping.values())
    expected_columns = [
        "UPSolicitantCorregida" if col == "UpSolicitantCorregida" else col
        for col in expected_columns
    ]
    expected_columns = [
        "UPSolicitantEntitatCorregida" if col == "UpSolicitantEntitatCorregida" else col
        for col in expected_columns
    ]

    assert list(df_work.columns) == expected_columns, (
        "Los nombres técnicos finales de df_work no coinciden con lo definido "
        "tras normalizar la nomenclatura canónica de Solicitant."
    )

    duplicated_target_columns = pd.Index(df_work.columns)[pd.Index(df_work.columns).duplicated()].tolist()
    assert not duplicated_target_columns, (
        "El mapping genera nombres técnicos duplicados en df_work: "
        f"{duplicated_target_columns}"
    )

    required_columns = [
        "CentreCodi",
        "DataPrestacio",
        "ResumSolicitant",
        "UPSolicitantCorregida",
        "PrestacioNivell9Desc",
        "HoraPrestacio",
        "MaquinaPrestacioCodi",
        "PacientNHC",
        "NumeroPrestacions",
    ]
    missing_required_columns = [
        col for col in required_columns
        if col not in df_work.columns
    ]
    assert not missing_required_columns, (
        "Faltan columnas requeridas para derivaciones y validaciones en df_work de ACTIVIDAD: "
        f"{missing_required_columns}"
    )

    required_non_null_columns = [
        "CentreCodi",
        "DataPrestacio",
        "ResumSolicitant",
        "UPSolicitantCorregida",
        "PrestacioNivell9Desc",
        "HoraPrestacio",
        "PacientNHC",
        "NumeroPrestacions",
    ]
    for col in required_non_null_columns:
        assert df_work[col].notna().all(), (
            f"Hay valores nulos en '{col}' antes de las derivaciones de ACTIVIDAD."
        )

    required_non_empty_str_columns = [
        "CentreCodi",
        "ResumSolicitant",
        "UPSolicitantCorregida",
        "PrestacioNivell9Desc",
        "HoraPrestacio",
        "PacientNHC",
    ]
    for col in required_non_empty_str_columns:
        assert (df_work[col].astype(str).str.strip() != "").all(), (
            f"Hay valores vacíos en '{col}' antes de las derivaciones de ACTIVIDAD."
        )

    df_work["FechaNatural"] = pd.to_datetime(
        df_work["DataPrestacio"],
        errors="raise",
    ).dt.strftime("%Y-%m-%d")

    assert df_work["FechaNatural"].notna().all(), (
        "Hay valores nulos en 'FechaNatural' tras derivarla desde 'DataPrestacio'."
    )
    assert (df_work["FechaNatural"].astype(str).str.strip() != "").all(), (
        "Hay valores vacíos en 'FechaNatural' tras derivarla desde 'DataPrestacio'."
    )

    normalized_centre_codi = df_work["CentreCodi"].astype(str).str.strip()

    unmapped_centre_codi = sorted(
        set(normalized_centre_codi)
        - set(CENTRE_CODI_TO_CENTRO_TERRITORIAL.keys())
    )
    assert not unmapped_centre_codi, (
        "Se encontraron valores de 'CentreCodi' sin mapping explícito a "
        "'CentroTerritorial' en ACTIVIDAD: "
        f"{unmapped_centre_codi}"
    )

    df_work["CentroTerritorial"] = normalized_centre_codi.map(
        CENTRE_CODI_TO_CENTRO_TERRITORIAL
    )

    assert df_work["CentroTerritorial"].notna().all(), (
        "Hay valores nulos en 'CentroTerritorial' tras el mapping desde 'CentreCodi'."
    )
    assert (df_work["CentroTerritorial"].astype(str).str.strip() != "").all(), (
        "Hay valores vacíos en 'CentroTerritorial' tras el mapping desde 'CentreCodi'."
    )

    reasignacion_mask = (
        (df_work["CentroTerritorial"] == "IDI Vall d'Hebron")
        & (df_work["ResumSolicitant"].astype(str).str.contains("Atenció Primària", na=False))
    )

    df_work.loc[reasignacion_mask, "CentroTerritorial"] = "IDI Barcelona"

    assert df_work["CentroTerritorial"].notna().all(), (
        "Hay valores nulos en 'CentroTerritorial' tras la reasignación."
    )
    assert (df_work["CentroTerritorial"].astype(str).str.strip() != "").all(), (
        "Hay valores vacíos en 'CentroTerritorial' tras la reasignación."
    )

    assert (df_work["NumeroPrestacions"] >= 0).all(), (
        "Hay valores negativos en 'NumeroPrestacions' en df_work de ACTIVIDAD."
    )

    return df_work