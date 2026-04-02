# src/etl_idi/transforms/demanda_work.py
"""Construye df_work de DEMANDA con mapping explícito y derivaciones conformadas."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import yaml


DEMANDA_CENTRE_CODI_TO_CENTRO_TERRITORIAL = {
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


def _classify_resum_solicitant(
    up_solicitant_entitat_corregida: str,
    up_solicitant_corregida: str,
) -> str:
    """Clasifica ResumSolicitant según las reglas de negocio vigentes."""

    entitat = str(up_solicitant_entitat_corregida).strip()
    up = str(up_solicitant_corregida).strip().lower()

    if (
        entitat == "Institut Català de la Salut"
        and "hospital" in up
        and "hospitalet" not in up
    ):
        return "ICS - Hospital"

    if (
        entitat == "Institut Català de la Salut"
        and (
            "hospital" not in up
            or "hospitalet" in up
        )
    ):
        return "ICS - Atenció Primària"

    if entitat == "Institut Català d'Oncologia":
        return "ICO"

    if (
        entitat == "Institut d'Assistència Sanitària"
        and up == "hospital santa caterina"
    ):
        return "IAS - Hospital"

    if (
        entitat == "Institut d'Assistència Sanitària"
        and (
            "csm" in up
            or "marti i julià" in up
            or "martí i julia" in up
            or "marti i julia" in up
            or "martí i julià" in up
        )
    ):
        return "IAS - Salut Mental"

    if entitat == "Institut d'Assistència Sanitària":
        return "IAS - Atenció Primària"

    if entitat == "Fundació Lliga per a la investigació i prevenció del càncer":
        return "Programa de Cribatge"

    return "Altres"


def build_df_work(df_base: pd.DataFrame, mapping_path: str | Path) -> pd.DataFrame:
    """Construye df_work de DEMANDA validando mapping y aplicando derivaciones conformadas."""

    assert isinstance(df_base, pd.DataFrame), (
        "'df_base' debe ser un pandas.DataFrame."
    )
    assert not df_base.empty, (
        "'df_base' no puede estar vacío."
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
        f"'source_to_technical' no puede estar vacío en: {path}"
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

    required_columns = [
        "CentreCodi",
        "UpSolicitantDesc",
        "UPSolicitantCorregida",
        "UPSolicitantEntitatCorregida",
        "PrestacioDescripcio",
        "PrestacioEstatCodi",
    ]
    missing_required_columns = [
        col for col in required_columns if col not in df_work.columns
    ]
    assert not missing_required_columns, (
        "Faltan columnas requeridas para derivaciones y exclusiones en df_work: "
        f"{missing_required_columns}"
    )

    required_non_null_columns = [
        "CentreCodi",
        "UPSolicitantCorregida",
        "UPSolicitantEntitatCorregida",
        "PrestacioDescripcio",
        "PrestacioEstatCodi",
    ]

    for col in required_non_null_columns:
        assert df_work[col].notna().all(), (
            f"Hay valores nulos en '{col}' antes de las derivaciones de DEMANDA."
        )
        assert (df_work[col].astype(str).str.strip() != "").all(), (
            f"Hay valores vacíos en '{col}' antes de las derivaciones de DEMANDA."
        )

    df_work["ResumSolicitant"] = df_work.apply(
        lambda row: _classify_resum_solicitant(
            row["UPSolicitantEntitatCorregida"],
            row["UPSolicitantCorregida"],
        ),
        axis=1,
    )

    assert df_work["ResumSolicitant"].notna().all(), (
        "Hay valores nulos en 'ResumSolicitant' tras su derivación."
    )
    assert (df_work["ResumSolicitant"].astype(str).str.strip() != "").all(), (
        "Hay valores vacíos en 'ResumSolicitant' tras su derivación."
    )

    exclusion_mask = (
        (df_work["PrestacioDescripcio"].astype(str).str.strip() == "RM")
        & (
            df_work["UpSolicitantDesc"].astype(str).str.strip()
            == "Hospital Universitari Joan XXIII de Tarragona"
        )
        & (
            df_work["PrestacioEstatCodi"].astype(str).str.strip().isin(["AL", "AN"])
        )
    )

    df_work = df_work.loc[~exclusion_mask].reset_index(drop=True)

    assert not df_work.empty, (
        "'df_work' quedó vacío tras aplicar la exclusión de Joan XXIII."
    )

    normalized_centre_codi = df_work["CentreCodi"].astype(str).str.strip()

    unmapped_centre_codi = sorted(
        set(normalized_centre_codi)
        - set(DEMANDA_CENTRE_CODI_TO_CENTRO_TERRITORIAL.keys())
    )
    assert not unmapped_centre_codi, (
        "Se encontraron valores de 'CentreCodi' sin mapping explícito a "
        "'CentroTerritorial': "
        f"{unmapped_centre_codi}"
    )

    df_work["CentroTerritorial"] = normalized_centre_codi.map(
        DEMANDA_CENTRE_CODI_TO_CENTRO_TERRITORIAL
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

    return df_work