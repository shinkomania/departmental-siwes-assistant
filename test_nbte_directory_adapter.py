import unittest
from pathlib import Path
from unittest.mock import Mock

from services.academic_directory_import import (
    AcademicDirectorySourceRecord,
)
from services.nbte_directory_adapter import (
    NBTEAdapterError,
    NBTEApprovedProgramme,
    NBTEInstitutionDetails,
    NBTEInstitutionRow,
    NBTEHTMLAdapter,
    NBTEDirectoryAdapter,
)


class NBTEAdapterContractTests(unittest.TestCase):

    def test_row_from_mapping_accepts_tvet_code_and_name(self):
        row = NBTEDirectoryAdapter.row_from_mapping(
            {
                "TVETCode": "100242",
                "TVETName": "Example Polytechnic",
                "category": "Polytechnic",
                "ownership": "Federal",
                "state": "Kaduna",
            }
        )

        self.assertIsInstance(row, NBTEInstitutionRow)
        self.assertEqual(row.external_identifier, "100242")
        self.assertEqual(row.external_name, "Example Polytechnic")
        self.assertEqual(row.category, "Polytechnic")
        self.assertEqual(row.ownership, "Federal")
        self.assertEqual(row.state, "Kaduna")

    def test_row_from_mapping_accepts_normalized_field_names(self):
        row = NBTEDirectoryAdapter.row_from_mapping(
            {
                "external_identifier": "100243",
                "external_name": "Normalized Polytechnic",
                "category": "Polytechnic",
                "ownership": "State",
                "state": "Kaduna",
            }
        )

        self.assertEqual(row.external_identifier, "100243")
        self.assertEqual(row.external_name, "Normalized Polytechnic")

    def test_row_from_mapping_rejects_missing_identifier(self):
        with self.assertRaises(NBTEAdapterError):
            NBTEDirectoryAdapter.row_from_mapping(
                {
                    "TVETName": "Polytechnic Without Code",
                }
            )

    def test_row_from_mapping_rejects_missing_name(self):
        with self.assertRaises(NBTEAdapterError):
            NBTEDirectoryAdapter.row_from_mapping(
                {
                    "TVETCode": "100244",
                }
            )

    def test_row_from_mapping_rejects_non_mapping(self):
        with self.assertRaises(NBTEAdapterError):
            NBTEDirectoryAdapter.row_from_mapping(
                "invalid"
            )

    def test_to_source_record_uses_common_contract(self):
        row = NBTEInstitutionRow(
            external_identifier="100245",
            external_name="Contract Polytechnic",
            category="Polytechnic",
            ownership="Federal",
            state="Kaduna",
        )

        record = NBTEDirectoryAdapter.to_source_record(
            row,
            reference_url="https://example.test/nbte",
        )

        self.assertIsInstance(
            record,
            AcademicDirectorySourceRecord,
        )
        self.assertEqual(
            record.source_name,
            NBTEDirectoryAdapter.source_name,
        )
        self.assertEqual(
            record.source_type,
            NBTEDirectoryAdapter.source_type,
        )
        self.assertEqual(
            record.external_identifier,
            "100245",
        )
        self.assertEqual(
            record.external_name,
            "Contract Polytechnic",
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
            "https://example.test/nbte",
        )

    def test_to_source_record_uses_verified_details_when_supplied(self):
        row = NBTEInstitutionRow(
            external_identifier="100246",
            external_name="Directory Name",
            ownership="State",
            state="Kaduna",
        )

        details = NBTEInstitutionDetails(
            external_identifier="100246",
            external_name="Official NBTE Name",
            ownership="Federal",
            category="Polytechnic",
            official_website="https://official.example.edu.ng",
            state="Kaduna",
            lga="Zaria",
            address="Example address",
        )

        record = NBTEDirectoryAdapter.to_source_record(
            row,
            details=details,
        )

        self.assertEqual(
            record.external_name,
            "Official NBTE Name",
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
            "https://official.example.edu.ng",
        )

        self.assertEqual(
            record.source_snapshot["directory"]["external_name"],
            "Directory Name",
        )
        self.assertEqual(
            record.source_snapshot["details"]["external_name"],
            "Official NBTE Name",
        )

    def test_to_source_record_rejects_mismatched_details_identifier(self):
        row = NBTEInstitutionRow(
            external_identifier="100247",
            external_name="Example Polytechnic",
        )

        details = NBTEInstitutionDetails(
            external_identifier="999999",
            external_name="Different Polytechnic",
        )

        with self.assertRaises(NBTEAdapterError):
            NBTEDirectoryAdapter.to_source_record(
                row,
                details=details,
            )

    def test_to_source_record_rejects_wrong_row_type(self):
        with self.assertRaises(NBTEAdapterError):
            NBTEDirectoryAdapter.to_source_record(
                {
                    "external_identifier": "100248",
                    "external_name": "Invalid",
                }
            )

    def test_to_source_record_rejects_wrong_details_type(self):
        row = NBTEInstitutionRow(
            external_identifier="100249",
            external_name="Example Polytechnic",
        )

        with self.assertRaises(NBTEAdapterError):
            NBTEDirectoryAdapter.to_source_record(
                row,
                details={
                    "external_identifier": "100249",
                    "external_name": "Example Polytechnic",
                },
            )

    def test_normalize_rows_preserves_order(self):
        records = NBTEDirectoryAdapter.normalize_rows(
            [
                {
                    "TVETCode": "100250",
                    "TVETName": "First Polytechnic",
                },
                {
                    "TVETCode": "100251",
                    "TVETName": "Second Polytechnic",
                },
            ]
        )

        self.assertEqual(len(records), 2)
        self.assertEqual(
            records[0].external_identifier,
            "100250",
        )
        self.assertEqual(
            records[1].external_identifier,
            "100251",
        )

    def test_normalize_rows_rejects_none(self):
        with self.assertRaises(NBTEAdapterError):
            NBTEDirectoryAdapter.normalize_rows(None)

    def test_parse_details_html_extracts_official_fields(self):
        html = """
        <table>
          <tr><th>TVET Name</th><td>Example Polytechnic</td></tr>
          <tr><th>Ownership</th><td>Federal</td></tr>
          <tr><th>Category</th><td>Polytechnic</td></tr>
          <tr><th>Website</th><td>https://example.edu.ng</td></tr>
          <tr><th>State</th><td>Kaduna</td></tr>
          <tr><th>LGA</th><td>Zaria</td></tr>
          <tr><th>Address</th><td>Example address</td></tr>
        </table>
        """

        details = NBTEHTMLAdapter.parse_details_html(
            html,
            external_identifier="100252",
        )

        self.assertIsInstance(
            details,
            NBTEInstitutionDetails,
        )
        self.assertEqual(
            details.external_identifier,
            "100252",
        )
        self.assertEqual(
            details.external_name,
            "Example Polytechnic",
        )
        self.assertEqual(
            details.ownership,
            "Federal",
        )
        self.assertEqual(
            details.official_website,
            "https://example.edu.ng",
        )
        self.assertEqual(
            details.state,
            "Kaduna",
        )
        self.assertEqual(
            details.lga,
            "Zaria",
        )
        self.assertEqual(
            details.address,
            "Example address",
        )

    def test_parse_details_html_rejects_missing_name(self):
        html = """
        <table>
          <tr><th>Ownership</th><td>Federal</td></tr>
        </table>
        """

        with self.assertRaises(NBTEAdapterError):
            NBTEHTMLAdapter.parse_details_html(
                html,
                external_identifier="100253",
            )

    def test_parse_programmes_html_requires_programme_table(self):
        html = "<html><body><table><tr><td>Nothing</td></tr></table></body></html>"

        with self.assertRaises(NBTEAdapterError):
            NBTEHTMLAdapter.parse_programmes_html(html)

    def test_parse_programmes_html_rejects_programme_without_name(self):
        html = """
        <table>
          <tr>
            <th>Programme</th>
            <th>Grant Date</th>
            <th>Expiry Date</th>
            <th>Accreditation Type</th>
            <th>Number of Years</th>
            <th>Score</th>
            <th>Status</th>
          </tr>
          <tr>
            <td></td>
            <td>01-Jan-2026</td>
            <td>31-Dec-2030</td>
            <td>Full Accreditation</td>
            <td>2</td>
            <td>80</td>
            <td>Active</td>
          </tr>
        </table>
        """

        with self.assertRaises(NBTEAdapterError):
            NBTEHTMLAdapter.parse_programmes_html(html)

    def test_parse_programmes_html_returns_source_shaped_records(self):
        html = """
        <table>
          <tr>
            <th>Programme</th>
            <th>Grant Date</th>
            <th>Expiry Date</th>
            <th>Accreditation Type</th>
            <th>Number of Years</th>
            <th>Score</th>
            <th>Status</th>
          </tr>
          <tr>
            <td>ND Computer Science</td>
            <td>17-Dec-2025</td>
            <td>16-Dec-2030</td>
            <td>Full Accreditation</td>
            <td>1</td>
            <td>80</td>
            <td>Active</td>
          </tr>
        </table>
        """

        programmes = NBTEHTMLAdapter.parse_programmes_html(html)

        self.assertEqual(len(programmes), 1)
        self.assertIsInstance(
            programmes[0],
            NBTEApprovedProgramme,
        )
        self.assertEqual(
            programmes[0].programme_name,
            "ND Computer Science",
        )
        self.assertEqual(
            programmes[0].grant_date,
            "17-Dec-2025",
        )
        self.assertEqual(
            programmes[0].expiry_date,
            "16-Dec-2030",
        )
        self.assertEqual(
            programmes[0].status,
            "Active",
        )

    def test_fetch_directory_html_uses_configured_session(self):
        adapter = NBTEDirectoryAdapter()

        response = Mock()
        response.text = "<html>directory</html>"
        response.raise_for_status.return_value = None

        adapter.session = Mock()
        adapter.session.get.return_value = response

        result = adapter.fetch_directory_html()

        self.assertEqual(
            result,
            "<html>directory</html>",
        )
        adapter.session.get.assert_called_once_with(
            adapter.directory_url,
            timeout=adapter.timeout,
        )
        response.raise_for_status.assert_called_once_with()

    def test_fetch_institution_details_html_uses_tvet_code(self):
        adapter = NBTEDirectoryAdapter()

        response = Mock()
        response.text = "<html>details</html>"
        response.raise_for_status.return_value = None

        adapter.session = Mock()
        adapter.session.get.return_value = response

        result = adapter.fetch_institution_details_html(
            " 100254 "
        )

        self.assertEqual(
            result,
            "<html>details</html>",
        )

        adapter.session.get.assert_called_once_with(
            adapter.details_url,
            params={"TVETCode": "100254"},
            timeout=adapter.timeout,
        )
        response.raise_for_status.assert_called_once_with()

    def test_fetch_institution_details_html_rejects_empty_code(self):
        adapter = NBTEDirectoryAdapter()

        with self.assertRaises(NBTEAdapterError):
            adapter.fetch_institution_details_html("")

        adapter.session = Mock()
        adapter.session.get.assert_not_called()

    def test_fetch_approved_programmes_html_uses_identifier_and_name(self):
        adapter = NBTEDirectoryAdapter()

        response = Mock()
        response.text = "<html>programmes</html>"
        response.raise_for_status.return_value = None

        adapter.session = Mock()
        adapter.session.get.return_value = response

        result = adapter.fetch_approved_programmes_html(
            "100255",
            "Example Polytechnic",
        )

        self.assertEqual(
            result,
            "<html>programmes</html>",
        )

        adapter.session.get.assert_called_once_with(
            adapter.programmes_url,
            params={
                "TVETCode": "100255",
                "TVETName": "Example Polytechnic",
            },
            timeout=adapter.timeout,
        )
        response.raise_for_status.assert_called_once_with()

    def test_fetch_approved_programmes_html_rejects_empty_identifier(self):
        adapter = NBTEDirectoryAdapter()

        with self.assertRaises(NBTEAdapterError):
            adapter.fetch_approved_programmes_html(
                "",
                "Example Polytechnic",
            )

        adapter.session = Mock()
        adapter.session.get.assert_not_called()

    def test_fetch_approved_programmes_html_rejects_empty_name(self):
        adapter = NBTEDirectoryAdapter()

        with self.assertRaises(NBTEAdapterError):
            adapter.fetch_approved_programmes_html(
                "100256",
                "",
            )

        adapter.session = Mock()
        adapter.session.get.assert_not_called()

    def test_parse_directory_html_returns_common_source_records(self):
        html = """
        <table>
          <tr>
            <th>S/No.</th>
            <th>Institution Name</th>
            <th>Category</th>
            <th>Ownership</th>
            <th>State</th>
            <th>Actions</th>
          </tr>
          <tr>
            <td>1</td>
            <td id="row100257">Example Polytechnic</td>
            <td>Polytechnic</td>
            <td>Federal</td>
            <td>Kaduna</td>
            <td>
              <button id="DetailsBtn" value="100257">
                Details
              </button>
            </td>
          </tr>
        </table>
        """

        records = NBTEDirectoryAdapter.parse_directory_html(
            html,
            reference_url="https://example.test/nbte",
        )

        self.assertEqual(len(records), 1)
        self.assertIsInstance(
            records[0],
            AcademicDirectorySourceRecord,
        )
        self.assertEqual(
            records[0].external_identifier,
            "100257",
        )
        self.assertEqual(
            records[0].external_name,
            "Example Polytechnic",
        )
        self.assertEqual(
            records[0].institution_type,
            "Federal",
        )
        self.assertEqual(
            records[0].state,
            "Kaduna",
        )
        self.assertEqual(
            records[0].reference_url,
            "https://example.test/nbte",
        )

    def test_parse_directory_html_ignores_row_without_tvet_code(self):
        html = """
        <table>
          <tr>
            <th>Institution Name</th>
            <th>Ownership</th>
            <th>State</th>
          </tr>
          <tr>
            <td>Header-like row</td>
            <td>Federal</td>
            <td>Kaduna</td>
          </tr>
        </table>
        """

        records = NBTEDirectoryAdapter.parse_directory_html(html)

        self.assertEqual(records, [])


