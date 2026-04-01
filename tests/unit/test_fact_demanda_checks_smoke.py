# /home/rom/etl_idi/tests/unit/test_fact_demanda_checks_smoke.py
"""Smoke test de validaciones completas de fact_demanda a grano natural."""

from __future__ import annotations

import pandas as pd

from etl_idi.validation.fact_demanda_checks import validate_fact_demanda_all

import pytest


def test_validate_fact_demanda_all_smoke_ok() -> None:
    """Valida que el chequeo completo pase con un hecho natural consistente."""

    df_work = pd.DataFrame(
        [
            {
                "CentreSapCodiHospital": "H1",
                "PrestacioNivell9Desc": "RM cerebral",
                "UpSolicitantCorregida": "UP A",
                "PrestacioEstatCodi": "PEND",
                "NumeroPrestacions": 3,
            },
            {
                "CentreSapCodiHospital": "H1",
                "PrestacioNivell9Desc": "RM cerebral",
                "UpSolicitantCorregida": "UP A",
                "PrestacioEstatCodi": "PEND",
                "NumeroPrestacions": 2,
            },
            {
                "CentreSapCodiHospital": "H2",
                "PrestacioNivell9Desc": "TAC torax",
                "UpSolicitantCorregida": "UP B",
                "PrestacioEstatCodi": "PROG",
                "NumeroPrestacions": 5,
            },
        ]
    )

    fact_demanda = pd.DataFrame(
        [
            {
                "AnioMes": "202602",
                "CentreSapCodiHospital": "H1",
                "PrestacioNivell9Desc": "RM cerebral",
                "UpSolicitantCorregida": "UP A",
                "PrestacioEstatCodi": "PEND",
                "NumeroPrestacions": 5,
            },
            {
                "AnioMes": "202602",
                "CentreSapCodiHospital": "H2",
                "PrestacioNivell9Desc": "TAC torax",
                "UpSolicitantCorregida": "UP B",
                "PrestacioEstatCodi": "PROG",
                "NumeroPrestacions": 5,
            },
        ]
    )

    validate_fact_demanda_all(
        df_work=df_work,
        fact_demanda=fact_demanda,
    )

def test_validate_fact_demanda_all_fails_when_total_does_not_match() -> None:
    """Falla si el total de NumeroPrestacions no cuadra entre df_work y fact_demanda."""

    df_work = pd.DataFrame(
        [
            {
                "CentreSapCodiHospital": "H1",
                "PrestacioNivell9Desc": "RM cerebral",
                "UpSolicitantCorregida": "UP A",
                "PrestacioEstatCodi": "PEND",
                "NumeroPrestacions": 3,
            },
            {
                "CentreSapCodiHospital": "H2",
                "PrestacioNivell9Desc": "TAC torax",
                "UpSolicitantCorregida": "UP B",
                "PrestacioEstatCodi": "PROG",
                "NumeroPrestacions": 5,
            },
        ]
    )

    fact_demanda = pd.DataFrame(
        [
            {
                "AnioMes": "202602",
                "CentreSapCodiHospital": "H1",
                "PrestacioNivell9Desc": "RM cerebral",
                "UpSolicitantCorregida": "UP A",
                "PrestacioEstatCodi": "PEND",
                "NumeroPrestacions": 3,
            },
            {
                "AnioMes": "202602",
                "CentreSapCodiHospital": "H2",
                "PrestacioNivell9Desc": "TAC torax",
                "UpSolicitantCorregida": "UP B",
                "PrestacioEstatCodi": "PROG",
                "NumeroPrestacions": 4,
            },
        ]
    )

    with pytest.raises(
        AssertionError,
        match="La suma de 'NumeroPrestacions' no cuadra entre df_work y fact_demanda.",
    ):
        validate_fact_demanda_all(
            df_work=df_work,
            fact_demanda=fact_demanda,
        )

def test_validate_fact_demanda_all_fails_when_natural_grain_is_duplicated() -> None:
    """Falla si fact_demanda contiene duplicados en el grano natural."""

    df_work = pd.DataFrame(
        [
            {
                "CentreSapCodiHospital": "H1",
                "PrestacioNivell9Desc": "RM cerebral",
                "UpSolicitantCorregida": "UP A",
                "PrestacioEstatCodi": "PEND",
                "NumeroPrestacions": 5,
            },
        ]
    )

    fact_demanda = pd.DataFrame(
        [
            {
                "AnioMes": "202602",
                "CentreSapCodiHospital": "H1",
                "PrestacioNivell9Desc": "RM cerebral",
                "UpSolicitantCorregida": "UP A",
                "PrestacioEstatCodi": "PEND",
                "NumeroPrestacions": 2,
            },
            {
                "AnioMes": "202602",
                "CentreSapCodiHospital": "H1",
                "PrestacioNivell9Desc": "RM cerebral",
                "UpSolicitantCorregida": "UP A",
                "PrestacioEstatCodi": "PEND",
                "NumeroPrestacions": 3,
            },
        ]
    )

    with pytest.raises(
        AssertionError,
        match="Persisten duplicados en el grano natural de fact_demanda tras la agregación.",
    ):
        validate_fact_demanda_all(
            df_work=df_work,
            fact_demanda=fact_demanda,
        )