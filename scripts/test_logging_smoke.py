# scripts/test_logging_smoke.py
"""Smoke test para validar la estrategia de logging con LoggerAdapter."""

from __future__ import annotations

from etl_idi.config.logging_setup import setup_logging
from etl_idi.io.logging_utils import (
    build_log_context,
    get_logger_adapter,
    set_anio_mes,
    set_source_hash,
)


def main() -> None:
    """Inicializa logging, emite logs con contexto y actualiza el contexto en caliente."""

    process_name = "logging_smoke_test"
    run_id = setup_logging(process_name=process_name)

    context = build_log_context(
        run_id=run_id,
        process_name=process_name,
        input_file="/tmp/fake_input.xlsx",
        sheet_name="Demanda",
        anio_mes="-",
        source_hash="-",
    )

    logger = get_logger_adapter(__name__, context)

    logger.info("Inicio de smoke test de logging.")
    logger.info("Log con contexto inicial.")

    set_anio_mes(logger, "202601")
    logger.info("AnioMes actualizado correctamente en el contexto.")

    set_source_hash(logger, "abc123def456")
    logger.info("Source hash actualizado correctamente en el contexto.")

    logger.info("Fin de smoke test de logging.")


if __name__ == "__main__":
    main()