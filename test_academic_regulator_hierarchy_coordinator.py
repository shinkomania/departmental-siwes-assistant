import unittest
from unittest.mock import patch

from services.academic_directory_import import (
    AcademicDirectorySourceRecord,
)
from services.academic_regulator_hierarchy_coordinator import (
    AcademicRegulatorHierarchyCoordinator,
)
from services.academic_regulator_refresh import (
    AcademicRegulatorRefreshResult,
)


class AcademicRegulatorHierarchyCoordinatorTests(unittest.TestCase):

    def _record(
        self,
        source_name,
        identifier,
        name,
    ):
        return AcademicDirectorySourceRecord(
            source_name=source_name,
            source_type="National Academic Directory",
            external_identifier=identifier,
            external_name=name,
            reference_url="https://example.test/source",
            source_snapshot={
                "source": source_name,
            },
        )

    def test_refresh_results_are_converted_to_candidates(self):
        refresh_results = {
            "NUC": AcademicRegulatorRefreshResult(
                regulator_key="NUC",
                source_name="Nigerian Universities Commission",
                record_count=1,
                records=(
                    self._record(
                        "Nigerian Universities Commission",
                        "NUC-001",
                        "Example University",
                    ),
                ),
            ),
            "NBTE": AcademicRegulatorRefreshResult(
                regulator_key="NBTE",
                source_name="National Board for Technical Education",
                record_count=1,
                records=(
                    self._record(
                        "National Board for Technical Education",
                        "NBTE-001",
                        "Example Polytechnic",
                    ),
                ),
            ),
            "NCCE": AcademicRegulatorRefreshResult(
                regulator_key="NCCE",
                source_name=(
                    "National Commission for Colleges of Education"
                ),
                record_count=1,
                records=(
                    self._record(
                        "National Commission for Colleges of Education",
                        "NCCE-001",
                        "Example College of Education",
                    ),
                ),
            ),
        }

        with patch(
            "services.academic_regulator_hierarchy_coordinator."
            "refresh_all_regulators",
            return_value=refresh_results,
        ):
            result = (
                AcademicRegulatorHierarchyCoordinator
                .refresh_institution_candidates()
            )

        self.assertEqual(
            set(result.keys()),
            {"NUC", "NBTE", "NCCE"},
        )

        self.assertEqual(
            result["NUC"][0].institution_name,
            "Example University",
        )

        self.assertEqual(
            result["NBTE"][0].institution_name,
            "Example Polytechnic",
        )

        self.assertEqual(
            result["NCCE"][0].institution_name,
            "Example College of Education",
        )

    def test_candidates_remain_institution_only(self):
        refresh_results = {
            "NUC": AcademicRegulatorRefreshResult(
                regulator_key="NUC",
                source_name="Nigerian Universities Commission",
                record_count=1,
                records=(
                    self._record(
                        "Nigerian Universities Commission",
                        "NUC-001",
                        "Example University",
                    ),
                ),
            ),
        }

        with patch(
            "services.academic_regulator_hierarchy_coordinator."
            "refresh_all_regulators",
            return_value=refresh_results,
        ):
            result = (
                AcademicRegulatorHierarchyCoordinator
                .refresh_institution_candidates()
            )

        candidate = result["NUC"][0]

        self.assertIsNone(
            candidate.academic_unit_name,
        )
        self.assertIsNone(
            candidate.academic_unit_type,
        )
        self.assertIsNone(
            candidate.department_name,
        )
        self.assertIsNone(
            candidate.programme_name,
        )
        self.assertIsNone(
            candidate.programme_award,
        )
        self.assertIsNone(
            candidate.programme_duration_years,
        )

    def test_empty_regulator_result_produces_empty_candidates(self):
        refresh_results = {
            "NUC": AcademicRegulatorRefreshResult(
                regulator_key="NUC",
                source_name="Nigerian Universities Commission",
                record_count=0,
                records=(),
            ),
            "NBTE": AcademicRegulatorRefreshResult(
                regulator_key="NBTE",
                source_name="National Board for Technical Education",
                record_count=0,
                records=(),
            ),
            "NCCE": AcademicRegulatorRefreshResult(
                regulator_key="NCCE",
                source_name=(
                    "National Commission for Colleges of Education"
                ),
                record_count=0,
                records=(),
            ),
        }

        with patch(
            "services.academic_regulator_hierarchy_coordinator."
            "refresh_all_regulators",
            return_value=refresh_results,
        ):
            result = (
                AcademicRegulatorHierarchyCoordinator
                .refresh_institution_candidates()
            )

        self.assertEqual(result["NUC"], [])
        self.assertEqual(result["NBTE"], [])
        self.assertEqual(result["NCCE"], [])

    def test_refresh_function_is_called_once(self):
        with patch(
            "services.academic_regulator_hierarchy_coordinator."
            "refresh_all_regulators",
            return_value={},
        ) as mocked_refresh:
            result = (
                AcademicRegulatorHierarchyCoordinator
                .refresh_institution_candidates()
            )

        mocked_refresh.assert_called_once_with()
        self.assertEqual(result, {})

    def test_invalid_refresh_result_is_rejected(self):
        invalid_results = {
            "NUC": object(),
        }

        with patch(
            "services.academic_regulator_hierarchy_coordinator."
            "refresh_all_regulators",
            return_value=invalid_results,
        ):
            with self.assertRaises(TypeError):
                (
                    AcademicRegulatorHierarchyCoordinator
                    .refresh_institution_candidates()
                )


if __name__ == "__main__":
    unittest.main()
