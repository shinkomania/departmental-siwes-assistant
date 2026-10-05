"""
DSA SIWES Configuration Proposal
================================

Pure proposal layer between SIWES evidence verification and the
database-backed SIWESConfiguration workflow.

This service does NOT:
- write to the database;
- create SIWESConfiguration records;
- modify Programme records;
- publish academic-directory records;
- bypass Platform Admin review.

It converts an already-resolved SIWES verification result into a
structured proposal suitable for a later controlled persistence step.
"""

from dataclasses import dataclass
from typing import Optional

from services.siwes_verification import (
    STATUS_NO_SIWES,
    STATUS_PENDING,
    STATUS_OPTIONAL,
    STATUS_REQUIRED,
    SIWESVerificationResult,
)


@dataclass(frozen=True)
class SIWESConfigurationProposal:
    """Pure proposed SIWES configuration."""

    status: str
    eligible_level: Optional[str]
    duration_months: Optional[int]
    timing: Optional[str]
    semester: Optional[str]
    required_forms: Optional[str]
    special_requirements: Optional[str]
    verification_source: Optional[str]
    verification_reference: Optional[str]
    requires_manual_review: bool
    verified: bool
    reason: str


class SIWESConfigurationProposalError(ValueError):
    """Raised when a SIWES configuration proposal is invalid."""


def build_siwes_configuration_proposal(
    verification: SIWESVerificationResult,
    *,
    verification_source: Optional[str] = None,
    verification_reference: Optional[str] = None,
    eligible_level: Optional[str] = None,
    duration_months: Optional[int] = None,
    timing: Optional[str] = None,
    semester: Optional[str] = None,
    required_forms: Optional[str] = None,
    special_requirements: Optional[str] = None,
) -> SIWESConfigurationProposal:
    """
    Build a pure SIWES configuration proposal.

    Confirmed statuses require verification provenance.

    Required additionally requires an eligible level because the
    existing SIWESConfiguration workflow requires that field for
    mandatory SIWES.

    Pending Verification does not require verification provenance.

    No database access occurs here.
    """

    if not isinstance(verification, SIWESVerificationResult):
        raise SIWESConfigurationProposalError(
            "A valid SIWES verification result is required."
        )

    if verification.status not in {
        STATUS_REQUIRED,
        STATUS_OPTIONAL,
        STATUS_NO_SIWES,
        STATUS_PENDING,
    }:
        raise SIWESConfigurationProposalError(
            f"Unsupported SIWES status: {verification.status!r}."
        )

    source = (verification_source or "").strip() or None
    reference = (verification_reference or "").strip() or None
    level = (eligible_level or "").strip() or None
    normalized_timing = (timing or "").strip() or None
    normalized_semester = (semester or "").strip() or None
    normalized_forms = (required_forms or "").strip() or None
    normalized_special = (special_requirements or "").strip() or None

    if duration_months is not None:
        if not isinstance(duration_months, int):
            raise SIWESConfigurationProposalError(
                "Duration must be a whole number of months."
            )

        if duration_months <= 0:
            raise SIWESConfigurationProposalError(
                "Duration must be greater than zero."
            )

    if verification.status == STATUS_REQUIRED and not level:
        raise SIWESConfigurationProposalError(
            "Eligible level is required for a mandatory SIWES proposal."
        )

    if verification.status != STATUS_PENDING:
        if not source:
            raise SIWESConfigurationProposalError(
                "Verification source is required for a confirmed SIWES proposal."
            )

        if not reference:
            raise SIWESConfigurationProposalError(
                "Verification reference is required for a confirmed SIWES proposal."
            )

    if verification.status == STATUS_PENDING:
        source = source
        reference = reference

    return SIWESConfigurationProposal(
        status=verification.status,
        eligible_level=level,
        duration_months=duration_months,
        timing=normalized_timing,
        semester=normalized_semester,
        required_forms=normalized_forms,
        special_requirements=normalized_special,
        verification_source=source,
        verification_reference=reference,
        requires_manual_review=verification.requires_manual_review,
        verified=verification.verified,
        reason=verification.reason,
    )
