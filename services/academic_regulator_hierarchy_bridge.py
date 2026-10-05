"""
Regulator Directory -> Academic Hierarchy Candidate Bridge
------------------------------------------------------------

Converts an authoritative regulator institution-directory record into
an institution-only AcademicHierarchySourceRecord.

This bridge intentionally does NOT infer:

- academic units;
- faculties;
- schools;
- departments;
- programmes;
- programme awards;
- programme duration;
- SIWES participation.

Those fields require separate authoritative evidence.

The bridge performs no database operation and never publishes.
"""

from __future__ import annotations

from services.academic_directory_import import (
    AcademicDirectorySourceRecord,
)
from services.academic_hierarchy_source import (
    AcademicHierarchySourceRecord,
)


class AcademicRegulatorHierarchyBridge:
    """Build institution-only hierarchy candidates from regulator records."""

    @staticmethod
    def to_institution_candidate(
        record: AcademicDirectorySourceRecord,
    ) -> AcademicHierarchySourceRecord:
        """
        Convert one regulator directory record into an institution-only
        hierarchy source record.

        No lower academic hierarchy is inferred.
        """

        if not isinstance(
            record,
            AcademicDirectorySourceRecord,
        ):
            raise TypeError(
                "record must be an AcademicDirectorySourceRecord."
            )

        return AcademicHierarchySourceRecord(
            source_name=record.source_name,
            source_type=record.source_type,
            external_identifier=record.external_identifier,
            institution_name=record.external_name,
            academic_unit_name=None,
            academic_unit_type=None,
            department_name=None,
            programme_name=None,
            programme_award=None,
            programme_duration_years=None,
            reference_url=record.reference_url,
            source_snapshot=dict(record.source_snapshot),
        )

    @classmethod
    def to_institution_candidates(
        cls,
        records,
    ):
        """Convert multiple regulator directory records."""

        return [
            cls.to_institution_candidate(record)
            for record in records
        ]
