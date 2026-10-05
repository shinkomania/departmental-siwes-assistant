import unittest
from unittest.mock import Mock

from services.academic_directory_import import (
    AcademicDirectorySourceRecord,
)
from services.nuc_directory_adapter import (
    NUCAdapterError,
    NUCInstitutionRow,
    NUCDirectoryAdapter,
)


class NUCDirectoryAdapterTests(unittest.TestCase):

    def test_row_from_mapping_normalizes_canonical_fields(self):
        row = NUCDirectoryAdapter.row_from_mapping(
            {
                "external_identifier": " NUC-001 ",
                "external_name": " Ahmadu Bello University ",
                "ownership": "Federal",
                "state": "Kaduna",
                "official_website": "https://abu.edu.ng",
                "year_established": "1962",
                "email": "info@abu.edu.ng",
                "phone": "08000000000",
                "vice_chancellor": "Test Vice Chancellor",
            }
        )

        self.assertIsInstance(row, NUCInstitutionRow)
        self.assertEqual(row.external_identifier, "NUC-001")
        self.assertEqual(row.external_name, "Ahmadu Bello University")
        self.assertEqual(row.ownership, "Federal")
        self.assertEqual(row.state, "Kaduna")
        self.assertEqual(row.official_website, "https://abu.edu.ng")
        self.assertEqual(row.year_established, "1962")
        self.assertEqual(row.email, "info@abu.edu.ng")
        self.assertEqual(row.phone, "08000000000")
        self.assertEqual(row.vice_chancellor, "Test Vice Chancellor")

    def test_row_from_mapping_supports_nuc_data_attributes(self):
        row = NUCDirectoryAdapter.row_from_mapping(
            {
                "data-id": "NUC-002",
                "data-name": "University Example",
                "data-ownership": "State",
                "data-state": "Kaduna",
                "data-website": "https://example.edu.ng",
                "data-year": "2001",
                "data-email": "info@example.edu.ng",
                "data-phone": "08123456789",
                "data-vc": "Example VC",
            }
        )

        self.assertEqual(row.external_identifier, "NUC-002")
        self.assertEqual(row.external_name, "University Example")
        self.assertEqual(row.ownership, "State")
        self.assertEqual(row.state, "Kaduna")
        self.assertEqual(row.official_website, "https://example.edu.ng")
        self.assertEqual(row.year_established, "2001")
        self.assertEqual(row.email, "info@example.edu.ng")
        self.assertEqual(row.phone, "08123456789")
        self.assertEqual(row.vice_chancellor, "Example VC")

    def test_missing_identifier_is_rejected(self):
        with self.assertRaises(NUCAdapterError):
            NUCDirectoryAdapter.row_from_mapping(
                {
                    "external_name": "University Example",
                }
            )

    def test_missing_name_is_rejected(self):
        with self.assertRaises(NUCAdapterError):
            NUCDirectoryAdapter.row_from_mapping(
                {
                    "external_identifier": "NUC-003",
                }
            )

    def test_non_mapping_row_is_rejected(self):
        with self.assertRaises(NUCAdapterError):
            NUCDirectoryAdapter.row_from_mapping(
                "not-a-mapping"
            )

    def test_to_source_record_uses_common_contract(self):
        row = NUCInstitutionRow(
            external_identifier="NUC-004",
            external_name="University Example",
            ownership="Federal",
            state="Kaduna",
            official_website="https://example.edu.ng",
        )

        record = NUCDirectoryAdapter.to_source_record(
            row,
            reference_url="https://nuc.example/directory",
        )

        self.assertIsInstance(
            record,
            AcademicDirectorySourceRecord,
        )
        self.assertEqual(
            record.source_name,
            NUCDirectoryAdapter.source_name,
        )
        self.assertEqual(
            record.source_type,
            NUCDirectoryAdapter.source_type,
        )
        self.assertEqual(
            record.external_identifier,
            "NUC-004",
        )
        self.assertEqual(
            record.external_name,
            "University Example",
        )
        self.assertEqual(
            record.institution_type,
            "Federal",
        )
        self.assertEqual(
            record.state,
            "Kaduna",
        )
        self.assertEqual(
            record.official_website,
            "https://example.edu.ng",
        )
        self.assertEqual(
            record.reference_url,
            "https://nuc.example/directory",
        )

    def test_to_source_record_preserves_snapshot(self):
        row = NUCInstitutionRow(
            external_identifier="NUC-005",
            external_name="University Example",
            ownership="Private",
            state="Kaduna",
            year_established="1999",
            email="info@example.edu.ng",
        )

        record = NUCDirectoryAdapter.to_source_record(row)

        self.assertEqual(
            record.source_snapshot["external_identifier"],
            "NUC-005",
        )
        self.assertEqual(
            record.source_snapshot["external_name"],
            "University Example",
        )
        self.assertEqual(
            record.source_snapshot["ownership"],
            "Private",
        )
        self.assertEqual(
            record.source_snapshot["state"],
            "Kaduna",
        )
        self.assertEqual(
            record.source_snapshot["year_established"],
            "1999",
        )
        self.assertEqual(
            record.source_snapshot["email"],
            "info@example.edu.ng",
        )

    def test_normalize_rows_preserves_order(self):
        records = NUCDirectoryAdapter.normalize_rows(
            [
                {
                    "id": "NUC-006",
                    "name": "First University",
                },
                {
                    "id": "NUC-007",
                    "name": "Second University",
                },
            ],
            reference_url="https://nuc.example/",
        )

        self.assertEqual(len(records), 2)
        self.assertEqual(
            records[0].external_identifier,
            "NUC-006",
        )
        self.assertEqual(
            records[1].external_identifier,
            "NUC-007",
        )

    def test_normalize_rows_rejects_none(self):
        with self.assertRaises(NUCAdapterError):
            NUCDirectoryAdapter.normalize_rows(None)

    def test_parse_html_rows_reads_direct_row_attributes(self):
        row = Mock()
        row.attrs = {
            "data-id": "NUC-008",
            "data-name": "HTML University",
            "data-ownership": "Federal",
            "data-state": "Kaduna",
            "data-website": "https://html.example.edu.ng",
            "data-year": "1970",
            "data-email": "info@html.example.edu.ng",
            "data-phone": "08000000001",
            "data-vc": "HTML VC",
        }

        row.find.return_value = None

        records = NUCDirectoryAdapter.parse_html_rows(
            [row],
            reference_url="https://nuc.example/",
        )

        self.assertEqual(len(records), 1)

        record = records[0]

        self.assertEqual(
            record.external_identifier,
            "NUC-008",
        )
        self.assertEqual(
            record.external_name,
            "HTML University",
        )
        self.assertEqual(
            record.institution_type,
            "Federal",
        )
        self.assertEqual(
            record.state,
            "Kaduna",
        )
        self.assertEqual(
            record.reference_url,
            "https://nuc.example/",
        )
        self.assertEqual(
            record.source_snapshot["vice_chancellor"],
            "HTML VC",
        )

    def test_parse_html_rows_reads_view_details_button_metadata(self):
        row = Mock()
        row.attrs = {}

        button = Mock()
        button.attrs = {
            "class": "view-details",
            "data-id": "NUC-009",
            "data-name": "Button University",
            "data-ownership": "Private",
            "data-state": "Kaduna",
            "data-website": "https://button.example.edu.ng",
        }

        row.find.return_value = button

        records = NUCDirectoryAdapter.parse_html_rows(
            [row],
            reference_url="https://nuc.example/",
        )

        self.assertEqual(len(records), 1)

        record = records[0]

        self.assertEqual(
            record.external_identifier,
            "NUC-009",
        )
        self.assertEqual(
            record.external_name,
            "Button University",
        )
        self.assertEqual(
            record.institution_type,
            "Private",
        )
        self.assertEqual(
            record.state,
            "Kaduna",
        )

    def test_parse_html_rows_ignores_non_institution_rows(self):
        row = Mock()
        row.attrs = {}
        row.find.return_value = None

        records = NUCDirectoryAdapter.parse_html_rows(
            [row],
        )

        self.assertEqual(records, [])

    def test_parse_html_rows_rejects_actual_row_without_identifier(self):
        row = Mock()
        row.attrs = {
            "data-name": "University Without Identifier",
        }
        row.find.return_value = None

        with self.assertRaises(NUCAdapterError):
            NUCDirectoryAdapter.parse_html_rows([row])

    def test_parse_html_rows_rejects_actual_row_without_name(self):
        row = Mock()
        row.attrs = {
            "data-id": "NUC-010",
        }
        row.find.return_value = None

        with self.assertRaises(NUCAdapterError):
            NUCDirectoryAdapter.parse_html_rows([row])

    def test_parse_html_rows_rejects_none_collection(self):
        with self.assertRaises(NUCAdapterError):
            NUCDirectoryAdapter.parse_html_rows(None)

    def test_parse_directory_html_uses_standard_library_parser(self):
        html = """
        <html>
          <body>
            <table id="universitiesTable">
              <thead>
                <tr>
                  <th>University</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td>
                    <button
                      class="view-details"
                      data-id="NUC-011"
                      data-name="Parsed University"
                      data-ownership="Federal"
                      data-state="Kaduna"
                      data-website="https://parsed.example.edu.ng"
                    >
                      View Details
                    </button>
                  </td>
                </tr>
              </tbody>
            </table>
          </body>
        </html>
        """

        records = NUCDirectoryAdapter.parse_directory_html(
            html,
            reference_url="https://nuc.example/nus",
        )

        self.assertEqual(len(records), 1)

        self.assertEqual(
            records[0].external_identifier,
            "NUC-011",
        )
        self.assertEqual(
            records[0].external_name,
            "Parsed University",
        )
        self.assertEqual(
            records[0].state,
            "Kaduna",
        )
        self.assertEqual(
            records[0].reference_url,
            "https://nuc.example/nus",
        )

    def test_fetch_directory_html_uses_configured_session(self):
        adapter = NUCDirectoryAdapter()

        response = Mock()
        response.text = "<html>NUC</html>"
        response.raise_for_status.return_value = None

        adapter.session = Mock()
        adapter.session.get.return_value = response

        html = adapter.fetch_directory_html()

        self.assertEqual(html, "<html>NUC</html>")

        adapter.session.get.assert_called_once()

        response.raise_for_status.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
