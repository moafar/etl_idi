# /home/rom/etl_idi/src/etl_idi/pipelines/demanda_mensual.py
"""Pipeline mensual de DEMANDA desde la lectura del archivo fuente hasta la persistencia transaccional en DuckDB."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from etl_idi.config.settings import load_settings
from etl_idi.io.xlsx_reader import read_xlsx
from etl_idi.transforms.demanda_work import build_df_work
from etl_idi.dimensions.dim_centro import build_dim_centro
from etl_idi.dimensions.dim_estado_prestacion import build_dim_estado_prestacion
from etl_idi.dimensions.dim_fecha import build_dim_fecha
from etl_idi.dimensions.dim_prestacion import build_dim_prestacion
from etl_idi.dimensions.dim_solicitant import build_dim_solicitant
from etl_idi.facts.fact_demanda import build_fact_demanda
from etl_idi.validation.period_checks import derive_single_anio_mes_from_df_work
from etl_idi.validation.fact_demanda_checks import validate_fact_demanda_all
from etl_idi.io.file_fingerprint import sha256_file
from etl_idi.io.logging_utils import (
    build_log_context,
    get_logger_adapter,
    set_anio_mes,
    set_source_hash,
)
from etl_idi.db.duckdb_client import DuckDBClient
from etl_idi.repositories.fact_demanda_repository import month_exists
from etl_idi.repositories.load_control_repository import file_hash_exists
from etl_idi.services.monthly_load_guard_service import (
    assert_file_not_loaded,
    assert_month_not_loaded,
)

from etl_idi.services.persistence_service import persist_dataset_transactional


def run_demanda_mensual(
    *,
    input_file: str,
    sheet_name: str,
    run_id: str,
) -> None:
    """Ejecuta el pipeline mensual de demanda hasta la construcción del modelo analítico."""

    assert isinstance(input_file, str) and input_file.strip(), "'input_file' debe ser un string no vacío."
    assert isinstance(sheet_name, str) and sheet_name.strip(), "'sheet_name' debe ser un string no vacío."
    assert isinstance(run_id, str) and run_id.strip(), "'run_id' debe ser un string no vacío."

    settings = load_settings()
    demanda_settings = settings["demanda"]
    process_name = demanda_settings["process_name"]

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

    logger.info("Inicio del pipeline mensual de demanda.")

    logger.info("Inicio de lectura de archivo XLSX.")
    df_raw = read_xlsx(
        input_file=input_path,
        sheet_name=sheet_name,
        header=1,
    )

    # Ajuste específico del pipeline DEMANDA:
    # elimina la primera columna vacía del origen si existe.
    if "Unnamed: 0" in df_raw.columns:
        df_raw = df_raw.drop(columns=["Unnamed: 0"])

    assert "Unnamed: 0" not in df_raw.columns, (
        "La columna vacía inicial 'Unnamed: 0' no fue eliminada en la lectura de DEMANDA."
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
        mapping_path=demanda_settings["source_column_mapping_path"],
    )

    logger.info(
        "Construcción de df_work completada.",
        extra={"row_count_work": str(df_work.shape[0])},
    )

    # Deriva y valida el único AnioMes permitido en esta carga.
    anio_mes = derive_single_anio_mes_from_df_work(df_work)
    set_anio_mes(logger, anio_mes)

    logger.info("AnioMes de carga derivado y registrado en el contexto del logger.")

    # Calcula el hash del archivo fuente y lo registra en el contexto.
    source_hash = sha256_file(input_path)
    set_source_hash(logger, source_hash)

    logger.info("Hash del archivo fuente calculado y registrado en el contexto del logger.")



    logger.info("Inicio de construcción de dimensiones.")

    dim_fecha = build_dim_fecha(df_work)
    dim_centro = build_dim_centro(df_work)
    dim_prestacion = build_dim_prestacion(df_work)
    dim_solicitant = build_dim_solicitant(df_work)
    dim_estado_prestacion = build_dim_estado_prestacion(df_work)
    logger.info(
        "Construcción de dimensiones completada.",
        extra={
            "dim_fecha_rows": str(dim_fecha.shape[0]),
            "dim_centro_rows": str(dim_centro.shape[0]),
            "dim_prestacion_rows": str(dim_prestacion.shape[0]),
            "dim_solicitant_rows": str(dim_solicitant.shape[0]),
            "dim_estado_prestacion_rows": str(dim_estado_prestacion.shape[0]),
        },
    )

    logger.info("Inicio de construcción de tabla de hechos.")

    fact_demanda = build_fact_demanda(
        df_work=df_work,
    )

    logger.info(
        "Construcción de tabla de hechos completada.",
        extra={"fact_demanda_rows": str(fact_demanda.shape[0])},
    )

    validate_fact_demanda_all(
        df_work=df_work,
        fact_demanda=fact_demanda,
    )

    logger.info("Validaciones completas de fact_demanda completadas correctamente.")

    logger.info("Inicio de guardas previas de carga mensual.")

    db_path = settings["paths"]["duckdb_path"]
    schema = settings["database"]["schema"]

    client = DuckDBClient(db_path)
    try:
        month_already_loaded = month_exists(
            connection=client.connection,
            schema=schema,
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
            fact_table_name="fact_demanda",
        )
        assert_file_not_loaded(
            file_hash_exists=file_already_loaded,
        )
    finally:
        client.close()

    logger.info("Guardas previas de carga mensual superadas.")

    # Persistencia transaccional en DuckDB de dimensiones, hecho y control de carga.
    dimension_specs = [
        {
            "table_name": "dim_fecha",
            "df_dim": dim_fecha,
            "natural_key_col": "FechaNatural",
            "surrogate_key_col": "FechaKey",
            "attribute_cols": [
                "Fecha",
                "Anio",
                "Mes",
                "Dia",
                "AnioMes",
            ],
        },
        {
            "table_name": "dim_centro",
            "df_dim": dim_centro,
            "natural_key_col": "CentroTerritorial",
            "surrogate_key_col": "CentroKey",
            "attribute_cols": [],
        },
        {
            "table_name": "dim_prestacion",
            "df_dim": dim_prestacion,
            "natural_key_col": "PrestacioNivell9Desc",
            "surrogate_key_col": "PrestacionKey",
            "attribute_cols": [
                "PrestacioDescripcio",
            ],
        },
        {
            "table_name": "dim_solicitant",
            "df_dim": dim_solicitant,
            "natural_key_col": "UPSolicitantCorregida",
            "surrogate_key_col": "SolicitantKey",
            "attribute_cols": [
                "UPSolicitantEntitatCorregida",
                "ResumSolicitant",
            ],
        },
        {
            "table_name": "dim_estado_prestacion",
            "df_dim": dim_estado_prestacion,
            "natural_key_col": "PrestacioEstatCodi",
            "surrogate_key_col": "EstadoPrestacionKey",
            "attribute_cols": [],
        },
    ]

    fact_spec = {
        "table_name": "fact_demanda",
        "df_fact": fact_demanda,
        "insert_cols": [
            "FechaKey",
            "CentroKey",
            "PrestacionKey",
            "SolicitantKey",
            "EstadoPrestacionKey",
            "NumeroPrestacions",
        ],
        "fact_mode": "resolve_keys",
        "measure_cols": [
            "NumeroPrestacions",
        ],
        "dimension_join_specs": [
            {
                "dimension_table": "dim_fecha",
                "fact_join_col": "FechaNatural",
                "dimension_join_col": "FechaNatural",
                "dimension_key_col": "FechaKey",
            },
            {
                "dimension_table": "dim_centro",
                "fact_join_col": "CentroTerritorial",
                "dimension_join_col": "CentroTerritorial",
                "dimension_key_col": "CentroKey",
            },
            {
                "dimension_table": "dim_prestacion",
                "fact_join_col": "PrestacioNivell9Desc",
                "dimension_join_col": "PrestacioNivell9Desc",
                "dimension_key_col": "PrestacionKey",
            },
            {
                "dimension_table": "dim_solicitant",
                "fact_join_col": "UPSolicitantCorregida",
                "dimension_join_col": "UPSolicitantCorregida",
                "dimension_key_col": "SolicitantKey",
            },
            {
                "dimension_table": "dim_estado_prestacion",
                "fact_join_col": "PrestacioEstatCodi",
                "dimension_join_col": "PrestacioEstatCodi",
                "dimension_key_col": "EstadoPrestacionKey",
            },
        ],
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

    logger.info("Fin del pipeline mensual de demanda.")