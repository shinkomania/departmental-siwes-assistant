"""
DSA Academic Regulator Registry
===============================

Pure registry describing authoritative national academic-directory
regulators and their read-only adapters.

The registry also defines the adapter-specific refresh callable so that
the multi-regulator coordinator does not need to know how each regulator
retrieves its source.

This module does NOT:
- access the database;
- create DataSource records;
- publish institutions;
- modify academic hierarchy;
- determine SIWES status;
- create or modify SIWESConfiguration.
"""

from dataclasses import dataclass
from typing import Callable, List, Type


@dataclass(frozen=True)
class AcademicRegulatorDefinition:
    """Pure metadata describing one academic-directory regulator."""

    key: str
    name: str
    source_name: str
    source_type: str
    authority_scope: str
    adapter_class: Type
    refresh: Callable
    supports_institution_directory: bool = True


class AcademicRegulatorRegistryError(ValueError):
    """Raised when the regulator registry is invalid."""


def _refresh_nuc(adapter):
    """Refresh the NUC institution directory."""

    html = adapter.fetch_directory_html()

    return adapter.parse_directory_html(
        html,
        reference_url=adapter.directory_url,
    )


def _refresh_nbte(adapter):
    """Refresh the NBTE approved Polytechnic directory."""

    html = adapter.fetch_polytechnic_directory_html()

    return adapter.parse_directory_html(
        html,
        reference_url=adapter.directory_url,
    )


def _refresh_ncce(adapter):
    """Refresh the NCCE accredited Colleges of Education directory."""

    html = adapter.fetch_directory_html()

    return adapter.parse_directory_html(
        html,
        reference_url=adapter.directory_url,
    )


def _load_definitions():
    from services.nuc_directory_adapter import NUCDirectoryAdapter
    from services.nbte_directory_adapter import NBTEDirectoryAdapter
    from services.ncce_directory_adapter import NCCEDirectoryAdapter

    return (
        AcademicRegulatorDefinition(
            key="NUC",
            name="Nigerian Universities Commission",
            source_name=NUCDirectoryAdapter.source_name,
            source_type=NUCDirectoryAdapter.source_type,
            authority_scope="Universities and university programmes",
            adapter_class=NUCDirectoryAdapter,
            refresh=_refresh_nuc,
        ),
        AcademicRegulatorDefinition(
            key="NBTE",
            name="National Board for Technical Education",
            source_name=NBTEDirectoryAdapter.source_name,
            source_type=NBTEDirectoryAdapter.source_type,
            authority_scope="Polytechnics and relevant technical education",
            adapter_class=NBTEDirectoryAdapter,
            refresh=_refresh_nbte,
        ),
        AcademicRegulatorDefinition(
            key="NCCE",
            name="National Commission for Colleges of Education",
            source_name=NCCEDirectoryAdapter.source_name,
            source_type=NCCEDirectoryAdapter.source_type,
            authority_scope="Colleges of Education",
            adapter_class=NCCEDirectoryAdapter,
            refresh=_refresh_ncce,
        ),
    )


REGULATORS = _load_definitions()


def get_regulator(key: str) -> AcademicRegulatorDefinition:
    """Return one registered regulator by its stable key."""

    normalized = (key or "").strip().upper()

    for regulator in REGULATORS:
        if regulator.key == normalized:
            return regulator

    raise AcademicRegulatorRegistryError(
        f"Unknown academic regulator: {key!r}."
    )


def get_all_regulators() -> tuple:
    """Return all registered academic regulators in deterministic order."""

    return REGULATORS
