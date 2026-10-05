"""
Regulator -> Academic Hierarchy Publication Coordinator
---------------------------------------------------------

Explicit publication boundary for regulator-sourced institution
directory records.

Responsibilities:

1. Refresh one registered regulator.
2. Convert its directory records into institution-only hierarchy candidates.
3. Provision or reuse the regulator DataSource.
4. Pass candidates into the existing
   AcademicHierarchyPublicationService.
5. Return publication results to the caller.

This service deliberately does NOT:

- modify AcademicHierarchyPublicationService;
- infer academic units;
- infer faculties;
- infer schools;
- infer departments;
- infer programmes;
- infer programme awards;
- infer programme duration;
- determine SIWES participation;
- modify SIWESConfiguration;
- commit the database transaction automatically.

Publication is explicit. Refresh alone never reaches this service.

The caller owns the transaction boundary.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

from services.academic_hierarchy_publication import (
    AcademicHierarchyPublicationResult,
    AcademicHierarchyPublicationService,
)
from services.academic_regulator_hierarchy_bridge import (
    AcademicRegulatorHierarchyBridge,
)
from services.academic_regulator_refresh import (
    AcademicRegulatorRefreshResult,
    refresh_regulator,
)
from services.academic_regulator_source import (
    AcademicRegulatorSourceError,
    ensure_registered_regulator_data_source,
)


@dataclass(frozen=True)
class AcademicRegulatorPublicationResult:
    """
    Result of one explicit regulator publication operation.

    The result keeps the regulator-level context while preserving the
    underlying hierarchy publication results.
    """

    regulator_key: str
    source_name: str
    candidate_count: int
    publication_results: tuple
    data_source_id: Optional[int] = None

    @property
    def published_count(self) -> int:
        return sum(
            1
            for result in self.publication_results
            if result.result == "PUBLISHED"
        )

    @property
    def review_required_count(self) -> int:
        return sum(
            1
            for result in self.publication_results
            if result.result == "REVIEW_REQUIRED"
        )

    @property
    def rejected_count(self) -> int:
        return sum(
            1
            for result in self.publication_results
            if result.result not in {
                "PUBLISHED",
                "REVIEW_REQUIRED",
                "DRY_RUN_NEW_HIERARCHY",
                "DRY_RUN_EXISTING_HIERARCHY",
            }
        )


class AcademicRegulatorPublicationError(ValueError):
    """Raised when regulator publication cannot be safely coordinated."""


class AcademicRegulatorPublicationCoordinator:
    """
    Explicit publication coordinator for regulator directory records.
    """

    def __init__(self, session):
        self.session = session
        self.publisher = AcademicHierarchyPublicationService(
            session
        )

    def publish_refresh_result(
        self,
        refresh_result: AcademicRegulatorRefreshResult,
        *,
        dry_run: bool = False,
    ) -> AcademicRegulatorPublicationResult:
        """
        Publish the institution candidates contained in one refresh result.

        The caller explicitly invokes this method. Refresh itself never
        publishes.

        No commit occurs.
        """

        if not isinstance(
            refresh_result,
            AcademicRegulatorRefreshResult,
        ):
            raise AcademicRegulatorPublicationError(
                "refresh_result must be an AcademicRegulatorRefreshResult."
            )

        try:
            data_source = ensure_registered_regulator_data_source(
                refresh_result.regulator_key
            )

            # A newly provisioned DataSource has no database-generated ID
            # until the current transaction is flushed. Flush only to obtain
            # the ID required by the existing hierarchy publisher.
            #
            # This is NOT a commit. The caller still owns commit/rollback.
            self.session.flush()
        except AcademicRegulatorSourceError as exc:
            raise AcademicRegulatorPublicationError(
                str(exc)
            ) from exc

        candidates = (
            AcademicRegulatorHierarchyBridge.to_institution_candidates(
                refresh_result.records
            )
        )

        publication_results: List[
            AcademicHierarchyPublicationResult
        ] = []

        for candidate in candidates:
            publication_results.append(
                self.publisher.publish(
                    candidate,
                    data_source_id=data_source.id,
                    dry_run=dry_run,
                )
            )

        return AcademicRegulatorPublicationResult(
            regulator_key=refresh_result.regulator_key,
            source_name=refresh_result.source_name,
            candidate_count=len(candidates),
            publication_results=tuple(publication_results),
            data_source_id=data_source.id,
        )

    def publish_regulator(
        self,
        regulator_key: str,
        *,
        dry_run: bool = False,
    ) -> AcademicRegulatorPublicationResult:
        """
        Refresh and explicitly publish one registered regulator.

        This method is an explicit publication operation.

        No commit occurs.
        """

        refresh_result = refresh_regulator(
            regulator_key
        )

        return self.publish_refresh_result(
            refresh_result,
            dry_run=dry_run,
        )
