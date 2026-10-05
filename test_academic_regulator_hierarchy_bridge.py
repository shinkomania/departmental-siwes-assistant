import unittest

from services.academic_directory_import import (
    AcademicDirectorySourceRecord,
)
from services.academic_hierarchy_source import (
    AcademicHierarchySourceRecord,
)
from services.academic_regulator_hierarchy_bridge import (
    AcademicRegulatorHierarchyBridge,
)


class AcademicRegulatorHierarchyBridgeTests(unittest.TestCase):

    def _record(self):
        return AcademicDirectorySourceRecord(
            source_name="Nigerian Universities Commission",
            source_type="National Academic Directory",
            external_identifier="NUC-001",
            external_name="Example University",
            reference_url="https://example.test/university",
            source_snapshot={
                "ownership": "Federal",
                "state": "Kaduna",
            },
        )

    def test_creates_institution_only_hierarchy_candidate(self):
        candidate = (
            AcademicRegulatorHierarchyBridge
            .to_institution_candidate(self._record())
        )

        self.assertIsInstance(
            candidate,
            AcademicHierarchySourceRecord,
        )

        self.assertEqual(
            candidate.institution_name,
            "Example University",
        )

        self.assertEqual(
            candidate.external_identifier,
            "NUC-001",
        )

        self.assertIsNone(
            candidate.academic_unit_name,
        )

        self.assertIsNone(
            candidate.department_name,
        )

        self.assertIsNone(
            candidate.programme_name,
        )

    def test_preserves_source_metadata(self):
        candidate = (
            AcademicRegulatorHierarchyBridge
            .to_institution_candidate(self._record())
        )

        self.assertEqual(
            candidate.source_name,
            "Nigerian Universities Commission",
        )

        self.assertEqual(
            candidate.source_type,
            "National Academic Directory",
        )

        self.assertEqual(
            candidate.reference_url,
            "https://example.test/university",
        )

        self.assertEqual(
            candidate.source_snapshot["ownership"],
            "Federal",
        )

    def test_does_not_infer_siwes_or_programme_information(self):
        candidate = (
            AcademicRegulatorHierarchyBridge
            .to_institution_candidate(self._record())
        )

        self.assertIsNone(candidate.programme_name)
        self.assertIsNone(candidate.programme_award)
        self.assertIsNone(candidate.programme_duration_years)

    def test_multiple_records_are_converted(self):
        records = [
            self._record(),
            AcademicDirectorySourceRecord(
                source_name="National Commission for Colleges of Education",
                source_type="National Colleges of Education Directory",
                external_identifier="NCCE-001",
                external_name="Example College of Education",
                reference_url="https://example.test/college",
                source_snapshot={
                    "state": "Kaduna",
                },
            ),
        ]

        candidates = (
            AcademicRegulatorHierarchyBridge
            .to_institution_candidates(records)
        )

        self.assertEqual(len(candidates), 2)

        self.assertEqual(
            candidates[0].institution_name,
            "Example University",
        )

        self.assertEqual(
            candidates[1].institution_name,
            "Example College of Education",
        )

    def test_rejects_wrong_record_type(self):
        with self.assertRaises(TypeError):
            AcademicRegulatorHierarchyBridge.to_institution_candidate(
                {"external_name": "Invalid"}
            )


if __name__ == "__main__":
    unittest.main()
