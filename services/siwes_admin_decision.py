"""
DSA SIWES Administrative Decision
=================================

Pure decision boundary between SIWES verification/proposal results
and the later administrative persistence workflow.

This service does not:
- access the database;
- create SIWESConfiguration records;
- modify Programme records;
- publish directory records;
- infer SIWES applicability from unsupported evidence.
"""

from dataclasses import dataclass

from services.siwes_verification import (
    STATUS_NO_SIWES,
    STATUS_OPTIONAL,
    STATUS_PENDING,
    STATUS_REQUIRED,
    SIWESVerificationResult,
)


DECISION_APPROVE = "approve"
DECISION_REJECT = "reject"

VALID_DECISIONS = {
    DECISION_APPROVE,
    DECISION_REJECT,
}


@dataclass(frozen=True)
class SIWESAdminDecisionResult:
    """Deterministic result of an explicit administrative decision."""

    decision: str
    accepted: bool
    configuration_status: str | None
    requires_manual_review: bool
    reason: str


def resolve_siwes_admin_decision(
    verification: SIWESVerificationResult,
    decision: str,
) -> SIWESAdminDecisionResult:
    """
    Validate an explicit administrative decision against verification.

    Approval is allowed only when verification has established a
    supported, verified SIWES status.

    Rejection is an explicit administrative decision and does not
    automatically mean that SIWES does not apply.

    No database mutation occurs here.
    """

    normalized_decision = (decision or "").strip().lower()

    if normalized_decision not in VALID_DECISIONS:
        raise ValueError(
            "decision must be either 'approve' or 'reject'."
        )

    if normalized_decision == DECISION_REJECT:
        return SIWESAdminDecisionResult(
            decision=DECISION_REJECT,
            accepted=True,
            configuration_status=None,
            requires_manual_review=False,
            reason=(
                "The administrator explicitly rejected the current "
                "SIWES proposal. Rejection does not establish No SIWES."
            ),
        )

    if not verification.verified:
        return SIWESAdminDecisionResult(
            decision=DECISION_APPROVE,
            accepted=False,
            configuration_status=None,
            requires_manual_review=True,
            reason=(
                "An SIWES proposal cannot be approved while verification "
                "has not established a verified status."
            ),
        )

    if verification.status in {
        STATUS_REQUIRED,
        STATUS_OPTIONAL,
    }:
        return SIWESAdminDecisionResult(
            decision=DECISION_APPROVE,
            accepted=True,
            configuration_status=verification.status,
            requires_manual_review=False,
            reason=(
                "The verified SIWES status is eligible for explicit "
                "administrative approval."
            ),
        )

    if verification.status == STATUS_NO_SIWES:
        return SIWESAdminDecisionResult(
            decision=DECISION_APPROVE,
            accepted=False,
            configuration_status=None,
            requires_manual_review=True,
            reason=(
                "No SIWES is an authoritative verification outcome and "
                "must not be converted into an approved SIWES proposal."
            ),
        )

    if verification.status == STATUS_PENDING:
        return SIWESAdminDecisionResult(
            decision=DECISION_APPROVE,
            accepted=False,
            configuration_status=None,
            requires_manual_review=True,
            reason=(
                "Pending Verification requires further evidence or "
                "manual review before approval."
            ),
        )

    return SIWESAdminDecisionResult(
        decision=DECISION_APPROVE,
        accepted=False,
        configuration_status=None,
        requires_manual_review=True,
        reason="The verification status is not eligible for approval.",
    )
