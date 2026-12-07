"""
Academic Structure and SIWES Configuration Models
--------------------------------------------------
Provides DSA's institution-neutral academic hierarchy:

Institution -> Academic Unit -> Department -> Programme -> SIWES Configuration

SIWES eligibility and timing are stored at programme level. DSA must not infer
SIWES participation solely from institution type, programme duration, or common
patterns such as 300 Level, 400 Level, ND, or NCE.
"""

from datetime import datetime

from sqlalchemy import event

from .db import db
from domain.academic_identity import (
    normalize_directory_identity,
    normalize_optional_directory_identity,
)


class Institution(db.Model):
    __tablename__ = "institutions"

    __table_args__ = (
        db.UniqueConstraint(
            "normalized_name",
            name="uq_institutions_normalized_name",
        ),
    )

    DIRECTORY_STATUSES = (
        "Pending Verification",
        "Verified",
        "Suspended",
        "Inactive",
        "Rejected",
    )

    ADMINISTRATION_STATUSES = (
        "Unclaimed",
        "Claimed",
    )

    PUBLIC_NAMING_CITY = "CITY"
    PUBLIC_NAMING_STATE = "STATE"
    PUBLIC_NAMING_NONE = "NONE"
    PUBLIC_NAMING_STYLES = (
        PUBLIC_NAMING_CITY,
        PUBLIC_NAMING_STATE,
        PUBLIC_NAMING_NONE,
    )

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)

    # Deterministic canonical identity used for matching and duplicate
    # protection. Display names remain human-readable and source-faithful.
    normalized_name = db.Column(
        db.String(200),
        nullable=False,
        index=True,
    )

    # Optional established public-facing display representation determined
    # during institutional research (e.g. 'Ahmadu Bello University, Zaria').
    public_name = db.Column(db.String(200))

    # Optional institutional public-naming style ('CITY', 'STATE', or 'NONE').
    public_naming_style = db.Column(db.String(20))

    # Examples: University, Polytechnic, College of Technology,
    # College of Agriculture, College of Education.
    institution_type = db.Column(db.String(100))

    # City/town identifies the institution's primary directory location,
    # while state remains available for filtering and administration.
    city = db.Column(db.String(100))
    state = db.Column(db.String(100))
    official_website = db.Column(db.String(255))

    directory_status = db.Column(
        db.String(50),
        default="Pending Verification",
    )
    administration_status = db.Column(
        db.String(50),
        default="Unclaimed",
    )

    verification_source = db.Column(db.Text)
    last_verified = db.Column(db.DateTime)

    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    @property
    def display_name(self):
        """
        Return the established public-facing display representation for this institution.

        Precedence:
        1. Explicit public_name established during research (e.g. 'Ahmadu Bello University, Zaria').
        2. Configured public_naming_style:
           - 'CITY':  institution.name + ', ' + institution.city
           - 'STATE': institution.name + ', ' + institution.state
           - 'NONE':  institution.name
        3. Backward-compatible default: if city is available, display name with city;
           otherwise display institution name.
        """
        if self.public_name:
            return self.public_name

        if self.public_naming_style == self.PUBLIC_NAMING_CITY:
            return f"{self.name}, {self.city}" if self.city else self.name
        elif self.public_naming_style == self.PUBLIC_NAMING_STATE:
            return f"{self.name}, {self.state}" if self.state else self.name
        elif self.public_naming_style == self.PUBLIC_NAMING_NONE:
            return self.name

        if self.city:
            return f"{self.name}, {self.city}"
        return self.name

    def configure_public_naming(self, style=None, public_name=None):
        """
        Configure the public display representation established during institutional research.

        Parameters:
            style: One of 'CITY', 'STATE', 'NONE', or None.
            public_name: Optional explicit display override.
        """
        if style is not None and style not in self.PUBLIC_NAMING_STYLES:
            raise ValueError(
                f"Invalid public naming style: {style!r}. "
                f"Must be one of {self.PUBLIC_NAMING_STYLES}."
            )
        self.public_naming_style = style
        if public_name is not None:
            self.public_name = public_name
        elif style == self.PUBLIC_NAMING_CITY and self.city:
            self.public_name = f"{self.name}, {self.city}"
        elif style == self.PUBLIC_NAMING_STATE and self.state:
            self.public_name = f"{self.name}, {self.state}"
        elif style == self.PUBLIC_NAMING_NONE:
            self.public_name = self.name

    def retire(self):
        """
        Safely retire this institution record.

        Sets is_active to False and directory_status to 'Inactive'.
        Preserves all dependent records and relationships intact.
        """
        self.is_active = False
        self.directory_status = "Inactive"


