import unittest

from app import create_app
from models import DataSource, db

from services.academic_regulator_registry import (
    get_regulator,
)
from services.academic_regulator_source import (
    AcademicRegulatorSourceError,
    ensure_regulator_data_source,
    ensure_registered_regulator_data_source,
)


class AcademicRegulatorSourceTests(unittest.TestCase):

    def setUp(self):
        self.app = create_app("testing")
        self.context = self.app.app_context()
        self.context.push()
        db.create_all()

    def tearDown(self):
        db.session.rollback()
        db.session.remove()
        db.drop_all()
        self.context.pop()

    def test_new_regulator_source_is_added_without_commit(self):
        regulator = get_regulator("NUC")

        source = ensure_regulator_data_source(
            regulator,
        )

        self.assertIsNotNone(source)
        self.assertEqual(
            source.name,
            regulator.source_name,
        )
        self.assertEqual(
            source.source_type,
            regulator.source_type,
        )
        self.assertEqual(
            source.authority_name,
            regulator.name,
        )
        self.assertEqual(
            source.base_url,
            regulator.adapter_class.directory_url,
        )
        self.assertTrue(source.is_active)

        self.assertIn(
            source,
            db.session.new,
        )
        self.assertIsNone(source.id)

    def test_existing_regulator_source_is_reused(self):
        regulator = get_regulator("NBTE")

        first = ensure_regulator_data_source(
            regulator,
        )

        db.session.flush()

        second = ensure_regulator_data_source(
            regulator,
        )

        self.assertIs(
            first,
            second,
        )

        sources = DataSource.query.filter_by(
            name=regulator.source_name,
        ).all()

        self.assertEqual(
            len(sources),
            1,
        )

    def test_registered_regulator_lookup_is_supported(self):
        source = ensure_registered_regulator_data_source(
            "NCCE",
        )

        self.assertEqual(
            source.name,
            "National Commission for Colleges of Education",
        )

    def test_regulator_lookup_is_case_insensitive(self):
        source = ensure_registered_regulator_data_source(
            "nuc",
        )

        self.assertEqual(
            source.name,
            "Nigerian Universities Commission",
        )

    def test_unknown_regulator_fails_safely(self):
        with self.assertRaises(
            AcademicRegulatorSourceError
        ):
            ensure_registered_regulator_data_source(
                "UNKNOWN",
            )

    def test_invalid_definition_fails_safely(self):
        with self.assertRaises(
            AcademicRegulatorSourceError
        ):
            ensure_regulator_data_source(
                object(),
            )

    def test_provisioning_does_not_refresh_adapter(self):
        regulator = get_regulator("NUC")

        original_fetch = (
            regulator.adapter_class.fetch_directory_html
        )

        def fail_if_called(*args, **kwargs):
            raise AssertionError(
                "DataSource provisioning must not fetch "
                "the regulator directory."
            )

        regulator.adapter_class.fetch_directory_html = (
            fail_if_called
        )

        try:
            source = ensure_regulator_data_source(
                regulator,
            )

            self.assertEqual(
                source.name,
                regulator.source_name,
            )
        finally:
            regulator.adapter_class.fetch_directory_html = (
                original_fetch
            )

    def test_provisioning_does_not_commit(self):
        regulator = get_regulator("NUC")

        ensure_regulator_data_source(
            regulator,
        )

        self.assertFalse(
            db.session.new is None
        )

        db.session.rollback()

        source = DataSource.query.filter_by(
            name=regulator.source_name,
        ).first()

        self.assertIsNone(source)


if __name__ == "__main__":
    unittest.main()


