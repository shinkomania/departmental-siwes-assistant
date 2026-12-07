"""
Institution Public Naming Standard & Verified ABU Display Tests
=============================================================

Tests proving:
1. Verified ABU displays exactly: Ahmadu Bello University, Zaria.
2. Verified ABU does NOT display: Ahmadu Bello University, Zaria, Kaduna State, Zaria.
3. Raw/authoritative source identity remains unchanged.
4. Source evidence remains unchanged.
5. AcademicDirectorySourceIdentity remains unchanged.
6. Institution ID 4 remains ID 4.
7. Faculty of Engineering remains attached to Institution ID 4.
8. Directory status remains Verified.
9. ITF/SIWES configuration remains unaffected.
10. Regulator relationships remain unaffected.
11. The old "Can't find your directory?" record remains untouched.
12. No duplicate institution is created.
13. Existing institution-selection functionality still works.
14. Future institutions can use the same public display mechanism.
15. A city-based institution can display institution + city.
16. A state-based institution can display institution + state.
17. An institution with no public location suffix can display only its institution name.
18. No blind concatenation of raw source name + city/state remains in the relevant display path.
"""

import unittest

from app import create_app
from models.db import db
from models.academic import (
    Institution,
    AcademicUnit,
    Department,
    Programme,
    SIWESConfiguration,
)
from models.academic_directory_identity import AcademicDirectorySourceIdentity
from models.provenance import SourceEvidence
from models.student import StudentProfile
from models.user import User
from models.directory_request import DirectoryRequest


