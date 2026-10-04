"""
DSA SIWES Evidence Collector
============================

Pure bridge between source-adapter records and the SIWES verification
resolver.

This layer does NOT:
- fetch external websites,
- write to the database,
- create SIWESConfiguration records,
- publish academic records,
- alter Programme records.

Source adapters remain responsible for obtaining source records.
The verifier remains responsible for the final SIWES decision.
"""

from dataclasses import dataclass
from typing import Any, Iterable, Optional

from services.siwes_verification import SIWESVerificationEvidence


@dataclass(frozen=True)
class SIWESEvidenceCollection:
    """Normalized evidence facts prepared for the SIWES verifier."""

    evidence: SIWESVerificationEvidence
    matched_itf_institution: Optional[Any] = None
    matched_itf_discipline: Optional[Any] = None
    matched_regulatory_programme: Optional[Any] = None


def _normalized(value):
    """
    Normalize only whitespace and case.

    No fuzzy matching is performed.
    """
    if value is None:
        return ""

    return " ".join(
        str(value).strip().casefold().split()
    )


def _record_name(record):
    """Return the source record's human-readable name."""
    for attribute in (
        "external_name",
        "programme_name",
        "course_name",
        "name",
    ):
        value = getattr(record, attribute, None)

        if value:
            return str(value).strip()

    return ""


def _record_identifier(record):
    """Return an external/source identifier when available."""
    for attribute in (
        "external_identifier",
        "programme_identifier",
        "course_identifier",
        "identifier",
    ):
        value = getattr(record, attribute, None)

        if value:
            return str(value).strip()

    return ""


def find_exact_name_match(
    records: Iterable[Any],
    expected_name: str,
):
    """Return the first exact normalized-name match."""
    expected = _normalized(expected_name)

    if not expected:
        return None

    for record in records:
        if _normalized(_record_name(record)) == expected:
            return record

    return None


def find_itf_institution_match(
    records: Iterable[Any],
    institution_name: str,
):
    """
    Match an ITF institution conservatively.

    The DSA academic directory may store:

        Ahmadu Bello University

    while ITF may store:

        Ahmadu Bello University, Zaria

    An explicit geographic suffix is allowed.

    Fuzzy matching is not allowed.
    """
    expected = _normalized(institution_name)

    if not expected:
        return None

    for record in records:
        candidate = _normalized(_record_name(record))

        if candidate == expected:
            return record

        if candidate.startswith(f"{expected},"):
            return record

    return None


def find_itf_course_match(
    records: Iterable[Any],
    programme_name: str,
):
    """
    Match an ITF course against a DSA programme.

    A recognised academic award prefix may be removed:

        B.Eng Computer Engineering
        -> Computer Engineering

    Course identity itself remains exact.

    Therefore:

        Computer Engineering
        != Computer Engineering Technology
    """
    expected = _normalized(programme_name)

    if not expected:
        return None

    award_prefixes = (
        "b.eng ",
        "beng ",
        "b.sc ",
        "bsc ",
        "b.tech ",
        "btech ",
        "b.ed ",
        "bed ",
        "hnd ",
        "ond ",
        "nce ",
        "nd ",
        "ll.b ",
        "llb ",
        "mbbs ",
        "pharm.d ",
        "pharmd ",
    )

    candidate_names = [expected]

    for prefix in award_prefixes:
        if expected.startswith(prefix):
            candidate_names.append(
                expected[len(prefix):].strip()
            )
            break

    for record in records:
        candidate = _normalized(_record_name(record))

        if candidate in candidate_names:
            return record

    return None


def collect_siwes_evidence(
    *,
    institution_name: str,
    programme_name: str,
    itf_institution_records: Iterable[Any] = (),
    itf_course_records: Iterable[Any] = (),
    regulatory_programme_records: Iterable[Any] = (),
    institution_official_siwes_requirement: Optional[bool] = None,
    conflicting_evidence: bool = False,
) -> SIWESEvidenceCollection:
    """
    Collect deterministic evidence facts for one programme.

    No database writes occur here.
    """
    itf_institution = find_itf_institution_match(
        itf_institution_records,
        institution_name,
    )

    itf_discipline = find_itf_course_match(
        itf_course_records,
        programme_name,
    )

    regulatory_programme = find_exact_name_match(
        regulatory_programme_records,
        programme_name,
    )

    evidence = SIWESVerificationEvidence(
        itf_institution_match=(
            itf_institution is not None
        ),
        itf_discipline_match=(
            itf_discipline is not None
        ),
        regulatory_programme_match=(
            regulatory_programme is not None
        ),
        institution_official_programme_match=False,
        institution_official_siwes_requirement=(
            institution_official_siwes_requirement
        ),
        conflicting_evidence=conflicting_evidence,
    )

    return SIWESEvidenceCollection(
        evidence=evidence,
        matched_itf_institution=itf_institution,
        matched_itf_discipline=itf_discipline,
        matched_regulatory_programme=(
            regulatory_programme
        ),
    )
