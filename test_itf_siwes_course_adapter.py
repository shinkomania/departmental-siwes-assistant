import unittest
from pathlib import Path

from services.itf_siwes_course_adapter import (
    ITF_SIWES_COURSE_DIRECTORY_URL,
    ITF_SIWES_COURSE_SOURCE_NAME,
    ITF_SIWES_COURSE_SOURCE_TYPE,
    ITFSIWESCourseAdapter,
    ITFSIWESCourseAdapterError,
)


class ITFSIWESCourseAdapterTests(unittest.TestCase):

    def setUp(self):
        self.adapter = ITFSIWESCourseAdapter()

    def test_parse_nuc_course(self):
        html = """
        <table>
            <tbody>
                <tr>
                    <td colspan="3">
                        1. LIST OF DISCIPLINES/COURSES APPROVED BY
                        NATIONAL UNIVERSITY COMMISSION
                    </td>
                </tr>
                <tr>
                    <td colspan="3">3 Engineering and Technology</td>
                </tr>
                <tr>
                    <td>S/N</td>
                    <td>Course Name</td>
                </tr>
                <tr>
                    <td>21</td>
                    <td>Computer Engineering</td>
                </tr>
            </tbody>
        </table>
        """

        records = self.adapter.parse_html(html)

        self.assertEqual(len(records), 1)

        record = records[0]

        self.assertEqual(record.regulator, "NUC")
        self.assertEqual(
            record.discipline,
            "Engineering and Technology",
        )
        self.assertEqual(
            record.course_name,
            "Computer Engineering",
        )
        self.assertEqual(
            record.source_name,
            ITF_SIWES_COURSE_SOURCE_NAME,
        )
        self.assertEqual(
            record.source_type,
            ITF_SIWES_COURSE_SOURCE_TYPE,
        )

    def test_preserves_nbte_course_as_distinct_regulatory_record(self):
        html = """
        <table>
            <tbody>
                <tr>
                    <td>
                        2. LIST OF DISCIPLINES/COURSES APPROVED BY
                        NATIONAL BOARD FOR TECHNICAL EDUCATION
                    </td>
                </tr>
                <tr>
                    <td>3 Engineering Technology</td>
                </tr>
                <tr>
                    <td>S/N</td>
                    <td>Course Name</td>
                </tr>
                <tr>
                    <td>15</td>
                    <td>Computer Engineering Technology</td>
                </tr>
            </tbody>
        </table>
        """

        records = self.adapter.parse_html(html)

        self.assertEqual(len(records), 1)
        self.assertEqual(records[0].regulator, "NBTE")
        self.assertEqual(
            records[0].course_name,
            "Computer Engineering Technology",
        )

    def test_preserves_ncee_course(self):
        html = """
        <table>
            <tbody>
                <tr>
                    <td>
                        3. LIST OF DISCIPLINES/COURSES APPROVED BY
                        NATIONAL COMMISSION FOR COLLEGES OF EDUCATION
                    </td>
                </tr>
                <tr>
                    <td>1 Education</td>
                </tr>
                <tr>
                    <td>S/N</td>
                    <td>Course Name</td>
                </tr>
                <tr>
                    <td>5</td>
                    <td>Computer Education</td>
                </tr>
            </tbody>
        </table>
        """

        records = self.adapter.parse_html(html)

        self.assertEqual(len(records), 1)
        self.assertEqual(records[0].regulator, "NCCE")
        self.assertEqual(
            records[0].course_name,
            "Computer Education",
        )

    def test_multiple_disciplines_are_tracked(self):
        html = """
        <table>
            <tbody>
                <tr>
                    <td>
                        1. LIST OF DISCIPLINES/COURSES APPROVED BY
                        NATIONAL UNIVERSITY COMMISSION
                    </td>
                </tr>
                <tr><td>1 Agriculture</td></tr>
                <tr><td>S/N</td><td>Course Name</td></tr>
                <tr><td>1</td><td>Crop and Soil Science</td></tr>
                <tr><td>2 Education</td></tr>
                <tr><td>S/N</td><td>Course Name</td></tr>
                <tr><td>1</td><td>Technical Education</td></tr>
            </tbody>
        </table>
        """

        records = self.adapter.parse_html(html)

        self.assertEqual(len(records), 2)

        self.assertEqual(
            records[0].discipline,
            "Agriculture",
        )
        self.assertEqual(
            records[1].discipline,
            "Education",
        )

    def test_source_identifier_is_stable_and_regulator_specific(self):
        html = """
        <table>
            <tbody>
                <tr>
                    <td>
                        1. LIST OF DISCIPLINES/COURSES APPROVED BY
                        NATIONAL UNIVERSITY COMMISSION
                    </td>
                </tr>
                <tr><td>3 Engineering and Technology</td></tr>
                <tr><td>S/N</td><td>Course Name</td></tr>
                <tr><td>21</td><td>Computer Engineering</td></tr>
            </tbody>
        </table>
        """

        records = self.adapter.parse_html(html)

        self.assertEqual(
            records[0].external_identifier,
            "NUC-ENGINEERING-AND-TECHNOLOGY-COMPUTER-ENGINEERING",
        )

    def test_snapshot_parsing_produces_expected_real_records(self):
        path = Path("itf_siwes_course_source_snapshot.html")

        if not path.exists():
            self.skipTest(
                "ITF course source snapshot is not available."
            )

        records = self.adapter.parse_snapshot(path)

        self.assertEqual(len(records), 116)

        regulators = {
            record.regulator
            for record in records
        }

        self.assertEqual(
            regulators,
            {"NUC", "NBTE", "NCCE"},
        )

        computer_engineering = [
            record
            for record in records
            if record.course_name == "Computer Engineering"
        ]

        computer_engineering_technology = [
            record
            for record in records
            if record.course_name
            == "Computer Engineering Technology"
        ]

        computer_education = [
            record
            for record in records
            if record.course_name == "Computer Education"
        ]

        self.assertEqual(
            len(computer_engineering),
            1,
        )
        self.assertEqual(
            computer_engineering[0].regulator,
            "NUC",
        )

        self.assertEqual(
            len(computer_engineering_technology),
            1,
        )
        self.assertEqual(
            computer_engineering_technology[0].regulator,
            "NBTE",
        )

        self.assertEqual(
            len(computer_education),
            1,
        )
        self.assertEqual(
            computer_education[0].regulator,
            "NCCE",
        )

    def test_live_fetch_is_separate_from_parsing(self):
        class FakeResponse:
            status_code = 200
            text = """
            <table>
                <tbody>
                    <tr>
                        <td>
                            1. LIST OF DISCIPLINES/COURSES APPROVED BY
                            NATIONAL UNIVERSITY COMMISSION
                        </td>
                    </tr>
                    <tr><td>3 Engineering and Technology</td></tr>
                    <tr><td>S/N</td><td>Course Name</td></tr>
                    <tr><td>21</td><td>Computer Engineering</td></tr>
                </tbody>
            </table>
            """

        class FakeSession:
            def get(self, url, timeout):
                if url != ITF_SIWES_COURSE_DIRECTORY_URL:
                    raise AssertionError(
                        f"Unexpected URL: {url}"
                    )

                return FakeResponse()

        adapter = ITFSIWESCourseAdapter(
            session=FakeSession()
        )

        records = adapter.fetch_records()

        self.assertEqual(len(records), 1)
        self.assertEqual(
            records[0].course_name,
            "Computer Engineering",
        )

    def test_empty_source_is_rejected(self):
        with self.assertRaises(
            ITFSIWESCourseAdapterError
        ):
            self.adapter.parse_html("")

    def test_course_row_before_context_is_rejected(self):
        html = """
        <table>
            <tbody>
                <tr>
                    <td>S/N</td>
                    <td>Course Name</td>
                </tr>
                <tr>
                    <td>1</td>
                    <td>Computer Engineering</td>
                </tr>
            </tbody>
        </table>
        """

        with self.assertRaises(
            ITFSIWESCourseAdapterError
        ):
            self.adapter.parse_html(html)


if __name__ == "__main__":
    unittest.main()

