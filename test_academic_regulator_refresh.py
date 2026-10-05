import unittest
from unittest.mock import patch

from services.academic_regulator_refresh import (
    AcademicRegulatorRefreshError,
    refresh_all_regulators,
    refresh_regulator,
)
from services.academic_regulator_registry import (
    AcademicRegulatorDefinition,
)


class AcademicRegulatorRefreshTests(unittest.TestCase):

    def _definition(self, key, source_name, records):
        adapter = type(
            f"{key}AdapterStub",
            (),
            {},
        )

        refresh = lambda instance: records

        return AcademicRegulatorDefinition(
            key=key,
            name=f"{key} Test Regulator",
            source_name=source_name,
            source_type=f"{key}_DIRECTORY",
            authority_scope="Test directory",
            adapter_class=adapter,
            refresh=refresh,
        )

    def test_refresh_regulator_returns_structured_result(self):
        definition = self._definition(
            "NUC",
            "Nigerian Universities Commission",
            ["record-a", "record-b"],
        )

        with patch(
            "services.academic_regulator_refresh.get_regulator",
            return_value=definition,
        ):
            result = refresh_regulator("NUC")

        self.assertEqual(result.regulator_key, "NUC")
        self.assertEqual(
            result.source_name,
            "Nigerian Universities Commission",
        )
        self.assertEqual(result.record_count, 2)
        self.assertEqual(
            result.records,
            ("record-a", "record-b"),
        )

    def test_empty_refresh_produces_zero_records(self):
        definition = self._definition(
            "NCCE",
            "National Commission for Colleges of Education",
            [],
        )

        with patch(
            "services.academic_regulator_refresh.get_regulator",
            return_value=definition,
        ):
            result = refresh_regulator("NCCE")

        self.assertEqual(result.record_count, 0)
        self.assertEqual(result.records, ())

    def test_none_refresh_is_normalized_to_empty_records(self):
        definition = self._definition(
            "NBTE",
            "National Board for Technical Education",
            None,
        )

        with patch(
            "services.academic_regulator_refresh.get_regulator",
            return_value=definition,
        ):
            result = refresh_regulator("NBTE")

        self.assertEqual(result.record_count, 0)
        self.assertEqual(result.records, ())

    def test_refresh_failure_is_wrapped_safely(self):
        adapter = type(
            "FailingAdapter",
            (),
            {},
        )

        def failing_refresh(instance):
            raise RuntimeError("source unavailable")

        definition = AcademicRegulatorDefinition(
            key="NUC",
            name="Nigerian Universities Commission",
            source_name="Nigerian Universities Commission",
            source_type="NUC_DIRECTORY",
            authority_scope="Test directory",
            adapter_class=adapter,
            refresh=failing_refresh,
        )

        with patch(
            "services.academic_regulator_refresh.get_regulator",
            return_value=definition,
        ):
            with self.assertRaises(AcademicRegulatorRefreshError) as context:
                refresh_regulator("NUC")

        self.assertIn(
            "NUC refresh failed",
            str(context.exception),
        )
        self.assertIn(
            "source unavailable",
            str(context.exception),
        )

    def test_refresh_all_uses_registered_regulator_order(self):
        definitions = (
            self._definition(
                "NUC",
                "Nigerian Universities Commission",
                ["nuc"],
            ),
            self._definition(
                "NBTE",
                "National Board for Technical Education",
                ["nbte"],
            ),
            self._definition(
                "NCCE",
                "National Commission for Colleges of Education",
                ["ncce"],
            ),
        )

        with patch(
            "services.academic_regulator_refresh.get_all_regulators",
            return_value=definitions,
        ):
            with patch(
                "services.academic_regulator_refresh.refresh_regulator",
                side_effect=[
                    type(
                        "Result",
                        (),
                        {
                            "regulator_key": "NUC",
                            "record_count": 1,
                        },
                    )(),
                    type(
                        "Result",
                        (),
                        {
                            "regulator_key": "NBTE",
                            "record_count": 1,
                        },
                    )(),
                    type(
                        "Result",
                        (),
                        {
                            "regulator_key": "NCCE",
                            "record_count": 1,
                        },
                    )(),
                ],
            ) as mocked_refresh:
                results = refresh_all_regulators()

        self.assertEqual(
            list(results.keys()),
            ["NUC", "NBTE", "NCCE"],
        )

        self.assertEqual(
            mocked_refresh.call_args_list[0].args,
            ("NUC",),
        )
        self.assertEqual(
            mocked_refresh.call_args_list[1].args,
            ("NBTE",),
        )
        self.assertEqual(
            mocked_refresh.call_args_list[2].args,
            ("NCCE",),
        )

    def test_refresh_all_does_not_publish_or_persist(self):
        definition = self._definition(
            "NUC",
            "Nigerian Universities Commission",
            ["record"],
        )

        expected_result = type(
            "Result",
            (),
            {
                "regulator_key": "NUC",
                "source_name": "Nigerian Universities Commission",
                "record_count": 1,
                "records": ("record",),
            },
        )()

        with patch(
            "services.academic_regulator_refresh.get_all_regulators",
            return_value=(definition,),
        ):
            with patch(
                "services.academic_regulator_refresh.refresh_regulator",
                return_value=expected_result,
            ) as mocked_refresh:
                results = refresh_all_regulators()

        mocked_refresh.assert_called_once_with("NUC")

        self.assertEqual(results["NUC"].regulator_key, "NUC")
        self.assertEqual(results["NUC"].record_count, 1)
        self.assertEqual(results["NUC"].records, ("record",))


if __name__ == "__main__":
    unittest.main()

