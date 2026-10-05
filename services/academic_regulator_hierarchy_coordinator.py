"""
Regulator Refresh -> Hierarchy Candidate Coordinator
-----------------------------------------------------

Read-only orchestration layer connecting the standardized
AcademicRegulatorRefreshCoordinator functions to the
AcademicRegulatorHierarchyBridge.

Pipeline:

    NUC / NBTE / NCCE
            |
            v
    refresh_all_regulators()
            |
            v
    AcademicRegulatorRefreshResult
            |
            v
    result.records
            |
            v
    AcademicRegulatorHierarchyBridge
            |
            v
    institution-only hierarchy candidates

This service does NOT:

- access the database;
- create database records;
- modify database records;
- publish institutions;
- publish academic units;
- publish departments;
- publish programmes;
- create SIWESConfiguration records;
- determine SIWES participation;
- approve regulator records;
- commit transactions.
"""

from __future__ import annotations

from services.academic_regulator_hierarchy_bridge import (
    AcademicRegulatorHierarchyBridge,
)
from services.academic_regulator_refresh import (
    AcademicRegulatorRefreshResult,
    refresh_all_regulators,
)


class AcademicRegulatorHierarchyCoordinator:
    """
    Convert refreshed regulator directory records into
    institution-only hierarchy candidates.
    """

    @staticmethod
    def refresh_institution_candidates():
        """
        Refresh all registered regulators and convert their records
        into institution-only hierarchy candidates.

        No persistence or publication occurs.
        """

        refresh_results = refresh_all_regulators()

        candidates = {}

        for regulator_key, result in refresh_results.items():
            if not isinstance(
                result,
                AcademicRegulatorRefreshResult,
            ):
                raise TypeError(
                    "Refresh coordinator returned an invalid result "
                    f"for regulator {regulator_key!r}."
                )

            candidates[regulator_key] = (
                AcademicRegulatorHierarchyBridge
                .to_institution_candidates(
                    result.records
                )
            )

        return candidates
