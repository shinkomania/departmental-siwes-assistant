import unittest
from pathlib import Path

from services.nbte_directory_adapter import (
    NBTEHTMLAdapter,
)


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