class AcademicUnit(db.Model):
    __tablename__ = "academic_units"

    __table_args__ = (
        db.UniqueConstraint(
            "institution_id",
            "normalized_name",
            name="uq_academic_units_institution_normalized_name",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)

    institution_id = db.Column(
        db.Integer,
        db.ForeignKey("institutions.id"),
        nullable=False,
    )

    name = db.Column(db.String(200), nullable=False)

    # Scoped canonical identity within the parent Institution.
    normalized_name = db.Column(
        db.String(200),
        nullable=False,
        index=True,
    )

    # Institution-neutral terminology. Examples:
    # Faculty, College, School, Directorate, Institute.
    unit_type = db.Column(
        db.String(50),
        nullable=False,
    )

    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    institution = db.relationship(
        "Institution",
        backref=db.backref("academic_units", lazy=True),
    )


class Department(db.Model):
    __tablename__ = "departments"

    __table_args__ = (
        db.UniqueConstraint(
            "academic_unit_id",
            "normalized_name",
            name="uq_departments_unit_normalized_name",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)

    academic_unit_id = db.Column(
        db.Integer,
        db.ForeignKey("academic_units.id"),
        nullable=False,
    )

    name = db.Column(db.String(200), nullable=False)

    # Scoped canonical identity within the parent AcademicUnit.
    normalized_name = db.Column(
        db.String(200),
        nullable=False,
        index=True,
    )

    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    academic_unit = db.relationship(
        "AcademicUnit",
        backref=db.backref("departments", lazy=True),
    )


class Programme(db.Model):
    __tablename__ = "programmes"

    __table_args__ = (
        db.UniqueConstraint(
            "department_id",
            "normalized_name",
            "normalized_award",
            name="uq_programmes_department_normalized_identity",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)

    department_id = db.Column(
        db.Integer,
        db.ForeignKey("departments.id"),
        nullable=False,
    )

    name = db.Column(db.String(200), nullable=False)

    # Scoped canonical programme identity within the parent Department.
    normalized_name = db.Column(
        db.String(200),
        nullable=False,
        index=True,
    )

    # Examples: B.Eng., B.Sc., HND, ND, NCE.
    award = db.Column(db.String(100))

    # Nullable display award is represented by an empty normalized key when
    # absent so future composite uniqueness remains deterministic.
    normalized_award = db.Column(
        db.String(100),
        nullable=False,
        default="",
    )

    # Normal academic duration of the programme where known.
    # This describes the programme; it does NOT determine SIWES eligibility.
    duration_years = db.Column(db.Integer)

    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    department = db.relationship(
        "Department",
        backref=db.backref("programmes", lazy=True),
    )


class SIWESConfiguration(db.Model):
    __tablename__ = "siwes_configurations"

    SIWES_STATUSES = (
        "Required",
        "Optional",
        "No SIWES",
        "Pending Verification",
    )

    id = db.Column(db.Integer, primary_key=True)

    programme_id = db.Column(
        db.Integer,
        db.ForeignKey("programmes.id"),
        nullable=False,
        unique=True,
    )

    # Whether SIWES applies to this specific programme.
    siwes_status = db.Column(
        db.String(50),
        nullable=False,
        default="Pending Verification",
    )

    # Duration of the SIWES attachment itself.
    duration_months = db.Column(db.Integer)

    # Flexible academic stage rather than a university-only level.
    # Examples:
    # "300 Level", "400 Level", "ND I", "After ND I", "Year 2".
    eligible_level = db.Column(db.String(100))

    # More precise timing where the level alone is insufficient.
    # Examples:
    # "After first semester", "End of ND I", "After second year".
    timing = db.Column(db.String(150))

    # Retained for compatibility and institution-specific semester rules.
    semester = db.Column(db.String(100))

    required_forms = db.Column(db.Text)
    special_requirements = db.Column(db.Text)

    # Evidence supporting this programme's SIWES configuration.
    verification_source = db.Column(db.Text)
    verification_reference = db.Column(db.String(255))
    last_verified = db.Column(db.DateTime)

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
    )
    updated_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    programme = db.relationship(
        "Programme",
        backref=db.backref(
            "siwes_configuration",
            uselist=False,
        ),
    )


# ---------------------------------------------------------------------------
# Canonical academic-directory identity synchronization
# ---------------------------------------------------------------------------

def _sync_institution_identity(mapper, connection, target):
    target.normalized_name = normalize_directory_identity(target.name)


def _sync_academic_unit_identity(mapper, connection, target):
    target.normalized_name = normalize_directory_identity(target.name)


def _sync_department_identity(mapper, connection, target):
    target.normalized_name = normalize_directory_identity(target.name)


def _sync_programme_identity(mapper, connection, target):
    target.normalized_name = normalize_directory_identity(target.name)
    target.normalized_award = normalize_optional_directory_identity(
        target.award
    )


for _model, _listener in (
    (Institution, _sync_institution_identity),
    (AcademicUnit, _sync_academic_unit_identity),
    (Department, _sync_department_identity),
    (Programme, _sync_programme_identity),
):
    event.listen(_model, "before_insert", _listener)
    event.listen(_model, "before_update", _listener)
