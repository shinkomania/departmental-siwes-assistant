"""
DSA SIWES Configuration Persistence
===================================

Controlled persistence boundary for an explicitly approved SIWES
configuration proposal.

This module is intentionally separate from:
- evidence collection;
- verification;
- proposal generation;
- administrative decision resolution.

Persistence is permitted only for an accepted approval decision.
"""

from datetime import datetime

from models.db import db
from models import SIWESConfiguration
from services.siwes_admin_decision import (
    DECISION_APPROVE,
    SIWESAdminDecisionResult,
)
from services.siwes_configuration_proposal import (
    SIWESConfigurationProposal,
)


class SIWESConfigurationPersistenceError(ValueError):
    """Raised when a proposal cannot be safely persisted."""


def persist_approved_siwes_configuration(
    programme,
    proposal: SIWESConfigurationProposal,
    decision: SIWESAdminDecisionResult,
):
    """
    Create or update the SIWES configuration for a programme.

    This function requires an explicitly accepted approval decision.
    It does not commit the database transaction; the caller owns the
    transaction boundary.
    """

    if decision.decision != DECISION_APPROVE:
        raise SIWESConfigurationPersistenceError(
            "Only an explicit approve decision may be persisted."
        )

    if not decision.accepted:
        raise SIWESConfigurationPersistenceError(
            "The SIWES approval decision was not accepted."
        )

    if decision.configuration_status is None:
        raise SIWESConfigurationPersistenceError(
            "Approved SIWES decision has no configuration status."
        )

    if proposal.status != decision.configuration_status:
        raise SIWESConfigurationPersistenceError(
            "Proposal status does not match the approved decision."
        )

    if not proposal.verified:
        raise SIWESConfigurationPersistenceError(
            "An unverified SIWES proposal cannot be persisted."
        )

    if proposal.requires_manual_review:
        raise SIWESConfigurationPersistenceError(
            "A proposal requiring manual review cannot be persisted."
        )

    if proposal.status not in SIWESConfiguration.SIWES_STATUSES:
        raise SIWESConfigurationPersistenceError(
            f"Unsupported SIWES configuration status: {proposal.status!r}."
        )

    configuration = programme.siwes_configuration

    if configuration is None:
        configuration = SIWESConfiguration(
            programme_id=programme.id,
        )
        db.session.add(configuration)

    configuration.siwes_status = proposal.status
    configuration.duration_months = proposal.duration_months
    configuration.eligible_level = proposal.eligible_level
    configuration.timing = proposal.timing
    configuration.semester = proposal.semester
    configuration.required_forms = proposal.required_forms
    configuration.special_requirements = proposal.special_requirements
    configuration.verification_source = proposal.verification_source
    configuration.verification_reference = proposal.verification_reference
    configuration.last_verified = datetime.utcnow()

    return configuration

