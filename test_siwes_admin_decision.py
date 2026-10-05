import unittest

from services.siwes_admin_decision import (
    DECISION_APPROVE,
    DECISION_REJECT,
    resolve_siwes_admin_decision,
)
from services.siwes_verification import (
    STATUS_NO_SIWES,
    STATUS_OPTIONAL,
    STATUS_PENDING,
    STATUS_REQUIRED,
    SIWESVerificationResult,
)


class SIWESAdminDecisionTests(unittest.TestCase):

    def test_verified_required_can_be_approved(self):
        verification = SIWESVerificationResult(
            status=STATUS_REQUIRED,
            verified=True,
            requires_manual_review=False,
            reason="Verified Required.",
        )

        result = resolve_siwes_admin_decision(
            verification,
            DECISION_APPROVE,
        )

        self.assertTrue(result.accepted)
        self.assertEqual(result.configuration_status, STATUS_REQUIRED)
        self.assertFalse(result.requires_manual_review)

    def test_verified_optional_can_be_approved(self):
        verification = SIWESVerificationResult(
            status=STATUS_OPTIONAL,
            verified=True,
            requires_manual_review=False,
            reason="Verified Optional.",
        )

        result = resolve_siwes_admin_decision(
            verification,
            DECISION_APPROVE,
        )

        self.assertTrue(result.accepted)
        self.assertEqual(result.configuration_status, STATUS_OPTIONAL)

    def test_pending_cannot_be_approved(self):
        verification = SIWESVerificationResult(
            status=STATUS_PENDING,
            verified=False,
            requires_manual_review=True,
            reason="Pending.",
        )

        result = resolve_siwes_admin_decision(
            verification,
            DECISION_APPROVE,
        )

        self.assertFalse(result.accepted)
        self.assertIsNone(result.configuration_status)
        self.assertTrue(result.requires_manual_review)

    def test_unverified_required_cannot_be_approved(self):
        verification = SIWESVerificationResult(
            status=STATUS_REQUIRED,
            verified=False,
            requires_manual_review=True,
            reason="Not verified.",
        )

        result = resolve_siwes_admin_decision(
            verification,
            DECISION_APPROVE,
        )

        self.assertFalse(result.accepted)
        self.assertTrue(result.requires_manual_review)

    def test_no_siwes_cannot_be_approved_as_siwes(self):
        verification = SIWESVerificationResult(
            status=STATUS_NO_SIWES,
            verified=True,
            requires_manual_review=False,
            reason="Official source says no SIWES.",
        )

        result = resolve_siwes_admin_decision(
            verification,
            DECISION_APPROVE,
        )

        self.assertFalse(result.accepted)
        self.assertIsNone(result.configuration_status)
        self.assertTrue(result.requires_manual_review)

    def test_reject_does_not_become_no_siwes(self):
        verification = SIWESVerificationResult(
            status=STATUS_PENDING,
            verified=False,
            requires_manual_review=True,
            reason="Pending.",
        )

        result = resolve_siwes_admin_decision(
            verification,
            DECISION_REJECT,
        )

        self.assertTrue(result.accepted)
        self.assertIsNone(result.configuration_status)
        self.assertEqual(result.decision, DECISION_REJECT)

    def test_invalid_decision_is_rejected(self):
        verification = SIWESVerificationResult(
            status=STATUS_REQUIRED,
            verified=True,
            requires_manual_review=False,
            reason="Verified Required.",
        )

        with self.assertRaises(ValueError):
            resolve_siwes_admin_decision(
                verification,
                "invalid",
            )

    def test_missing_decision_is_rejected(self):
        verification = SIWESVerificationResult(
            status=STATUS_REQUIRED,
            verified=True,
            requires_manual_review=False,
            reason="Verified Required.",
        )

        with self.assertRaises(ValueError):
            resolve_siwes_admin_decision(
                verification,
                "",
            )


if __name__ == "__main__":
    unittest.main()
