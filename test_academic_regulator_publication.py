import unittest

from models import DataSource
from models.db import db

from services.academic_regulator_publication import (
    AcademicRegulatorPublicationCoordinator,
    AcademicRegulatorPublicationError,
)
from services.academic_regulator_refresh import (
    AcademicRegulatorRefreshResult,
)


class AcademicRegulatorPublicationCoordinatorTests(unittest.TestCase):

    def setUp(self):
        from app import create_app

        self.app = create_app("testing")

        self.context = self.app.app_context()
        self.context.push()

        db.create_all()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.context.pop()

    def _refresh_result(self, records=()):
        return AcademicRegulatorRefreshResult(
            regulator_key="NUC",
            source_name="Nigerian Universities Commission",
            record_count=len(records),
            records=tuple(records),
        )

    def test_rejects_invalid_refresh_result(self):
        coordinator = AcademicRegulatorPublicationCoordinator(
            db.session
        )

        with self.assertRaises(
            AcademicRegulatorPublicationError
        ):
            coordinator.publish_refresh_result(
                object()
            )

    def test_empty_refresh_result_creates_or_reuses_datasource(self):
        coordinator = AcademicRegulatorPublicationCoordinator(
            db.session
        )

        result = coordinator.publish_refresh_result(
            self._refresh_result()
        )

        self.assertEqual(
            result.regulator_key,
            "NUC",
        )

        self.assertEqual(
            result.source_name,
            "Nigerian Universities Commission",
        )

        self.assertEqual(
            result.candidate_count,
            0,
        )

        self.assertEqual(
            result.publication_results,
            (),
        )

        self.assertIsNotNone(
            result.data_source_id
        )

        source = db.session.get(
            DataSource,
            result.data_source_id,
        )

        self.assertIsNotNone(source)

        self.assertEqual(
            source.name,
            "Nigerian Universities Commission",
        )

    def test_dry_run_does_not_create_institution(self):
        from services.academic_directory_import import (
            AcademicDirectorySourceRecord,
        )
        from models import Institution

        record = AcademicDirectorySourceRecord(
            source_name="Nigerian Universities Commission",
            source_type="National Academic Directory",
            external_identifier="NUC-TEST-001",
            external_name="Test University",
            reference_url="https://example.test/nuc",
            source_snapshot={
                "external_identifier": "NUC-TEST-001",
            },
        )

        coordinator = AcademicRegulatorPublicationCoordinator(
            db.session
        )

        result = coordinator.publish_refresh_result(
            self._refresh_result(
                records=(record,)
            ),
            dry_run=True,
        )

        self.assertEqual(
            result.candidate_count,
            1,
        )

        self.assertEqual(
            len(result.publication_results),
            1,
        )

        self.assertEqual(
            result.publication_results[0].result,
            "DRY_RUN_NEW_HIERARCHY",
        )

        self.assertIsNone(
            Institution.query.filter_by(
                name="Test University"
            ).first()
        )

    def test_explicit_publication_creates_pending_institution(self):
        from services.academic_directory_import import (
            AcademicDirectorySourceRecord,
        )
        from models import Institution

        record = AcademicDirectorySourceRecord(
            source_name="Nigerian Universities Commission",
            source_type="National Academic Directory",
            external_identifier="NUC-TEST-002",
            external_name="Published Test University",
            reference_url="https://example.test/nuc",
            source_snapshot={
                "external_identifier": "NUC-TEST-002",
            },
        )

        coordinator = AcademicRegulatorPublicationCoordinator(
            db.session
        )

        result = coordinator.publish_refresh_result(
            self._refresh_result(
                records=(record,)
            )
        )

        self.assertEqual(
            result.candidate_count,
            1,
        )

        self.assertEqual(
            result.published_count,
            1,
        )

        publication = result.publication_results[0]

        self.assertEqual(
            publication.result,
            "PUBLISHED",
        )

        institution = Institution.query.filter_by(
            name="Published Test University"
        ).first()

        self.assertIsNotNone(
            institution
        )

        self.assertEqual(
            institution.directory_status,
            "Pending Verification",
        )

    def test_publication_never_commits_automatically(self):
        from services.academic_directory_import import (
            AcademicDirectorySourceRecord,
        )
        from models import Institution

        record = AcademicDirectorySourceRecord(
            source_name="Nigerian Universities Commission",
            source_type="National Academic Directory",
            external_identifier="NUC-TEST-003",
            external_name="Uncommitted Test University",
            reference_url="https://example.test/nuc",
            source_snapshot={
                "external_identifier": "NUC-TEST-003",
            },
        )

        coordinator = AcademicRegulatorPublicationCoordinator(
            db.session
        )

        coordinator.publish_refresh_result(
            self._refresh_result(
                records=(record,)
            )
        )

        self.assertIsNotNone(
            Institution.query.filter_by(
                name="Uncommitted Test University"
            ).first()
        )

        db.session.rollback()

        self.assertIsNone(
            Institution.query.filter_by(
                name="Uncommitted Test University"
            ).first()
        )


if __name__ == "__main__":
    unittest.main()
