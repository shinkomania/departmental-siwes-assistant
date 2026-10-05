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


class ThreeRegulatorBridgeTests(unittest.TestCase):

    def _record(
        self,
        source_name,
        source_type,
        identifier,
        name,
    ):
        return AcademicDirectorySourceRecord(
            source_name=source_name,
            source_type=source_type,
            external_identifier=identifier,
            external_name=name,
            reference_url="https://example.test/source",
            source_snapshot={
                "regulator": source_name,
            },
        )

    def test_nuc_record_converts(self):
        record = self._record(
            "Nigerian Universities Commission",
            "National Academic Directory",
            "NUC-001",
            "Example Federal University",
        )

        candidate = (
            AcademicRegulatorHierarchyBridge
            .to_institution_candidate(record)
        )

        self.assertIsInstance(
            candidate,
            AcademicHierarchySourceRecord,
        )
        self.assertEqual(
            candidate.institution_name,
            "Example Federal University",
        )
        self.assertEqual(
            candidate.external_identifier,
            "NUC-001",
        )

    def test_nbte_record_converts(self):
        record = self._record(
            "National Board for Technical Education",
            "National Academic Directory",
            "NBTE-001",
            "Example Polytechnic",
        )

        candidate = (
            AcademicRegulatorHierarchyBridge
            .to_institution_candidate(record)
        )

        self.assertIsInstance(
            candidate,
            AcademicHierarchySourceRecord,
        )
        self.assertEqual(
            candidate.institution_name,
            "Example Polytechnic",
        )
        self.assertEqual(
            candidate.external_identifier,
            "NBTE-001",
        )

    def test_ncce_record_converts(self):
        record = self._record(
            "National Commission for Colleges of Education",
            "National Academic Directory",
            "NCCE-001",
            "Example College of Education",
        )

        candidate = (
            AcademicRegulatorHierarchyBridge
            .to_institution_candidate(record)
        )

        self.assertIsInstance(
            candidate,
            AcademicHierarchySourceRecord,
        )
        self.assertEqual(
            candidate.institution_name,
            "Example College of Education",
        )
        self.assertEqual(
            candidate.external_identifier,
            "NCCE-001",
        )

    def test_all_three_remain_institution_only(self):
        records = [
            self._record(
                "Nigerian Universities Commission",
                "National Academic Directory",
                "NUC-001",
                "Example University",
            ),
            self._record(
                "National Board for Technical Education",
                "National Academic Directory",
                "NBTE-001",
                "Example Polytechnic",
            ),
            self._record(
                "National Commission for Colleges of Education",
                "National Academic Directory",
                "NCCE-001",
                "Example College",
            ),
        ]

        candidates = (
            AcademicRegulatorHierarchyBridge
            .to_institution_candidates(records)
        )

        self.assertEqual(len(candidates), 3)

        for candidate in candidates:
            self.assertIsNone(candidate.academic_unit_name)
            self.assertIsNone(candidate.department_name)
            self.assertIsNone(candidate.programme_name)
            self.assertIsNone(candidate.programme_award)
            self.assertIsNone(candidate.programme_duration_years)


if __name__ == "__main__":
    unittest.main()