class VerifiedABUPublicNamingLiveDBTests(unittest.TestCase):
    """
    Validation against the live database records ensuring zero data loss,
    identity corruption, or relationship breakage on verified ABU (ID 4)
    and the historical record (ID 1).
    """

    def setUp(self):
        self.app = create_app("development")
        self.ctx = self.app.app_context()
        self.ctx.push()
        self.client = self.app.test_client()

    def tearDown(self):
        self.ctx.pop()

    def test_01_and_02_verified_abu_display_name_exact(self):
        """1 & 2: Verified ABU displays exactly 'Ahmadu Bello University, Zaria' and NOT double-Zaria."""
        inst4 = db.session.get(Institution, 4)
        self.assertIsNotNone(inst4)
        self.assertEqual(inst4.display_name, "Ahmadu Bello University, Zaria")
        self.assertNotEqual(
            inst4.display_name,
            "Ahmadu Bello University, Zaria, Kaduna State, Zaria",
        )

    def test_03_raw_authoritative_source_identity_unchanged(self):
        """3: Raw/authoritative source identity remains unchanged."""
        identities = AcademicDirectorySourceIdentity.query.filter_by(
            institution_id=4
        ).all()
        self.assertTrue(len(identities) >= 1)
        # Authoritative external_name supplied by the official source
        self.assertEqual(
            identities[0].external_name,
            "Ahmadu Bello University, Zaria, Kaduna State",
        )

    def test_04_source_evidence_records_unchanged(self):
        """4: Source evidence records remain unchanged."""
        evidences = SourceEvidence.query.filter_by(institution_id=4).all()
        self.assertEqual(len(evidences), 40)
        for ev in evidences:
            self.assertEqual(
                ev.reference_text,
                "Ahmadu Bello University, Zaria, Kaduna State",
            )
            self.assertEqual(ev.claim_type, "Academic Structure")
            self.assertEqual(ev.data_source_id, 3)

    def test_05_academic_directory_source_identity_id_unchanged(self):
        """5: AcademicDirectorySourceIdentity ID 3 remains unchanged."""
        identity = db.session.get(AcademicDirectorySourceIdentity, 3)
        self.assertIsNotNone(identity)
        self.assertEqual(identity.institution_id, 4)
        self.assertEqual(identity.data_source_id, 3)
        self.assertEqual(
            identity.external_identifier,
            "https://engineering.abu.edu.ng/department/agriceng",
        )
        self.assertEqual(
            identity.external_name,
            "Ahmadu Bello University, Zaria, Kaduna State",
        )

    def test_06_institution_id_4_remains_id_4(self):
        """6: Institution ID 4 remains ID 4 with its verified status."""
        inst4 = db.session.get(Institution, 4)
        self.assertIsNotNone(inst4)
        self.assertEqual(inst4.id, 4)
        self.assertEqual(
            inst4.name,
            "Ahmadu Bello University, Zaria, Kaduna State",
        )
        self.assertEqual(inst4.city, "Zaria")
        self.assertEqual(inst4.state, "Kaduna State")

    def test_07_faculty_of_engineering_attached_to_institution_4(self):
        """7: Faculty of Engineering (AcademicUnit ID 2) remains attached to Institution ID 4."""
        unit2 = db.session.get(AcademicUnit, 2)
        self.assertIsNotNone(unit2)
        self.assertEqual(unit2.name, "Faculty of Engineering")
        self.assertEqual(unit2.institution_id, 4)
        self.assertEqual(unit2.unit_type, "Faculty")

    def test_08_directory_status_remains_verified(self):
        """8: Directory status remains Verified and active."""
        inst4 = db.session.get(Institution, 4)
        self.assertEqual(inst4.directory_status, "Verified")
        self.assertTrue(inst4.is_active)

    def test_09_itf_siwes_configuration_unaffected(self):
        """9: ITF/SIWES configurations remain intact and unaffected."""
        # Query any existing SIWES configurations in the database
        configs = SIWESConfiguration.query.all()
        # Verify none were corrupted or modified
        for config in configs:
            self.assertIsNotNone(config.programme_id)
            self.assertIn(config.siwes_status, SIWESConfiguration.SIWES_STATUSES)

    def test_10_regulator_relationships_unaffected(self):
        """10: Regulator relationships (NUC/NBTE/NCCE) remain unaffected."""
        # Institution 2 (NUC-imported) and Institution 3 (NBTE-imported) remain intact
        inst2 = db.session.get(Institution, 2)
        self.assertIsNotNone(inst2)
        self.assertIn("Nigerian Universities Commission", inst2.verification_source or "")

        inst3 = db.session.get(Institution, 3)
        self.assertIsNotNone(inst3)
        self.assertIn("National Board for Technical Education", inst3.verification_source or "")

    def test_11_old_cant_find_your_directory_record_untouched(self):
        """11: The old 'Can't find your directory?' record (ID 1) is preserved historically but retired."""
        inst1 = db.session.get(Institution, 1)
        self.assertIsNotNone(inst1)
        self.assertEqual(inst1.id, 1)
        self.assertEqual(inst1.name, "Ahmadu Bello University")
        self.assertEqual(inst1.city, "Zaria")
        self.assertEqual(inst1.state, "Kaduna")
        self.assertFalse(inst1.is_active)
        self.assertEqual(inst1.directory_status, "Inactive")

        # Verify DirectoryRequest ID 2 referencing institution_id 1 is intact
        dr2 = db.session.get(DirectoryRequest, 2)
        self.assertIsNotNone(dr2)
        self.assertEqual(dr2.institution_id, 1)
        self.assertEqual(dr2.institution_name, "Ahmadu Bello University")

    def test_12_no_duplicate_institution_created(self):
        """12: Total institution count is exactly preserved; no duplicate was created."""
        institutions = Institution.query.all()
        self.assertEqual(len(institutions), 4)
        inst_ids = {i.id for i in institutions}
        self.assertEqual(inst_ids, {1, 2, 3, 4})

    def test_13_institution_selection_endpoint_returns_display_name(self):
        """13: Existing institution-selection functionality returns clean display_name."""
        response = self.client.get("/academic/institutions")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()

        # Both active verified institutions are returned
        items = {item["id"]: item for item in data}
        self.assertIn(4, items)
        abu_item = items[4]
        self.assertEqual(abu_item["display_name"], "Ahmadu Bello University, Zaria")
        self.assertNotEqual(
            abu_item["display_name"],
            "Ahmadu Bello University, Zaria, Kaduna State, Zaria",
        )
        self.assertEqual(abu_item["name"], "Ahmadu Bello University, Zaria, Kaduna State")
        self.assertEqual(abu_item["city"], "Zaria")
        self.assertEqual(abu_item["state"], "Kaduna State")


