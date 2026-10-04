"""
Focused tests for the pure SIWES verification resolver.
"""

import unittest

from services.siwes_verification import (
    STATUS_NO_SIWES,
    STATUS_PENDING,
    STATUS_REQUIRED,
    SIWESVerificationEvidence,
    resolve_siwes_verification,
)


class SIWESVerificationTests(unittest.TestCase):

    def test_itf_and_regulatory_programme_evidence_establishes_required(self):
        result = resolve_siwes_verification(
            SIWESVerificationEvidence(
                itf_institution_match=True,
                itf_discipline_match=True,
                regulatory_programme_match=True,
            )
        )

        self.assertEqual(result.status, STATUS_REQUIRED)
        self.assertTrue(result.verified)
        self.assertFalse(result.requires_manual_review)

    def test_itf_and_institution_programme_evidence_establishes_required(self):
        result = resolve_siwes_verification(
            SIWESVerificationEvidence(
                itf_institution_match=True,
                itf_discipline_match=True,
                institution_official_programme_match=True,
            )
        )

        self.assertEqual(result.status, STATUS_REQUIRED)
        self.assertTrue(result.verified)
        self.assertFalse(result.requires_manual_review)

    def test_explicit_institutional_requirement_is_accepted(self):
        result = resolve_siwes_verification(
            SIWESVerificationEvidence(
                itf_institution_match=True,
                itf_discipline_match=True,
                regulatory_programme_match=True,
                institution_official_siwes_requirement=True,
            )
        )

        self.assertEqual(result.status, STATUS_REQUIRED)
        self.assertTrue(result.verified)
        self.assertFalse(result.requires_manual_review)

    def test_explicit_no_siwes_rule_prevents_required(self):
        result = resolve_siwes_verification(
            SIWESVerificationEvidence(
                itf_institution_match=True,
                itf_discipline_match=True,
                regulatory_programme_match=True,
                institution_official_siwes_requirement=False,
            )
        )

        self.assertEqual(result.status, STATUS_NO_SIWES)
        self.assertTrue(result.verified)
        self.assertFalse(result.requires_manual_review)

    def test_conflicting_evidence_requires_manual_review(self):
        result = resolve_siwes_verification(
            SIWESVerificationEvidence(
                itf_institution_match=True,
                itf_discipline_match=True,
                regulatory_programme_match=True,
                conflicting_evidence=True,
            )
        )

        self.assertEqual(result.status, STATUS_PENDING)
        self.assertFalse(result.verified)
        self.assertTrue(result.requires_manual_review)

    def test_itf_without_programme_identity_remains_pending(self):
        result = resolve_siwes_verification(
            SIWESVerificationEvidence(
                itf_institution_match=True,
                itf_discipline_match=True,
            )
        )

        self.assertEqual(result.status, STATUS_PENDING)
        self.assertFalse(result.verified)
        self.assertFalse(result.requires_manual_review)

    def test_programme_identity_without_itf_applicability_remains_pending(self):
        result = resolve_siwes_verification(
            SIWESVerificationEvidence(
                regulatory_programme_match=True,
            )
        )

        self.assertEqual(result.status, STATUS_PENDING)
        self.assertFalse(result.verified)

    def test_manual_required_status_is_preserved(self):
        result = resolve_siwes_verification(
            SIWESVerificationEvidence(
                manual_status=STATUS_REQUIRED,
            )
        )

        self.assertEqual(result.status, STATUS_REQUIRED)
        self.assertTrue(result.verified)
        self.assertFalse(result.requires_manual_review)

    def test_manual_no_siwes_status_is_preserved(self):
        result = resolve_siwes_verification(
            SIWESVerificationEvidence(
                manual_status=STATUS_NO_SIWES,
            )
        )

        self.assertEqual(result.status, STATUS_NO_SIWES)
        self.assertTrue(result.verified)
        self.assertFalse(result.requires_manual_review)

    def test_invalid_manual_status_is_rejected(self):
        with self.assertRaises(ValueError):
            resolve_siwes_verification(
                SIWESVerificationEvidence(
                    manual_status="Definitely SIWES",
                )
            )


if __name__ == "__main__":
    unittest.main()
