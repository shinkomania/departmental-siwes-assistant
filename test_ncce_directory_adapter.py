import unittest

from services.academic_directory_import import (
    AcademicDirectorySourceRecord,
)
from services.ncce_directory_adapter import (
    NCCEAdapterError,
    NCCEDirectoryAdapter,
    NCCEHTMLAdapter,
)


SAMPLE_NCCE_HTML = """
<html>
<body>
<table>
    <thead>
        <tr>
            <th>S/N</th>
            <th>Name</th>
            <th>Provost</th>
            <th>College Ownership</th>
            <th>State</th>
            <th>Website</th>
        </tr>
    </thead>
    <tbody>
        <tr>
            <td>1</td>
            <td>Federal College of Education, Zaria</td>
            <td>Dr. Example</td>
            <td>Federal College of Education</td>
            <td>Kaduna</td>
            <td>https://example.edu.ng</td>
        </tr>
        <tr>
            <td>2</td>
            <td>Example Private College of Education</td>
            <td>Prof. Example</td>
            <td>Private College of Education</td>
            <td>Kano</td>
            <td></td>
        </tr>
    </tbody>
</table>
</body>
</html>
"""


class NCCEDirectoryAdapterTests(unittest.TestCase):

    def test_parse_directory_rows(self):
        rows = NCCEHTMLAdapter.parse_directory_rows(
            SAMPLE_NCCE_HTML
        )

        self.assertEqual(len(rows), 2)
        self.assertEqual(
            rows[0].external_name,
            "Federal College of Education, Zaria",
        )
        self.assertEqual(
            rows[0].ownership,
            "Federal College of Education",
        )
        self.assertEqual(rows[0].state, "Kaduna")
        self.assertEqual(
            rows[0].official_website,
            "https://example.edu.ng",
        )

    def test_missing_name_is_skipped(self):
        html = """
        <table>
            <tr>
                <th>S/N</th>
                <th>Name</th>
                <th>Provost</th>
                <th>College Ownership</th>
                <th>State</th>
                <th>Website</th>
            </tr>
            <tr>
                <td>1</td>
                <td></td>
                <td></td>
                <td>Private College of Education</td>
                <td>Kaduna</td>
                <td></td>
            </tr>
        </table>
        """

        rows = NCCEHTMLAdapter.parse_directory_rows(html)

        self.assertEqual(rows, [])

    def test_wrong_table_raises(self):
        with self.assertRaises(NCCEAdapterError):
            NCCEHTMLAdapter.parse_directory_rows(
                "<table><tr><th>Name</th></tr></table>"
            )

    def test_mapping_normalization(self):
        row = NCCEDirectoryAdapter.row_from_mapping(
            {
                "name": "Example College of Education",
                "College Ownership": "Private College of Education",
                "State": "Kaduna",
                "Website": "https://example.edu.ng",
            }
        )

        self.assertEqual(
            row.external_name,
            "Example College of Education",
        )
        self.assertEqual(
            row.ownership,
            "Private College of Education",
        )
        self.assertEqual(row.state, "Kaduna")

    def test_mapping_requires_name(self):
        with self.assertRaises(NCCEAdapterError):
            NCCEDirectoryAdapter.row_from_mapping(
                {"state": "Kaduna"}
            )

    def test_source_record_uses_common_contract(self):
        row = NCCEHTMLAdapter.parse_directory_rows(
            SAMPLE_NCCE_HTML
        )[0]

        record = NCCEDirectoryAdapter.to_source_record(row)

        self.assertIsInstance(
            record,
            AcademicDirectorySourceRecord,
        )
        self.assertEqual(
            record.source_name,
            "National Commission for Colleges of Education",
        )
        self.assertEqual(
            record.source_type,
            "National Colleges of Education Directory",
        )
        self.assertEqual(
            record.external_name,
            "Federal College of Education, Zaria",
        )
        self.assertEqual(record.state, "Kaduna")
        self.assertEqual(
            record.reference_url,
            NCCEDirectoryAdapter.directory_url,
        )

    def test_adapter_does_not_invent_external_identifier(self):
        row = NCCEHTMLAdapter.parse_directory_rows(
            SAMPLE_NCCE_HTML
        )[0]

        record = NCCEDirectoryAdapter.to_source_record(row)

        self.assertIsNone(record.external_identifier)
        self.assertEqual(
            record.source_snapshot["serial_number"],
            "1",
        )

    def test_parse_directory_html_returns_source_records(self):
        records = NCCEDirectoryAdapter.parse_directory_html(
            SAMPLE_NCCE_HTML
        )

        self.assertEqual(len(records), 2)
        self.assertTrue(
            all(
                isinstance(
                    record,
                    AcademicDirectorySourceRecord,
                )
                for record in records
            )
        )


if __name__ == "__main__":
    unittest.main()
