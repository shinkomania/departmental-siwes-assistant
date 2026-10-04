"""
Focused tests for the pure SIWES evidence collector.
"""

import unittest

from services.siwes_evidence_collector import (
    collect_siwes_evidence,
    find_exact_name_match,
)


class FakeRecord:
    def __init__(self, name, identifier=None):
        self.external_name = name
        self.external_identifier = identifier


class SIWESEvidenceCollectorTests(unittest.TestCase):

    def test_exact_institution_match_is_detected(self):
        records = [
            FakeRecord(
                "Ahmadu Bello University, Zaria",
                "ITF-001",
            )
        ]

        result = collect_siwes_evidence(
            institution_name="Ahmadu Bello University, Zaria",
            programme_name="Computer Engineering",
            itf_institution_records=records,
        )

        self.assertTrue(result.evidence.itf_institution_match)
        self.assertIsNotNone(result.matched_itf_institution)

    def test_case_and_whitespace_normalization_is_allowed(self):
        records = [
            FakeRecord(
                "  Ahmadu   Bello University, Zaria  ",
                "ITF-001",
            )
        ]

        result = collect_siwes_evidence(
            institution_name="ahmadu bello university, zaria",
            programme_name="Computer Engineering",
            itf_institution_records=records,
        )

        self.assertTrue(result.evidence.itf_institution_match)

    def test_exact_itf_discipline_match_is_detected(self):
        records = [
            FakeRecord(
                "Computer Engineering",
                "NUC-ENGINEERING-AND-TECHNOLOGY-COMPUTER-ENGINEERING",
            )
        ]

        result = collect_siwes_evidence(
            institution_name="Ahmadu Bello University, Zaria",
            programme_name="Computer Engineering",
            itf_course_records=records,
        )

        self.assertTrue(result.evidence.itf_discipline_match)
        self.assertIsNotNone(result.matched_itf_discipline)

    def test_similar_but_different_programme_names_do_not_match(self):
        records = [
            FakeRecord(
                "Computer Engineering Technology",
                "NBTE-ENGINEERING-TECHNOLOGY-COMPUTER-ENGINEERING-TECHNOLOGY",
            )
        ]

        result = collect_siwes_evidence(
            institution_name="Example Polytechnic",
            programme_name="Computer Engineering",
            itf_course_records=records,
        )

        self.assertFalse(result.evidence.itf_discipline_match)

    def test_regulatory_programme_match_is_detected(self):
        records = [
            FakeRecord(
                "Computer Engineering",
                "REG-001",
            )
        ]

        result = collect_siwes_evidence(
            institution_name="Example University",
            programme_name="Computer Engineering",
            regulatory_programme_records=records,
        )

        self.assertTrue(result.evidence.regulatory_programme_match)
        self.assertIsNotNone(result.matched_regulatory_programme)

    def test_missing_evidence_is_conservative(self):
        result = collect_siwes_evidence(
            institution_name="Example University",
            programme_name="Computer Engineering",
        )

        self.assertFalse(result.evidence.itf_institution_match)
        self.assertFalse(result.evidence.itf_discipline_match)
        self.assertFalse(result.evidence.regulatory_programme_match)

    def test_explicit_requirement_is_preserved(self):
        result = collect_siwes_evidence(
            institution_name="Example University",
            programme_name="Computer Engineering",
            institution_official_siwes_requirement=True,
        )

        self.assertTrue(
            result.evidence.institution_official_siwes_requirement
        )

    def test_conflict_flag_is_preserved(self):
        result = collect_siwes_evidence(
            institution_name="Example University",
            programme_name="Computer Engineering",
            conflicting_evidence=True,
        )

        self.assertTrue(result.evidence.conflicting_evidence)

    def test_empty_expected_name_does_not_match(self):
        records = [FakeRecord("Computer Engineering")]

        self.assertIsNone(
            find_exact_name_match(records, "")
        )


if __name__ == "__main__":
    unittest.main()
