# /home/rom/etl_idi/src/etl_idi/cli/main.py
"""CLI única del proyecto ETL IDI con subcomandos por pipeline."""

from __future__ import annotations

import argparse
from collections.abc import Callable

from etl_idi.config.logging_setup import setup_logging
from etl_idi.config.settings import load_settings
from etl_idi.pipelines.actividad_mensual import run_actividad_mensual
from etl_idi.pipelines.demanda_mensual import run_demanda_mensual


def _run_demanda_mensual_command(args: argparse.Namespace) -> None:
    """Inicializa el contexto común y ejecuta el pipeline mensual de demanda."""

    settings = load_settings()
    demanda_settings = settings["demanda"]

    process_name = demanda_settings["process_name"]
    effective_sheet_name = args.sheet_name or demanda_settings["source_sheet_name"]

    run_id = setup_logging(process_name=process_name)

    run_demanda_mensual(
        input_file=args.input_file,
        sheet_name=effective_sheet_name,
        run_id=run_id,
    )


def _run_actividad_mensual_command(args: argparse.Namespace) -> None:
    """Inicializa el contexto común y ejecuta el pipeline mensual de actividad."""

    settings = load_settings()
    actividad_settings = settings["actividad"]

    process_name = actividad_settings["process_name"]
    effective_sheet_name = args.sheet_name or actividad_settings["source_sheet_name"]

    run_id = setup_logging(process_name=process_name)

    run_actividad_mensual(
        input_file=args.input_file,
        sheet_name=effective_sheet_name,
        run_id=run_id,
    )


def _build_parser() -> argparse.ArgumentParser:
    """Construye el parser raíz y sus subcomandos."""

    parser = argparse.ArgumentParser(
        prog="etl_idi",
        description="CLI del proyecto ETL IDI.",
    )

    subparsers = parser.add_subparsers(
        dest="command",
        required=True,
        help="Pipeline a ejecutar.",
    )

    demanda_parser = subparsers.add_parser(
        "demanda-mensual",
        help="Ejecuta el pipeline mensual de demanda.",
    )
    demanda_parser.add_argument(
        "input_file",
        help="Ruta al archivo XLSX de entrada.",
    )
    demanda_parser.add_argument(
        "--sheet-name",
        default=None,
        help="Nombre de la hoja del XLSX. Si no se informa, se usa la configuración del pipeline.",
    )
    demanda_parser.set_defaults(func=_run_demanda_mensual_command)

    actividad_parser = subparsers.add_parser(
        "actividad-mensual",
        help="Ejecuta el pipeline mensual de actividad.",
    )
    actividad_parser.add_argument(
        "input_file",
        help="Ruta al archivo XLSX de entrada.",
    )
    actividad_parser.add_argument(
        "--sheet-name",
        default=None,
        help="Nombre de la hoja del XLSX. Si no se informa, se usa la configuración del pipeline.",
    )
    actividad_parser.set_defaults(func=_run_actividad_mensual_command)

    return parser


def main() -> None:
    """Punto de entrada de la CLI."""

    parser = _build_parser()
    args = parser.parse_args()

    command_func: Callable[[argparse.Namespace], None] = args.func
    command_func(args)


if __name__ == "__main__":
    main()