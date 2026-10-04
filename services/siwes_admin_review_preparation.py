"""
DSA SIWES Admin Review Preparation
==================================

Read-only bridge between programme identity, observed SIWES evidence,
verification, and the existing Platform Admin configuration workflow.

This service deliberately does NOT:

- write to the database;
- create SIWESConfiguration records;
- modify Programme records;
- publish academic-directory records;
- change verification state;
- bypass Platform Admin review.

It prepares a deterministic review context that a later admin route
can render before persistence.
"""

from dataclasses import dataclass
from typing import Any, Iterable, Optional

from services.siwes_configuration_proposal import (
    SIWESConfigurationProposal,
    build_siwes_configuration_proposal,
)
from services.siwes_evidence_collector import (
    SIWESEvidenceCollection,
    collect_siwes_evidence,
)
from services.siwes_verification import (
    SIWESVerificationResult,
    resolve_siwes_verification,
)


@dataclass(frozen=True)
class SIWESAdminReviewContext:
    """Pure read-only SIWES review context."""

    institution_name: str
    academic_unit_name: Optional[str]
    department_name: str
    programme_name: str
    programme_award: Optional[str]
    evidence: SIWESEvidenceCollection
    verification: SIWESVerificationResult
    proposal: SIWESConfigurationProposal


def _programme_identity(programme: Any):
    """
    Extract the academic hierarchy needed for review.

    The expected project relationship is:

        Programme -> Department -> AcademicUnit -> Institution
    """

    if programme is None:
        raise ValueError("A programme is required.")

    department = getattr(programme, "department", None)

    if department is None:
        raise ValueError(
            "Programme is missing its department relationship."
        )

    academic_unit = getattr(department, "academic_unit", None)

    if academic_unit is None:
        raise ValueError(
            "Department is missing its academic-unit relationship."
        )

    institution = getattr(academic_unit, "institution", None)

    if institution is None:
        raise ValueError(
            "Academic unit is missing its institution relationship."
        )

    programme_name = str(
        getattr(programme, "name", "") or ""
    ).strip()

    department_name = str(
        getattr(department, "name", "") or ""
    ).strip()

    academic_unit_name = str(
        getattr(academic_unit, "name", "") or ""
    ).strip() or None

    institution_name = str(
        getattr(institution, "name", "") or ""
    ).strip()

    if not programme_name:
        raise ValueError("Programme name is required.")

    if not department_name:
        raise ValueError("Department name is required.")

    if not institution_name:
        raise ValueError("Institution name is required.")

    return (
        institution_name,
        academic_unit_name,
        department_name,
        programme_name,
    )


def build_siwes_admin_review_context(
    programme: Any,
    *,
    itf_institution_records: Iterable[Any] = (),
    itf_course_records: Iterable[Any] = (),
    regulatory_programme_records: Iterable[Any] = (),
    institution_official_siwes_requirement: Optional[bool] = None,
    conflicting_evidence: bool = False,
    verification_source: Optional[str] = None,
    verification_reference: Optional[str] = None,
    eligible_level: Optional[str] = None,
    duration_months: Optional[int] = None,
    timing: Optional[str] = None,
    semester: Optional[str] = None,
    required_forms: Optional[str] = None,
    special_requirements: Optional[str] = None,
) -> SIWESAdminReviewContext:
    """
    Build a pure SIWES review context for Platform Admin.

    No database access or mutation occurs here.
    """

    (
        institution_name,
        academic_unit_name,
        department_name,
        programme_name,
    ) = _programme_identity(programme)

    evidence = collect_siwes_evidence(
        institution_name=institution_name,
        programme_name=programme_name,
        itf_institution_records=itf_institution_records,
        itf_course_records=itf_course_records,
        regulatory_programme_records=regulatory_programme_records,
        institution_official_siwes_requirement=(
            institution_official_siwes_requirement
        ),
        conflicting_evidence=conflicting_evidence,
    )

    verification = resolve_siwes_verification(
        evidence.evidence
    )

    proposal = build_siwes_configuration_proposal(
        verification,
        verification_source=verification_source,
        verification_reference=verification_reference,
        eligible_level=eligible_level,
        duration_months=duration_months,
        timing=timing,
        semester=semester,
        required_forms=required_forms,
        special_requirements=special_requirements,
    )

    raw_award = getattr(programme, "award", None)

    if raw_award is None:
        programme_award = None
    else:
        programme_award = str(raw_award).strip() or None

    return SIWESAdminReviewContext(
        institution_name=institution_name,
        academic_unit_name=academic_unit_name,
        department_name=department_name,
        programme_name=programme_name,
        programme_award=programme_award,
        evidence=evidence,
        verification=verification,
        proposal=proposal,
    )
