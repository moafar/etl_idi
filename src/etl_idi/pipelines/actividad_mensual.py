# /home/rom/etl_idi/src/etl_idi/pipelines/actividad_mensual.py
"""Pipeline mensual de ACTIVIDAD con lectura, transformación, validación y persistencia en DuckDB."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from etl_idi.config.settings import load_settings
from etl_idi.db.duckdb_client import DuckDBClient
from etl_idi.dimensions.dim_fecha import build_dim_fecha
from etl_idi.dimensions.dim_maquina import build_dim_maquina
from etl_idi.dimensions.dim_paciente import build_dim_paciente
from etl_idi.facts.fact_actividad import build_fact_actividad
from etl_idi.io.file_fingerprint import sha256_file
from etl_idi.io.logging_utils import (
    build_log_context,
    get_logger_adapter,
    set_anio_mes,
    set_source_hash,
)
from etl_idi.io.xlsx_reader import read_xlsx
from etl_idi.repositories.dimension_repository import upsert_dimension_by_natural_key
from etl_idi.repositories.fact_demanda_repository import month_exists_for_fact_table
from etl_idi.repositories.load_control_repository import file_hash_exists
from etl_idi.services.monthly_load_guard_service import (
    assert_file_not_loaded,
    assert_month_not_loaded,
)
from etl_idi.services.persistence_service import persist_dataset_transactional
from etl_idi.transforms.actividad_work import build_df_work
from etl_idi.validation.period_checks import derive_single_anio_mes_from_df_work


def _load_shared_dimension(
    *,
    connection,
    schema: str,
    table_name: str,
    required_columns: list[str],
) -> pd.DataFrame:
    """Carga una dimensión compartida ya persistida en DuckDB y valida su esquema mínimo."""

    assert connection is not None, "'connection' no puede ser None."
    assert isinstance(schema, str) and schema.strip(), "'schema' debe ser un string no vacío."
    assert isinstance(table_name, str) and table_name.strip(), "'table_name' debe ser un string no vacío."
    assert isinstance(required_columns, list) and required_columns, (
        "'required_columns' debe ser una lista no vacía."
    )

    for index, col in enumerate(required_columns):
        assert isinstance(col, str) and col.strip(), (
            f"'required_columns[{index}]' debe ser un string no vacío."
        )

    sql = f"SELECT * FROM {schema}.{table_name}"
    df = connection.execute(sql).df()

    assert isinstance(df, pd.DataFrame), (
        f"La carga de '{table_name}' no devolvió un pandas.DataFrame."
    )
    assert not df.empty, (
        f"La dimensión compartida '{table_name}' está vacía en DuckDB."
    )

    missing_columns = [col for col in required_columns if col not in df.columns]
    assert not missing_columns, (
        f"Faltan columnas requeridas en la dimensión compartida '{table_name}': "
        f"{missing_columns}"
    )

    return df


def run_actividad_mensual(
    *,
    input_file: str,
    sheet_name: str,
    run_id: str,
) -> None:
    """Ejecuta el pipeline mensual de ACTIVIDAD hasta la persistencia en DuckDB."""

    assert isinstance(input_file, str) and input_file.strip(), (
        "'input_file' debe ser un string no vacío."
    )
    assert isinstance(sheet_name, str) and sheet_name.strip(), (
        "'sheet_name' debe ser un string no vacío."
    )
    assert isinstance(run_id, str) and run_id.strip(), (
        "'run_id' debe ser un string no vacío."
    )

    settings = load_settings()
    actividad_settings = settings["actividad"]
    process_name = actividad_settings["process_name"]

    input_path = Path(input_file)
    assert input_path.exists(), f"No existe el archivo de entrada: {input_path}"
    assert input_path.is_file(), f"La ruta de entrada no es un archivo válido: {input_path}"

    log_context = build_log_context(
        run_id=run_id,
        process_name=process_name,
        input_file=str(input_path.resolve()),
        sheet_name=sheet_name,
        anio_mes="-",
        source_hash="-",
    )

    logger = get_logger_adapter(__name__, log_context)

    logger.info("Inicio del pipeline mensual de ACTIVIDAD.")

    logger.info("Inicio de lectura de archivo XLSX.")
    df_raw = read_xlsx(
        input_file=input_path,
        sheet_name=sheet_name,
        header=1,
    )

    # Ajuste específico del pipeline ACTIVIDAD:
    # elimina la primera columna vacía del origen si existe.
    if "Unnamed: 0" in df_raw.columns:
        df_raw = df_raw.drop(columns=["Unnamed: 0"])

    assert "Unnamed: 0" not in df_raw.columns, (
        "La columna vacía inicial 'Unnamed: 0' no fue eliminada en la lectura de ACTIVIDAD."
    )

    logger.info(
        "Lectura de archivo XLSX completada.",
        extra={
            "row_count_raw": str(df_raw.shape[0]),
            "column_count_raw": str(df_raw.shape[1]),
        },
    )

    logger.info("Inicio de construcción de df_work.")
    df_work = build_df_work(
        df_base=df_raw,
        mapping_path=actividad_settings["source_column_mapping_path"],
    )

    logger.info(
        "Construcción de df_work completada.",
        extra={"row_count_work": str(df_work.shape[0])},
    )

    anio_mes = derive_single_anio_mes_from_df_work(df_work)
    set_anio_mes(logger, anio_mes)

    logger.info("AnioMes de carga derivado y registrado en el contexto del logger.")

    source_hash = sha256_file(input_path)
    set_source_hash(logger, source_hash)

    logger.info("Hash del archivo fuente calculado y registrado en el contexto del logger.")

    db_path = settings["paths"]["duckdb_path"]
    schema = settings["database"]["schema"]

    logger.info("Inicio de guardas previas de carga mensual.")

    client = DuckDBClient(db_path)
    try:
        month_already_loaded = month_exists_for_fact_table(
            connection=client.connection,
            schema=schema,
            fact_table_name="fact_actividad",
            anio_mes=anio_mes,
        )
        logger.info(
            "Comprobación de mes ya cargado completada.",
            extra={"month_already_loaded": str(month_already_loaded)},
        )

        file_already_loaded = file_hash_exists(
            connection=client.connection,
            schema=schema,
            file_hash=source_hash,
        )
        logger.info(
            "Comprobación de hash ya cargado completada.",
            extra={"file_already_loaded": str(file_already_loaded)},
        )

        assert_month_not_loaded(
            month_exists=month_already_loaded,
            anio_mes=anio_mes,
            fact_table_name="fact_actividad",
        )
        assert_file_not_loaded(
            file_hash_exists=file_already_loaded,
        )
    finally:
        client.close()

    logger.info("Guardas previas de carga mensual superadas.")

    logger.info("Inicio de upsert previo de dim_fecha compartida.")

    dim_fecha_incoming = build_dim_fecha(df_work)

    client = DuckDBClient(db_path)
    try:
        upsert_dimension_by_natural_key(
            connection=client.connection,
            schema=schema,
            table_name="dim_fecha",
            df_dim=dim_fecha_incoming,
            natural_key_col="FechaNatural",
            surrogate_key_col="FechaKey",
            attribute_cols=[
                "Fecha",
                "Anio",
                "Mes",
                "Dia",
                "AnioMes",
            ],
        )
    finally:
        client.close()

    logger.info(
        "Upsert previo de dim_fecha compartida completado.",
        extra={"dim_fecha_incoming_rows": str(dim_fecha_incoming.shape[0])},
    )

    logger.info("Inicio de upsert previo de dim_prestacion compartida.")

    df_prestacion_incoming = df_work.loc[
        :,
        [
            "PrestacioDescripcio",
            "PrestacioNivell9Desc",
        ],
    ].copy()

    assert df_prestacion_incoming["PrestacioDescripcio"].notna().all(), (
        "Hay valores nulos en 'PrestacioDescripcio' antes del upsert previo de dim_prestacion."
    )
    assert df_prestacion_incoming["PrestacioNivell9Desc"].notna().all(), (
        "Hay valores nulos en 'PrestacioNivell9Desc' antes del upsert previo de dim_prestacion."
    )

    assert (df_prestacion_incoming["PrestacioDescripcio"].astype(str).str.strip() != "").all(), (
        "Hay valores vacíos en 'PrestacioDescripcio' antes del upsert previo de dim_prestacion."
    )
    assert (df_prestacion_incoming["PrestacioNivell9Desc"].astype(str).str.strip() != "").all(), (
        "Hay valores vacíos en 'PrestacioNivell9Desc' antes del upsert previo de dim_prestacion."
    )

    df_prestacion_incoming["PrestacioNivell1Desc"] = pd.Series(
        [None] * len(df_prestacion_incoming),
        index=df_prestacion_incoming.index,
        dtype="object",
    )

    duplicated_prestacion_payload = (
        df_prestacion_incoming
        .drop_duplicates()
        .groupby("PrestacioNivell9Desc")[["PrestacioDescripcio", "PrestacioNivell1Desc"]]
        .nunique(dropna=False)
    )

    inconsistent_prestacion_payload = duplicated_prestacion_payload.loc[
        duplicated_prestacion_payload["PrestacioDescripcio"] > 1
    ]
    assert inconsistent_prestacion_payload.empty, (
        "Hay valores de 'PrestacioNivell9Desc' asociados a más de una "
        "'PrestacioDescripcio' en el payload de upsert previo de dim_prestacion."
    )

    df_prestacion_incoming = (
        df_prestacion_incoming
        .drop_duplicates()
        .sort_values(
            ["PrestacioDescripcio", "PrestacioNivell9Desc"],
            kind="stable",
        )
        .reset_index(drop=True)
    )

    client = DuckDBClient(db_path)
    try:
        upsert_dimension_by_natural_key(
            connection=client.connection,
            schema=schema,
            table_name="dim_prestacion",
            df_dim=df_prestacion_incoming,
            natural_key_col="PrestacioNivell9Desc",
            surrogate_key_col="PrestacionKey",
            attribute_cols=[
                "PrestacioDescripcio",
                "PrestacioNivell1Desc",
            ],
        )
    finally:
        client.close()

    logger.info(
        "Upsert previo de dim_prestacion compartida completado.",
        extra={"dim_prestacion_incoming_rows": str(df_prestacion_incoming.shape[0])},
    )

    logger.info("Inicio de upsert previo de dim_solicitant compartida.")

    df_solicitant_incoming = df_work.loc[
        :,
        [
            "UpSolicitantCorregida",
            "UpSolicitantEntitatCorregida",
            "ResumSolicitant",
        ],
    ].copy()

    assert df_solicitant_incoming["UpSolicitantCorregida"].notna().all(), (
        "Hay valores nulos en 'UpSolicitantCorregida' antes del upsert previo de dim_solicitant."
    )
    assert df_solicitant_incoming["UpSolicitantEntitatCorregida"].notna().all(), (
        "Hay valores nulos en 'UpSolicitantEntitatCorregida' antes del upsert previo de dim_solicitant."
    )
    assert df_solicitant_incoming["ResumSolicitant"].notna().all(), (
        "Hay valores nulos en 'ResumSolicitant' antes del upsert previo de dim_solicitant."
    )

    assert (df_solicitant_incoming["UpSolicitantCorregida"].astype(str).str.strip() != "").all(), (
        "Hay valores vacíos en 'UpSolicitantCorregida' antes del upsert previo de dim_solicitant."
    )
    assert (df_solicitant_incoming["UpSolicitantEntitatCorregida"].astype(str).str.strip() != "").all(), (
        "Hay valores vacíos en 'UpSolicitantEntitatCorregida' antes del upsert previo de dim_solicitant."
    )
    assert (df_solicitant_incoming["ResumSolicitant"].astype(str).str.strip() != "").all(), (
        "Hay valores vacíos en 'ResumSolicitant' antes del upsert previo de dim_solicitant."
    )

    solicitant_entity_counts = (
        df_solicitant_incoming
        .drop_duplicates()
        .groupby("UpSolicitantCorregida", dropna=False)["UpSolicitantEntitatCorregida"]
        .nunique(dropna=False)
    )
    conflicting_solicitant_entity = solicitant_entity_counts.loc[solicitant_entity_counts > 1]
    assert conflicting_solicitant_entity.empty, (
        "Una misma 'UpSolicitantCorregida' aparece asociada a más de una "
        "'UpSolicitantEntitatCorregida' en el payload de upsert previo de dim_solicitant."
    )

    solicitant_resum_counts = (
        df_solicitant_incoming
        .drop_duplicates()
        .groupby("UpSolicitantCorregida", dropna=False)["ResumSolicitant"]
        .nunique(dropna=False)
    )
    conflicting_solicitant_resum = solicitant_resum_counts.loc[solicitant_resum_counts > 1]
    assert conflicting_solicitant_resum.empty, (
        "Una misma 'UpSolicitantCorregida' aparece asociada a más de un "
        "'ResumSolicitant' en el payload de upsert previo de dim_solicitant."
    )

    df_solicitant_incoming = (
        df_solicitant_incoming
        .drop_duplicates()
        .sort_values(
            by=[
                "UpSolicitantCorregida",
                "UpSolicitantEntitatCorregida",
                "ResumSolicitant",
            ],
            kind="stable",
        )
        .reset_index(drop=True)
    )

    df_solicitant_incoming = df_solicitant_incoming.rename(columns={
        "UpSolicitantCorregida": "UPSolicitantCorregida",
        "UpSolicitantEntitatCorregida": "UPSolicitantEntitatCorregida",
    })

    client = DuckDBClient(db_path)
    try:
        upsert_dimension_by_natural_key(
            connection=client.connection,
            schema=schema,
            table_name="dim_solicitant",
            df_dim=df_solicitant_incoming,
            natural_key_col="UPSolicitantCorregida",
            surrogate_key_col="SolicitantKey",
            attribute_cols=[
                "UPSolicitantEntitatCorregida",
                "ResumSolicitant",
            ],
        )
    finally:
        client.close()

    logger.info(
        "Upsert previo de dim_solicitant compartida completado.",
        extra={"dim_solicitant_incoming_rows": str(df_solicitant_incoming.shape[0])},
    )

    logger.info("Inicio de carga de dimensiones compartidas desde DuckDB.")

    client = DuckDBClient(db_path)
    try:
        dim_fecha = _load_shared_dimension(
            connection=client.connection,
            schema=schema,
            table_name="dim_fecha",
            required_columns=[
                "FechaKey",
                "FechaNatural",
                "Fecha",
                "Anio",
                "Mes",
                "Dia",
                "AnioMes",
            ],
        )
        dim_centro = _load_shared_dimension(
            connection=client.connection,
            schema=schema,
            table_name="dim_centro",
            required_columns=[
                "CentroKey",
                "CentroTerritorial",
            ],
        )
        dim_prestacion = _load_shared_dimension(
            connection=client.connection,
            schema=schema,
            table_name="dim_prestacion",
            required_columns=[
                "PrestacionKey",
                "PrestacioNivell9Desc",
            ],
        )
        dim_solicitant = _load_shared_dimension(
            connection=client.connection,
            schema=schema,
            table_name="dim_solicitant",
            required_columns=[
                "SolicitantKey",
                "UPSolicitantCorregida",
            ],
        )
    finally:
        client.close()

    logger.info(
        "Carga de dimensiones compartidas completada.",
        extra={
            "dim_fecha_rows": str(dim_fecha.shape[0]),
            "dim_centro_rows": str(dim_centro.shape[0]),
            "dim_prestacion_rows": str(dim_prestacion.shape[0]),
            "dim_solicitant_rows": str(dim_solicitant.shape[0]),
        },
    )

    logger.info("Inicio de construcción de dimensiones nuevas de ACTIVIDAD.")

    dim_maquina = build_dim_maquina(df_work=df_work)
    dim_paciente = build_dim_paciente(df_work=df_work)

    logger.info(
        "Construcción de dimensiones nuevas completada.",
        extra={
            "dim_maquina_rows": str(dim_maquina.shape[0]),
            "dim_paciente_rows": str(dim_paciente.shape[0]),
        },
    )

    logger.info("Inicio de construcción de fact_actividad.")

    fact_actividad = build_fact_actividad(
        df_work=df_work,
        dim_fecha=dim_fecha,
        dim_centro=dim_centro,
        dim_prestacion=dim_prestacion,
        dim_solicitant=dim_solicitant,
        dim_maquina=dim_maquina,
        dim_paciente=dim_paciente,
    )

    logger.info(
        "Construcción de fact_actividad completada.",
        extra={"fact_actividad_rows": str(fact_actividad.shape[0])},
    )

    dimension_specs = [
        {
            "table_name": "dim_maquina",
            "df_dim": dim_maquina,
            "natural_key_col": "MaquinaPrestacioCodi",
            "surrogate_key_col": "MaquinaKey",
            "attribute_cols": [
                "MaquinaDescripcio",
            ],
        },
        {
            "table_name": "dim_paciente",
            "df_dim": dim_paciente,
            "natural_key_col": "PacientNHC",
            "surrogate_key_col": "PacienteKey",
            "attribute_cols": [],
        },
    ]

    fact_spec = {
        "table_name": "fact_actividad",
        "df_fact": fact_actividad,
        "insert_cols": [
            "FechaKey",
            "HoraPrestacio",
            "CentroKey",
            "SolicitantKey",
            "PrestacionKey",
            "MaquinaKey",
            "PacienteKey",
            "NumeroPrestacions",
        ],
        "fact_mode": "pre_resolved",
    }

    client = DuckDBClient(db_path)
    try:
        persist_dataset_transactional(
            connection=client.connection,
            dw_schema=schema,
            process_name=process_name,
            anio_mes=anio_mes,
            file_hash=source_hash,
            input_file=input_file,
            sheet_name=sheet_name,
            run_id=run_id,
            dimension_specs=dimension_specs,
            fact_spec=fact_spec,
        )
    finally:
        client.close()

    logger.info("Fin del pipeline mensual de ACTIVIDAD.")