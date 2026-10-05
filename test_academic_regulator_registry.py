import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from services.academic_regulator_registry import (
    AcademicRegulatorRegistryError,
    get_all_regulators,
    get_regulator,
)


class AcademicRegulatorRegistryTests(unittest.TestCase):

    def test_all_expected_regulators_are_registered(self):
        regulators = get_all_regulators()

        self.assertEqual(
            [regulator.key for regulator in regulators],
            ["NUC", "NBTE", "NCCE"],
        )

    def test_regulator_keys_are_unique(self):
        regulators = get_all_regulators()
        keys = [regulator.key for regulator in regulators]

        self.assertEqual(len(keys), len(set(keys)))

    def test_nuc_registry_entry(self):
        regulator = get_regulator("NUC")

        self.assertEqual(
            regulator.name,
            "Nigerian Universities Commission",
        )
        self.assertEqual(
            regulator.source_name,
            "Nigerian Universities Commission",
        )
        self.assertIsNotNone(regulator.adapter_class)
        self.assertTrue(regulator.supports_institution_directory)
        self.assertTrue(callable(regulator.refresh))

    def test_nbte_registry_entry(self):
        regulator = get_regulator("NBTE")

        self.assertEqual(
            regulator.name,
            "National Board for Technical Education",
        )
        self.assertEqual(
            regulator.source_name,
            "National Board for Technical Education",
        )
        self.assertIsNotNone(regulator.adapter_class)
        self.assertTrue(regulator.supports_institution_directory)
        self.assertTrue(callable(regulator.refresh))

    def test_ncce_registry_entry(self):
        regulator = get_regulator("NCCE")

        self.assertEqual(
            regulator.name,
            "National Commission for Colleges of Education",
        )
        self.assertEqual(
            regulator.source_name,
            "National Commission for Colleges of Education",
        )
        self.assertIsNotNone(regulator.adapter_class)
        self.assertTrue(regulator.supports_institution_directory)
        self.assertTrue(callable(regulator.refresh))

    def test_lookup_is_case_insensitive(self):
        self.assertEqual(get_regulator("nuc").key, "NUC")
        self.assertEqual(get_regulator("nbte").key, "NBTE")
        self.assertEqual(get_regulator("ncce").key, "NCCE")

    def test_unknown_regulator_fails_safely(self):
        with self.assertRaises(AcademicRegulatorRegistryError):
            get_regulator("UNKNOWN")

    def test_registry_returns_immutable_definition_objects(self):
        regulator = get_regulator("NUC")

        with self.assertRaises(Exception):
            regulator.key = "CHANGED"

    def test_nuc_refresh_uses_adapter_fetch_and_parse_contract(self):
        regulator = get_regulator("NUC")

        adapter = Mock()
        adapter.directory_url = "https://nuc.example/"
        adapter.fetch_directory_html.return_value = "<html>NUC</html>"
        adapter.parse_directory_html.return_value = ["nuc-record"]

        result = regulator.refresh(adapter)

        adapter.fetch_directory_html.assert_called_once_with()
        adapter.parse_directory_html.assert_called_once_with(
            "<html>NUC</html>",
            reference_url="https://nuc.example/",
        )
        self.assertEqual(result, ["nuc-record"])

    def test_nbte_refresh_uses_polytechnic_fetch_contract(self):
        regulator = get_regulator("NBTE")

        adapter = Mock()
        adapter.directory_url = "https://nbte.example/"
        adapter.fetch_polytechnic_directory_html.return_value = "<html>NBTE</html>"
        adapter.parse_directory_html.return_value = ["nbte-record"]

        result = regulator.refresh(adapter)

        adapter.fetch_polytechnic_directory_html.assert_called_once_with()
        adapter.parse_directory_html.assert_called_once_with(
            "<html>NBTE</html>",
            reference_url="https://nbte.example/",
        )
        self.assertEqual(result, ["nbte-record"])

    def test_ncce_refresh_uses_directory_fetch_contract(self):
        regulator = get_regulator("NCCE")

        adapter = Mock()
        adapter.directory_url = "https://ncce.example/"
        adapter.fetch_directory_html.return_value = "<html>NCCE</html>"
        adapter.parse_directory_html.return_value = ["ncce-record"]

        result = regulator.refresh(adapter)

        adapter.fetch_directory_html.assert_called_once_with()
        adapter.parse_directory_html.assert_called_once_with(
            "<html>NCCE</html>",
            reference_url="https://ncce.example/",
        )
        self.assertEqual(result, ["ncce-record"])


if __name__ == "__main__":
    unittest.main()