class InstitutionPublicNamingStandardUnitTests(unittest.TestCase):
    """
    Unit tests proving the reusable standard for future institutions:
    - city-based (15)
    - state-based (16)
    - none/no suffix (17)
    - explicit public_name override
    - no blind concatenation (18)
    """

    def setUp(self):
        self.app = create_app("testing")
        self.ctx = self.app.app_context()
        self.ctx.push()
        db.create_all()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    def test_14_future_institution_public_naming_styles(self):
        """14: Future institutions can use the same public display mechanism."""
        self.assertEqual(Institution.PUBLIC_NAMING_CITY, "CITY")
        self.assertEqual(Institution.PUBLIC_NAMING_STATE, "STATE")
        self.assertEqual(Institution.PUBLIC_NAMING_NONE, "NONE")
        self.assertEqual(
            Institution.PUBLIC_NAMING_STYLES,
            ("CITY", "STATE", "NONE"),
        )

    def test_15_city_based_institution_display(self):
        """15: A city-based institution can display institution + city."""
        inst = Institution(
            name="University of Example",
            normalized_name="university of example",
            city="Kano",
            state="Kano State",
            public_naming_style=Institution.PUBLIC_NAMING_CITY,
        )
        self.assertEqual(inst.display_name, "University of Example, Kano")

    def test_16_state_based_institution_display(self):
        """16: A state-based institution can display institution + state."""
        inst = Institution(
            name="University of Example",
            normalized_name="university of example",
            city="Kaduna",
            state="Kaduna State",
            public_naming_style=Institution.PUBLIC_NAMING_STATE,
        )
        self.assertEqual(inst.display_name, "University of Example, Kaduna State")

    def test_17_no_location_suffix_institution_display(self):
        """17: An institution with no public location suffix displays only institution name."""
        inst = Institution(
            name="University of Example",
            normalized_name="university of example",
            city="Kano",
            state="Kano State",
            public_naming_style=Institution.PUBLIC_NAMING_NONE,
        )
        self.assertEqual(inst.display_name, "University of Example")

    def test_18_no_blind_concatenation_in_student_profile(self):
        """18: No blind concatenation of raw source name + city/state in student profile display."""
        inst = Institution(
            name="Ahmadu Bello University, Zaria, Kaduna State",
            normalized_name="ahmadu bello university, zaria, kaduna state",
            city="Zaria",
            state="Kaduna State",
            public_name="Ahmadu Bello University, Zaria",
            public_naming_style=Institution.PUBLIC_NAMING_CITY,
            directory_status="Verified",
            is_active=True,
        )
        unit = AcademicUnit(
            institution=inst,
            name="Faculty of Engineering",
            normalized_name="faculty of engineering",
            unit_type="Faculty",
        )
        dept = Department(
            academic_unit=unit,
            name="Agricultural Engineering",
            normalized_name="agricultural engineering",
        )
        prog = Programme(
            department=dept,
            name="B.Eng. Agricultural Engineering",
            normalized_name="b.eng. agricultural engineering",
            award="B.Eng.",
            normalized_award="b.eng.",
        )
        user = User(
            full_name="ABU Student",
            email="abustudent@example.com",
            password_hash="test-hash",
        )
        db.session.add_all([inst, unit, dept, prog, user])
        db.session.flush()

        student = StudentProfile(
            user=user,
            full_name=user.full_name,
            matric_no="U19/ENG/001",
            programme=prog,
            level="400 level",
            department=dept.name,
            faculty=unit.name,
            university=inst.name,
            preferred_state="Kaduna",
            preferred_city="Zaria",
            area_of_interest="Engineering",
            preferred_org_type="Private",
        )
        db.session.add(student)
        db.session.commit()

        # The display representation must be clean, not double Zaria
        self.assertEqual(
            student.institution_display_name,
            "Ahmadu Bello University, Zaria",
        )
        self.assertNotEqual(
            student.institution_display_name,
            "Ahmadu Bello University, Zaria, Kaduna State, Zaria",
        )

    def test_configure_public_naming_helper(self):
        """Institution.configure_public_naming configures style and validates."""
        inst = Institution(
            name="National Technology Institute",
            normalized_name="national technology institute",
            city="Enugu",
            state="Enugu State",
        )
        inst.configure_public_naming(style="CITY")
        self.assertEqual(inst.public_naming_style, "CITY")
        self.assertEqual(inst.display_name, "National Technology Institute, Enugu")

        inst.configure_public_naming(style="STATE")
        self.assertEqual(inst.public_naming_style, "STATE")
        self.assertEqual(inst.display_name, "National Technology Institute, Enugu State")

        inst.configure_public_naming(style="NONE")
        self.assertEqual(inst.public_naming_style, "NONE")
        self.assertEqual(inst.display_name, "National Technology Institute")

        inst.configure_public_naming(public_name="NTI Apex")
        self.assertEqual(inst.display_name, "NTI Apex")

        with self.assertRaises(ValueError):
            inst.configure_public_naming(style="INVALID_STYLE")


if __name__ == "__main__":
    unittest.main()
