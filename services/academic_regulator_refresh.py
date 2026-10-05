"""
DSA Academic Regulator Refresh Coordinator
===========================================

Pure orchestration layer for the national academic-directory regulators.

Current regulators:
- NUC
- NBTE
- NCCE

Each regulator's adapter-specific retrieval mechanics are hidden behind
the AcademicRegulatorDefinition.refresh callable.

This module does NOT:
- access the database;
- create or modify academic records;
- publish directory records;
- seed data;
- modify SIWESConfiguration;
- override administrator review.
"""

from dataclasses import dataclass
from typing import Dict

from services.academic_regulator_registry import (
    get_all_regulators,
    get_regulator,
)


@dataclass(frozen=True)
class AcademicRegulatorRefreshResult:
    """Pure result of one regulator refresh operation."""

    regulator_key: str
    source_name: str
    record_count: int
    records: tuple


class AcademicRegulatorRefreshError(ValueError):
    """Raised when a regulator refresh cannot be completed safely."""


def refresh_regulator(regulator_key: str) -> AcademicRegulatorRefreshResult:
    """
    Execute one registered regulator adapter through its standardized
    registry refresh callable.

    No persistence or publication occurs here.
    """

    regulator = get_regulator(regulator_key)

    try:
        adapter = regulator.adapter_class()
        records = regulator.refresh(adapter)
    except Exception as exc:
        raise AcademicRegulatorRefreshError(
            f"{regulator.key} refresh failed: {exc}"
        ) from exc

    if records is None:
        records = []

    records = tuple(records)

    return AcademicRegulatorRefreshResult(
        regulator_key=regulator.key,
        source_name=regulator.source_name,
        record_count=len(records),
        records=records,
    )


def refresh_all_regulators() -> Dict[str, AcademicRegulatorRefreshResult]:
    """
    Refresh every registered academic regulator.

    Results are returned in deterministic registry order and keyed by
    stable regulator key.

    No persistence or publication occurs.
    """

    results = {}

    for regulator in get_all_regulators():
        results[regulator.key] = refresh_regulator(regulator.key)

    return results
