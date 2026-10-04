import unittest
from types import SimpleNamespace

from services.siwes_admin_review_preparation import (
    build_siwes_admin_review_context,
)


class SIWESAdminReviewPreparationTests(unittest.TestCase):

    def _programme(self):
        institution = SimpleNamespace(
            name="Example University"
        )

        academic_unit = SimpleNamespace(
            name="Faculty of Engineering",
            institution=institution,
        )

        department = SimpleNamespace(
            name="Computer Engineering",
            academic_unit=academic_unit,
        )

        return SimpleNamespace(
            name="Computer Engineering",
            award="B.Eng.",
            department=department,
        )

    def test_builds_complete_hierarchy_context(self):
        context = build_siwes_admin_review_context(
            self._programme()
        )

        self.assertEqual(
            context.institution_name,
            "Example University",
        )
        self.assertEqual(
            context.academic_unit_name,
            "Faculty of Engineering",
        )
        self.assertEqual(
            context.department_name,
            "Computer Engineering",
        )
        self.assertEqual(
            context.programme_name,
            "Computer Engineering",
        )
        self.assertEqual(
            context.programme_award,
            "B.Eng.",
        )

    def test_review_context_contains_evidence(self):
        context = build_siwes_admin_review_context(
            self._programme()
        )

        self.assertIsNotNone(context.evidence)
        self.assertIsNotNone(context.evidence.evidence)

    def test_review_context_contains_verification(self):
        context = build_siwes_admin_review_context(
            self._programme()
        )

        self.assertIsNotNone(context.verification)
        self.assertIsNotNone(context.verification.status)

    def test_review_context_contains_proposal(self):
        context = build_siwes_admin_review_context(
            self._programme()
        )

        self.assertIsNotNone(context.proposal)
        self.assertEqual(
            context.proposal.status,
            context.verification.status,
        )

    def test_missing_department_is_rejected(self):
        programme = SimpleNamespace(
            name="Computer Engineering",
            award="B.Eng.",
            department=None,
        )

        with self.assertRaises(ValueError):
            build_siwes_admin_review_context(programme)

    def test_missing_academic_unit_is_rejected(self):
        department = SimpleNamespace(
            name="Computer Engineering",
            academic_unit=None,
        )

        programme = SimpleNamespace(
            name="Computer Engineering",
            award="B.Eng.",
            department=department,
        )

        with self.assertRaises(ValueError):
            build_siwes_admin_review_context(programme)

    def test_missing_institution_is_rejected(self):
        academic_unit = SimpleNamespace(
            name="Faculty of Engineering",
            institution=None,
        )

        department = SimpleNamespace(
            name="Computer Engineering",
            academic_unit=academic_unit,
        )

        programme = SimpleNamespace(
            name="Computer Engineering",
            award="B.Eng.",
            department=department,
        )

        with self.assertRaises(ValueError):
            build_siwes_admin_review_context(programme)

    def test_no_database_object_is_created(self):
        context = build_siwes_admin_review_context(
            self._programme()
        )

        self.assertIsNotNone(context)
        self.assertFalse(
            hasattr(context.proposal, "save")
        )

    def test_optional_award_is_supported(self):
        programme = self._programme()
        programme.award = None

        context = build_siwes_admin_review_context(
            programme
        )

        self.assertIsNone(context.programme_award)

    def test_exact_source_records_can_be_passed(self):
        institution_record = SimpleNamespace(
            external_name="Example University",
            external_identifier="itf:university:1",
        )

        course_record = SimpleNamespace(
            course_name="Computer Engineering",
            external_identifier="itf:nuc:computer-engineering",
            regulator="NUC",
            discipline="Engineering",
        )

        context = build_siwes_admin_review_context(
            self._programme(),
            itf_institution_records=[institution_record],
            itf_course_records=[course_record],
        )

        self.assertIsNotNone(
            context.evidence.matched_itf_institution
        )
        self.assertIsNotNone(
            context.evidence.matched_itf_discipline
        )


if __name__ == "__main__":
    unittest.main()
