from pathlib import Path
import unittest

from services.nbte_directory_adapter import NBTEHTMLAdapter
from services.siwes_evidence_collector import collect_siwes_evidence


class NBTERealEvidenceTests(unittest.TestCase):

    def test_real_nbte_programme_snapshot_feeds_regulatory_evidence(self):
        snapshot = Path("nbte_programme_response_100242.html")

        self.assertTrue(
            snapshot.exists(),
            "Real NBTE programme snapshot is required.",
        )

        html = snapshot.read_text(encoding="utf-8")

        programmes = NBTEHTMLAdapter.parse_programmes_html(html)

        self.assertEqual(len(programmes), 43)

        result = collect_siwes_evidence(
            institution_name="Example Polytechnic",
            programme_name="ND Computer Science",
            regulatory_programme_records=programmes,
        )

        self.assertTrue(
            result.evidence.regulatory_programme_match
        )

        self.assertIsNotNone(
            result.matched_regulatory_programme
        )

        self.assertEqual(
            result.matched_regulatory_programme.programme_name,
            "ND Computer Science",
        )

        self.assertFalse(
            result.evidence.itf_institution_match
        )

        self.assertFalse(
            result.evidence.itf_discipline_match
        )


if __name__ == "__main__":
    unittest.main()
