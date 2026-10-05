import unittest

from app import create_app
from models.db import db

from services.siwes_admin_decision import (
    DECISION_APPROVE,
    SIWESAdminDecisionResult,
)
from services.siwes_configuration_persistence import (
    SIWESConfigurationPersistenceError,
    persist_approved_siwes_configuration,
)
from services.siwes_configuration_proposal import (
    SIWESConfigurationProposal,
)


class _ProgrammeStub:

    def __init__(self):
        self.id = 101
        self.siwes_configuration = None


class SIWESConfigurationPersistenceTests(unittest.TestCase):

    def setUp(self):
        self.app = create_app('testing')
        self.app_context = self.app.app_context()
        self.app_context.push()

    def tearDown(self):
        db.session.rollback()
        db.session.remove()
        self.app_context.pop()

    def _proposal(self, status="Required"):
        return SIWESConfigurationProposal(
            status=status,
            eligible_level="400 Level",
            duration_months=6,
            timing="After second semester",
            semester=None,
            required_forms="ITF Form 8",
            special_requirements=None,
            verification_source="ITF",
            verification_reference="ITF-001",
            requires_manual_review=False,
            verified=True,
            reason="Verified.",
        )

    def _approved(self, status="Required"):
        return SIWESAdminDecisionResult(
            decision=DECISION_APPROVE,
            accepted=True,
            configuration_status=status,
            requires_manual_review=False,
            reason="Approved.",
        )

    def test_approved_proposal_creates_configuration_object(self):
        programme = _ProgrammeStub()

        configuration = persist_approved_siwes_configuration(
            programme,
            self._proposal(),
            self._approved(),
        )

        self.assertIsNotNone(configuration)
        self.assertEqual(configuration.programme_id, programme.id)
        self.assertEqual(configuration.siwes_status, "Required")
        self.assertEqual(configuration.duration_months, 6)
        self.assertEqual(configuration.eligible_level, "400 Level")
        self.assertEqual(configuration.verification_source, "ITF")

    def test_approved_optional_proposal_is_supported(self):
        programme = _ProgrammeStub()

        configuration = persist_approved_siwes_configuration(
            programme,
            self._proposal(status="Optional"),
            self._approved(status="Optional"),
        )

        self.assertEqual(configuration.siwes_status, "Optional")

    def test_rejected_decision_cannot_persist(self):
        programme = _ProgrammeStub()
        decision = SIWESAdminDecisionResult(
            decision="reject",
            accepted=True,
            configuration_status=None,
            requires_manual_review=False,
            reason="Rejected.",
        )

        with self.assertRaises(SIWESConfigurationPersistenceError):
            persist_approved_siwes_configuration(
                programme,
                self._proposal(),
                decision,
            )

    def test_unaccepted_approval_cannot_persist(self):
        programme = _ProgrammeStub()
        decision = SIWESAdminDecisionResult(
            decision=DECISION_APPROVE,
            accepted=False,
            configuration_status=None,
            requires_manual_review=True,
            reason="Pending.",
        )

        with self.assertRaises(SIWESConfigurationPersistenceError):
            persist_approved_siwes_configuration(
                programme,
                self._proposal(),
                decision,
            )

    def test_status_mismatch_cannot_persist(self):
        programme = _ProgrammeStub()

        with self.assertRaises(SIWESConfigurationPersistenceError):
            persist_approved_siwes_configuration(
                programme,
                self._proposal(status="Required"),
                self._approved(status="Optional"),
            )

    def test_unverified_proposal_cannot_persist(self):
        programme = _ProgrammeStub()
        proposal = SIWESConfigurationProposal(
            status="Required",
            eligible_level="400 Level",
            duration_months=6,
            timing=None,
            semester=None,
            required_forms=None,
            special_requirements=None,
            verification_source="ITF",
            verification_reference="ITF-001",
            requires_manual_review=True,
            verified=False,
            reason="Not verified.",
        )

        with self.assertRaises(SIWESConfigurationPersistenceError):
            persist_approved_siwes_configuration(
                programme,
                proposal,
                self._approved(),
            )

    def test_manual_review_proposal_cannot_persist(self):
        programme = _ProgrammeStub()
        proposal = SIWESConfigurationProposal(
            status="Required",
            eligible_level="400 Level",
            duration_months=6,
            timing=None,
            semester=None,
            required_forms=None,
            special_requirements=None,
            verification_source="ITF",
            verification_reference="ITF-001",
            requires_manual_review=True,
            verified=True,
            reason="Manual review required.",
        )

        with self.assertRaises(SIWESConfigurationPersistenceError):
            persist_approved_siwes_configuration(
                programme,
                proposal,
                self._approved(),
            )


if __name__ == "__main__":
    unittest.main()
