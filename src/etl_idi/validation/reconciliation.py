# src/etl_idi/validation/reconciliation.py
"""Reconciliaciones básicas de medida."""

from __future__ import annotations


def assert_equal_total(source_total, target_total, metric_name: str) -> None:
    assert source_total == target_total, (
        f"La métrica '{metric_name}' no cuadra entre origen y destino. "
        f"source={source_total}, target={target_total}"
    )
