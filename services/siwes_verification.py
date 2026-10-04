"""
DSA SIWES Evidence Verification
===============================

Pure decision layer for evaluating whether available evidence is
sufficient to establish SIWES applicability for a programme.

This service deliberately does NOT:
- write to the database,
- create SIWESConfiguration records,
- publish academic-directory records,
- modify Programme records,
- infer SIWES from programme level or duration.

Source adapters and controlled workflows remain responsible for
obtaining and recording source evidence.
"""

from dataclasses import dataclass
from typing import Optional


STATUS_REQUIRED = "Required"
STATUS_OPTIONAL = "Optional"
STATUS_NO_SIWES = "No SIWES"
STATUS_PENDING = "Pending Verification"


@dataclass(frozen=True)
class SIWESVerificationEvidence:
    """Evidence facts supplied to the resolver."""

    itf_institution_match: bool = False
    itf_discipline_match: bool = False

    regulatory_institution_match: bool = False
    regulatory_programme_match: bool = False

    institution_official_programme_match: bool = False
    institution_official_siwes_requirement: Optional[bool] = None

    manual_status: Optional[str] = None

    conflicting_evidence: bool = False


@dataclass(frozen=True)
class SIWESVerificationResult:
    """Deterministic SIWES verification decision."""

    status: str
    verified: bool
    requires_manual_review: bool
    reason: str


def resolve_siwes_verification(
    evidence: SIWESVerificationEvidence,
) -> SIWESVerificationResult:
    """
    Resolve SIWES configuration from supplied evidence.

    Automatic Required rule:

    - ITF confirms the institution is listed for SIWES,
    - ITF confirms the programme/discipline is approved for SIWES,
    - and an authoritative academic source confirms that the
      programme exists at the institution.

    Programme identity may be established by:
    - a regulatory programme record, or
    - an official institution programme record.

    An explicit institutional statement that SIWES is not required
    overrides the normal applicability evidence.

    This is intentionally a pure decision function. It does not fetch
    sources and does not perform database writes.
    """

    if evidence.manual_status is not None:
        if evidence.manual_status not in {
            STATUS_REQUIRED,
            STATUS_OPTIONAL,
            STATUS_NO_SIWES,
            STATUS_PENDING,
        }:
            raise ValueError(
                "manual_status must be one of the supported SIWES statuses."
            )

        return SIWESVerificationResult(
            status=evidence.manual_status,
            verified=True,
            requires_manual_review=False,
            reason="An explicit authorized manual SIWES status was supplied.",
        )

    if evidence.conflicting_evidence:
        return SIWESVerificationResult(
            status=STATUS_PENDING,
            verified=False,
            requires_manual_review=True,
            reason=(
                "Available sources contain conflicting SIWES evidence "
                "that requires manual review."
            ),
        )

    if evidence.institution_official_siwes_requirement is False:
        return SIWESVerificationResult(
            status=STATUS_NO_SIWES,
            verified=True,
            requires_manual_review=False,
            reason=(
                "The institution's official source states that SIWES "
                "is not required for this programme."
            ),
        )

    siwes_applicability_supported = (
        evidence.itf_institution_match
        and evidence.itf_discipline_match
    )

    programme_identity_supported = (
        evidence.regulatory_programme_match
        or evidence.institution_official_programme_match
    )

    if siwes_applicability_supported and programme_identity_supported:
        return SIWESVerificationResult(
            status=STATUS_REQUIRED,
            verified=True,
            requires_manual_review=False,
            reason=(
                "ITF institution and discipline evidence, together with "
                "authoritative programme identity evidence, establish "
                "Required SIWES status."
            ),
        )

    return SIWESVerificationResult(
        status=STATUS_PENDING,
        verified=False,
        requires_manual_review=False,
        reason=(
            "Available evidence is insufficient to establish a verified "
            "SIWES configuration for this programme."
        ),
    )
