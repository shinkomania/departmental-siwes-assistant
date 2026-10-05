"""
Focused tests for the pure SIWES configuration proposal service.
"""

import unittest

from services.siwes_configuration_proposal import (
    SIWESConfigurationProposalError,
    build_siwes_configuration_proposal,
)
from services.siwes_verification import (
    STATUS_NO_SIWES,
    STATUS_PENDING,
    STATUS_REQUIRED,
    STATUS_OPTIONAL,
    SIWESVerificationResult,
)


class SIWESConfigurationProposalTests(unittest.TestCase):

    def required_result(self):
        return SIWESVerificationResult(
            status=STATUS_REQUIRED,
            verified=True,
            requires_manual_review=False,
            reason="Evidence supports Required SIWES.",
        )

    def pending_result(self):
        return SIWESVerificationResult(
            status=STATUS_PENDING,
            verified=False,
            requires_manual_review=False,
            reason="Evidence is insufficient.",
        )

    def no_siwes_result(self):
        return SIWESVerificationResult(
            status=STATUS_NO_SIWES,
            verified=True,
            requires_manual_review=False,
            reason="Official source states SIWES is not required.",
        )

    def test_required_proposal_is_created(self):
        proposal = build_siwes_configuration_proposal(
            self.required_result(),
            eligible_level="400 Level",
            duration_months=6,
            timing="Second Semester",
            semester="Second Semester",
            verification_source="ITF + Academic Source",
            verification_reference="https://example.edu.ng/programmes",
        )

        self.assertEqual(proposal.status, STATUS_REQUIRED)
        self.assertTrue(proposal.verified)
        self.assertFalse(proposal.requires_manual_review)
        self.assertEqual(proposal.eligible_level, "400 Level")
        self.assertEqual(proposal.duration_months, 6)

    def test_required_requires_eligible_level(self):
        with self.assertRaises(SIWESConfigurationProposalError):
            build_siwes_configuration_proposal(
                self.required_result(),
                verification_source="ITF",
                verification_reference="https://example.com",
            )

    def test_confirmed_status_requires_source(self):
        with self.assertRaises(SIWESConfigurationProposalError):
            build_siwes_configuration_proposal(
                self.required_result(),
                eligible_level="400 Level",
                verification_reference="https://example.com",
            )

    def test_confirmed_status_requires_reference(self):
        with self.assertRaises(SIWESConfigurationProposalError):
            build_siwes_configuration_proposal(
                self.required_result(),
                eligible_level="400 Level",
                verification_source="ITF",
            )

    def test_pending_does_not_require_verification_provenance(self):
        proposal = build_siwes_configuration_proposal(
            self.pending_result(),
        )

        self.assertEqual(proposal.status, STATUS_PENDING)
        self.assertFalse(proposal.verified)
        self.assertFalse(proposal.requires_manual_review)

    def test_pending_preserves_optional_provenance(self):
        proposal = build_siwes_configuration_proposal(
            self.pending_result(),
            verification_source="ITF",
            verification_reference="https://example.com",
        )

        self.assertEqual(proposal.status, STATUS_PENDING)
        self.assertEqual(proposal.verification_source, "ITF")
        self.assertEqual(
            proposal.verification_reference,
            "https://example.com",
        )

    def test_no_siwes_proposal_is_created(self):
        proposal = build_siwes_configuration_proposal(
            self.no_siwes_result(),
            verification_source="Official Institution Source",
            verification_reference="https://example.edu.ng/siwes",
        )

        self.assertEqual(proposal.status, STATUS_NO_SIWES)
        self.assertTrue(proposal.verified)

    def test_invalid_duration_is_rejected(self):
        with self.assertRaises(SIWESConfigurationProposalError):
            build_siwes_configuration_proposal(
                self.required_result(),
                eligible_level="400 Level",
                duration_months=0,
                verification_source="ITF",
                verification_reference="https://example.com",
            )

    def test_non_integer_duration_is_rejected(self):
        with self.assertRaises(SIWESConfigurationProposalError):
            build_siwes_configuration_proposal(
                self.required_result(),
                eligible_level="400 Level",
                duration_months="6",
                verification_source="ITF",
                verification_reference="https://example.com",
            )

    def test_invalid_verification_result_is_rejected(self):
        with self.assertRaises(SIWESConfigurationProposalError):
            build_siwes_configuration_proposal(
                None,
            )


    def test_verified_optional_produces_optional_proposal(self):
        verification = SIWESVerificationResult(
            status=STATUS_OPTIONAL,
            verified=True,
            requires_manual_review=False,
            reason="Verified Optional.",
        )

        proposal = build_siwes_configuration_proposal(
            verification,
            verification_source="ITF",
            verification_reference="ITF-OPTIONAL-001",
        )

        self.assertEqual(proposal.status, STATUS_OPTIONAL)
        self.assertTrue(proposal.verified)
        self.assertFalse(proposal.requires_manual_review)

if __name__ == "__main__":
    unittest.main()
