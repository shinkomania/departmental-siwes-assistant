"""
DSA Academic Regulator DataSource Provisioning
===============================================

Controlled boundary for provisioning DataSource records belonging to
registered national academic-directory regulators.

This service does NOT:
- fetch regulator directories;
- refresh adapters;
- publish academic records;
- create or modify institutions;
- create or modify academic hierarchy;
- determine SIWES status;
- create or modify SIWESConfiguration;
- commit the database transaction.

The caller owns the transaction.
"""

from __future__ import annotations

from models import DataSource
from services.academic_regulator_registry import (
    AcademicRegulatorDefinition,
    AcademicRegulatorRegistryError,
    get_regulator,
)


class AcademicRegulatorSourceError(ValueError):
    """Raised when a regulator DataSource cannot be provisioned safely."""


def ensure_regulator_data_source(
    regulator: AcademicRegulatorDefinition,
) -> DataSource:
    """
    Return the DataSource for a registered academic regulator.

    If the source does not yet exist, a new DataSource object is added to
    the current SQLAlchemy session.

    The function deliberately does not commit. The caller owns the
    transaction.

    No network request or adapter refresh occurs.
    """

    if not isinstance(
        regulator,
        AcademicRegulatorDefinition,
    ):
        raise AcademicRegulatorSourceError(
            "A valid AcademicRegulatorDefinition is required."
        )

    source_name = (regulator.source_name or "").strip()

    if not source_name:
        raise AcademicRegulatorSourceError(
            "Regulator source_name cannot be empty."
        )

    source_type = (regulator.source_type or "").strip()

    if not source_type:
        raise AcademicRegulatorSourceError(
            "Regulator source_type cannot be empty."
        )

    existing = DataSource.query.filter_by(
        name=source_name,
    ).first()

    if existing is not None:
        return existing

    adapter_class = regulator.adapter_class

    base_url = getattr(
        adapter_class,
        "directory_url",
        None,
    )

    source = DataSource(
        name=source_name,
        source_type=source_type,
        authority_name=regulator.name,
        base_url=base_url,
        description=(
            f"Authoritative academic-directory source for "
            f"{regulator.name}. "
            f"Scope: {regulator.authority_scope}."
        ),
        is_active=True,
    )

    from models.db import db

    db.session.add(source)

    return source


def ensure_registered_regulator_data_source(
    regulator_key: str,
) -> DataSource:
    """
    Provision the DataSource belonging to a registered regulator.

    No commit occurs.
    """

    try:
        regulator = get_regulator(regulator_key)
    except AcademicRegulatorRegistryError as exc:
        raise AcademicRegulatorSourceError(
            str(exc)
        ) from exc

    return ensure_regulator_data_source(regulator)
