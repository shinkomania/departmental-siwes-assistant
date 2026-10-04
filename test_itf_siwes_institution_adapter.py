import unittest
from pathlib import Path

from services.academic_directory_import import (
    AcademicDirectorySourceRecord,
)

from services.itf_siwes_institution_adapter import (
    ITF_INSTITUTION_DIRECTORY_URL,
    ITF_SOURCE_NAME,
    ITF_SOURCE_TYPE,
    ITFSIWESInstitutionAdapter,
    ITFInstitutionAdapterError,
)


class ITFSIWESInstitutionAdapterTests(
    unittest.TestCase
):

    def test_realistic_table_fixture_parses(self):

        html = """
        <table>
            <tbody>

                <tr>
                    <td>FEDERAL UNIVERSITIES</td>
                </tr>

                <tr>
                    <th>S/N</th>
                    <th>Name</th>
                    <th>Supervising ITF Area Office</th>
                </tr>

                <tr>
                    <td>1</td>
                    <td>Abubakar Tafawa Balewa University, Bauchi</td>
                    <td>Bauchi Area Office</td>
                </tr>

                <tr>
                    <td>2</td>
                    <td>Ahmadu Bello University, Zaria</td>
                    <td>Kaduna Area Office</td>
                </tr>

                <tr>
                    <td>STATE UNIVERSITIES</td>
                </tr>

                <tr>
                    <th>S/N</th>
                    <th>Name</th>
                    <th>Supervising ITF Area Office</th>
                </tr>

                <tr>
                    <td>1</td>
                    <td>Kaduna State University</td>
                    <td>Kaduna Area Office</td>
                </tr>

            </tbody>
        </table>
        """

        records = (
            ITFSIWESInstitutionAdapter
            .parse_directory_html(html)
        )

        self.assertEqual(
            len(records),
            3,
        )

        self.assertEqual(
            records[0].external_name,
            "Abubakar Tafawa Balewa University, Bauchi",
        )

        self.assertEqual(
            records[0].source_snapshot[
                "category"
            ],
            "FEDERAL UNIVERSITIES",
        )

        self.assertEqual(
            records[0].source_snapshot[
                "supervising_itf_area_office"
            ],
            "Bauchi Area Office",
        )

        self.assertEqual(
            records[2].external_name,
            "Kaduna State University",
        )

        self.assertEqual(
            records[2].source_snapshot[
                "category"
            ],
            "STATE UNIVERSITIES",
        )

    def test_source_record_uses_itf_provenance(self):

        html = """
        <table>
            <tr>
                <td>FEDERAL UNIVERSITIES</td>
            </tr>
            <tr>
                <th>S/N</th>
                <th>Name</th>
                <th>Supervising ITF Area Office</th>
            </tr>
            <tr>
                <td>1</td>
                <td>Example University</td>
                <td>Kaduna Area Office</td>
            </tr>
        </table>
        """

        record = (
            ITFSIWESInstitutionAdapter
            .parse_directory_html(html)[0]
        )

        self.assertIsInstance(
            record,
            AcademicDirectorySourceRecord,
        )

        self.assertEqual(
            record.source_name,
            ITF_SOURCE_NAME,
        )

        self.assertEqual(
            record.source_type,
            ITF_SOURCE_TYPE,
        )

        self.assertEqual(
            record.reference_url,
            ITF_INSTITUTION_DIRECTORY_URL,
        )

    def test_malformed_institution_row_is_rejected(self):

        html = """
        <table>
            <tr>
                <td>FEDERAL UNIVERSITIES</td>
            </tr>
            <tr>
                <th>S/N</th>
                <th>Name</th>
                <th>Supervising ITF Area Office</th>
            </tr>
            <tr>
                <td>1</td>
                <td>Broken University</td>
            </tr>
        </table>
        """

        with self.assertRaises(
            ITFInstitutionAdapterError
        ):
            (
                ITFSIWESInstitutionAdapter
                .parse_directory_html(html)
            )

    def test_institution_before_category_is_rejected(self):

        html = """
        <table>
            <tr>
                <td>1</td>
                <td>Example University</td>
                <td>Kaduna Area Office</td>
            </tr>
        </table>
        """

        with self.assertRaises(
            ITFInstitutionAdapterError
        ):
            (
                ITFSIWESInstitutionAdapter
                .parse_directory_html(html)
            )

    def test_real_snapshot_contains_424_institutions(self):

        snapshot = Path(
            "itf_institution_source_snapshot.html"
        )

        if not snapshot.exists():
            self.skipTest(
                "Live ITF snapshot is not present."
            )

        html = snapshot.read_text(
            encoding="utf-8"
        )

        records = (
            ITFSIWESInstitutionAdapter
            .parse_directory_html(html)
        )

        self.assertEqual(
            len(records),
            424,
        )

    def test_real_snapshot_contains_abu(self):

        snapshot = Path(
            "itf_institution_source_snapshot.html"
        )

        if not snapshot.exists():
            self.skipTest(
                "Live ITF snapshot is not present."
            )

        records = (
            ITFSIWESInstitutionAdapter
            .parse_directory_html(
                snapshot.read_text(
                    encoding="utf-8"
                )
            )
        )

        matches = [
            record
            for record in records
            if "Ahmadu Bello University"
            in record.external_name
        ]

        self.assertEqual(
            len(matches),
            1,
        )

        self.assertEqual(
            matches[0].source_snapshot[
                "supervising_itf_area_office"
            ],
            "Kaduna Area Office",
        )

    def test_empty_html_is_rejected(self):

        with self.assertRaises(
            ITFInstitutionAdapterError
        ):
            (
                ITFSIWESInstitutionAdapter
                .parse_directory_html("")
            )


    def test_parse_snapshot_produces_expected_real_records(self):
        adapter = ITFSIWESInstitutionAdapter()

        records = adapter.parse_snapshot(
            "itf_institution_source_snapshot.html"
        )

        self.assertEqual(len(records), 424)

        names = {
            record.external_name
            for record in records
        }

        self.assertIn(
            "Ahmadu Bello University, Zaria",
            names,
        )

    def test_parse_snapshot_missing_file_is_rejected(self):
        adapter = ITFSIWESInstitutionAdapter()

        with self.assertRaises(ITFInstitutionAdapterError):
            adapter.parse_snapshot(
                "missing_itf_institution_snapshot.html"
            )
if __name__ == "__main__":
    unittest.main()