class NBTEProgrammeSnapshotTests(unittest.TestCase):

    def test_real_nbte_programme_snapshot_parses(self):
        snapshot = Path("nbte_programme_response_100242.html")

        self.assertTrue(
            snapshot.exists(),
            "Real NBTE programme snapshot is required for this regression test.",
        )

        html = snapshot.read_text(encoding="utf-8")

        programmes = NBTEHTMLAdapter.parse_programmes_html(html)

        self.assertEqual(len(programmes), 43)

        names = [
            programme.programme_name
            for programme in programmes
        ]

        self.assertIn("ND Computer Science", names)
        self.assertIn("ND Civil Engineering Technology", names)
        self.assertIn("HND Civil Engineering Technology", names)
        self.assertIn(
            "ND Electrical/Electronic Engineering Technology",
            names,
        )
        self.assertIn(
            "ND Mechanical Engineering Technology",
            names,
        )

        computer_science = next(
            programme
            for programme in programmes
            if programme.programme_name == "ND Computer Science"
        )

        self.assertEqual(
            computer_science.grant_date,
            "17-Dec-2025",
        )
        self.assertEqual(
            computer_science.expiry_date,
            "16-Dec-2030",
        )
        self.assertEqual(
            computer_science.accreditation_type,
            "Full Accreditation",
        )
        self.assertEqual(
            computer_science.number_of_years,
            "1",
        )
        self.assertEqual(
            computer_science.score,
            "80",
        )
        self.assertEqual(
            computer_science.status,
            "Active",
        )


if __name__ == "__main__":
    unittest.main()
