"""
DSA NCCE Academic Directory Adapter
===================================

Read-only adapter for the official NCCE accredited-colleges directory.

Responsibilities:
- fetch the official NCCE accredited-colleges page;
- parse accredited institution records;
- normalize them into the common AcademicDirectorySourceRecord contract;
- preserve source evidence in source_snapshot.

This adapter does NOT:
- write to the database;
- publish institutions;
- create programmes;
- determine SIWES status;
- infer SIWES participation.

SIWES classification remains an ITF responsibility.
"""

from dataclasses import dataclass
from html import unescape
from html.parser import HTMLParser
from typing import Any, Dict, Iterable, List, Mapping, Optional

import requests

from services.academic_directory_import import (
    AcademicDirectorySourceRecord,
)


NCCE_DIRECTORY_URL = (
    "https://www.ncce.gov.ng/AccreditedColleges/Index"
)

NCCE_SOURCE_NAME = "National Commission for Colleges of Education"

NCCE_SOURCE_TYPE = "National Colleges of Education Directory"

DEFAULT_TIMEOUT_SECONDS = 30


class NCCEAdapterError(ValueError):
    """Raised when an NCCE source record cannot be safely normalized."""


@dataclass(frozen=True)
class NCCEInstitutionRow:
    """Source-shaped NCCE accredited-institution record."""

    external_identifier: Optional[str]
    external_name: str
    ownership: Optional[str] = None
    state: Optional[str] = None
    official_website: Optional[str] = None
    serial_number: Optional[str] = None

    def to_snapshot(self) -> Dict[str, Any]:
        return {
            "external_identifier": self.external_identifier,
            "external_name": self.external_name,
            "ownership": self.ownership,
            "state": self.state,
            "official_website": self.official_website,
            "serial_number": self.serial_number,
        }


class _NCCEHTMLParser(HTMLParser):
    """Small dependency-free HTML table parser."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tables: List[List[List[str]]] = []
        self._table_depth = 0
        self._current_table: Optional[List[List[str]]] = None
        self._current_row: Optional[List[str]] = None
        self._current_cell: Optional[List[str]] = None

    def handle_starttag(self, tag: str, attrs) -> None:
        tag = tag.lower()

        if tag == "table":
            self._table_depth += 1
            if self._table_depth == 1:
                self._current_table = []
                self.tables.append(self._current_table)

        elif tag == "tr" and self._table_depth == 1:
            self._current_row = []
            if self._current_table is not None:
                self._current_table.append(self._current_row)

        elif (
            tag in {"td", "th"}
            and self._table_depth == 1
            and self._current_row is not None
        ):
            self._current_cell = []

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()

        if tag in {"td", "th"} and self._current_cell is not None:
            value = " ".join(
                part.strip()
                for part in self._current_cell
                if part.strip()
            ).strip()

            if self._current_row is not None:
                self._current_row.append(value)

            self._current_cell = None

        elif tag == "tr":
            self._current_row = None

        elif tag == "table":
            if self._table_depth == 1:
                self._current_table = None
            self._table_depth = max(0, self._table_depth - 1)

    def handle_data(self, data: str) -> None:
        if self._current_cell is not None:
            self._current_cell.append(data)


def _clean(value: Any) -> Optional[str]:
    if value is None:
        return None

    cleaned = unescape(str(value)).strip()

    if not cleaned:
        return None

    return cleaned


class NCCEHTMLAdapter:
    """HTML parsing and normalization helpers."""

    @staticmethod
    def _clean(value: Any) -> Optional[str]:
        return _clean(value)

    @classmethod
    def parse_directory_rows(
        cls,
        html: str,
    ) -> List[NCCEInstitutionRow]:
        """
        Parse the official NCCE accredited-colleges table.

        The parser deliberately requires the expected column headings
        instead of assuming that the first table on the page is correct.
        """

        if html is None:
            raise NCCEAdapterError(
                "NCCE HTML response cannot be None."
            )

        if not isinstance(html, str):
            raise NCCEAdapterError(
                "NCCE HTML response must be a string."
            )

        if not html.strip():
            raise NCCEAdapterError(
                "NCCE HTML response cannot be empty."
            )

        parser = _NCCEHTMLParser()

        try:
            parser.feed(html)
            parser.close()
        except Exception as exc:
            raise NCCEAdapterError(
                "NCCE HTML response could not be parsed."
            ) from exc

        target_table = None
        column_indexes: Dict[str, int] = {}

        for table in parser.tables:
            if not table:
                continue

            header = [
                (cell or "").strip().lower()
                for cell in table[0]
            ]

            required = {
                "s/n",
                "name",
                "college ownership",
                "state",
                "website",
            }

            if required.issubset(set(header)):
                target_table = table
                column_indexes = {
                    name: header.index(name)
                    for name in required
                }
                break

        if target_table is None:
            raise NCCEAdapterError(
                "NCCE accredited-colleges table was not found."
            )

        records: List[NCCEInstitutionRow] = []

        for row_index, row in enumerate(
            target_table[1:],
            start=1,
        ):
            if not row:
                continue

            def value_for(column: str) -> Optional[str]:
                index = column_indexes[column]
                if index >= len(row):
                    return None
                return cls._clean(row[index])

            serial_number = value_for("s/n")
            name = value_for("name")

            if not name:
                # Ignore empty/non-data rows.
                continue

            ownership = value_for("college ownership")
            state = value_for("state")
            website = value_for("website")

            records.append(
                NCCEInstitutionRow(
                    # The current public NCCE table does not expose a
                    # stable institution identifier. Do not invent one.
                    external_identifier=None,
                    external_name=name,
                    ownership=ownership,
                    state=state,
                    official_website=website,
                    serial_number=serial_number,
                )
            )

        return records


class NCCEDirectoryAdapter:
    """
    Read-only adapter for the official NCCE accredited-colleges directory.

    No SQLAlchemy dependency is used and no database mutation occurs.
    """

    source_name = NCCE_SOURCE_NAME
    source_type = NCCE_SOURCE_TYPE
    directory_url = NCCE_DIRECTORY_URL

    def __init__(
        self,
        *,
        session: Optional[requests.Session] = None,
        timeout: int = DEFAULT_TIMEOUT_SECONDS,
    ) -> None:
        self.session = session or requests.Session()
        self.timeout = timeout

    @classmethod
    def row_from_mapping(
        cls,
        row: Mapping[str, Any],
    ) -> NCCEInstitutionRow:
        """Normalize one NCCE institution mapping."""

        if not isinstance(row, Mapping):
            raise NCCEAdapterError(
                "NCCE institution row must be a mapping."
            )

        name = _clean(
            row.get("external_name")
            or row.get("name")
            or row.get("Name")
        )

        if not name:
            raise NCCEAdapterError(
                "NCCE institution record is missing Name."
            )

        return NCCEInstitutionRow(
            external_identifier=_clean(
                row.get("external_identifier")
                or row.get("identifier")
            ),
            external_name=name,
            ownership=_clean(
                row.get("ownership")
                or row.get("College Ownership")
            ),
            state=_clean(
                row.get("state")
                or row.get("State")
            ),
            official_website=_clean(
                row.get("official_website")
                or row.get("website")
                or row.get("Website")
            ),
            serial_number=_clean(
                row.get("serial_number")
                or row.get("s/n")
                or row.get("S/N")
            ),
        )

    @classmethod
    def to_source_record(
        cls,
        row: NCCEInstitutionRow,
        *,
        reference_url: Optional[str] = None,
    ) -> AcademicDirectorySourceRecord:
        """Convert an NCCE row to the common source-record contract."""

        if not isinstance(row, NCCEInstitutionRow):
            raise NCCEAdapterError(
                "Expected NCCEInstitutionRow."
            )

        snapshot = row.to_snapshot()

        return AcademicDirectorySourceRecord(
            source_name=cls.source_name,
            source_type=cls.source_type,
            external_identifier=row.external_identifier,
            external_name=row.external_name,
            institution_type=row.ownership,
            city=None,
            state=row.state,
            official_website=row.official_website,
            reference_url=(
                reference_url
                or cls.directory_url
            ),
            source_snapshot=snapshot,
        )

    @classmethod
    def normalize_rows(
        cls,
        rows: Iterable[Mapping[str, Any]],
        *,
        reference_url: Optional[str] = None,
    ) -> List[AcademicDirectorySourceRecord]:
        """Normalize NCCE institution mappings deterministically."""

        if rows is None:
            raise NCCEAdapterError(
                "NCCE institution record collection cannot be None."
            )

        records: List[AcademicDirectorySourceRecord] = []

        for row in rows:
            normalized = cls.row_from_mapping(row)

            records.append(
                cls.to_source_record(
                    normalized,
                    reference_url=reference_url,
                )
            )

        return records

    def fetch_directory_html(self) -> str:
        """Fetch the official NCCE accredited-colleges page."""

        response = self.session.get(
            self.directory_url,
            timeout=self.timeout,
        )

        response.raise_for_status()

        return response.text

    @classmethod
    def parse_directory_html(
        cls,
        html: str,
        *,
        reference_url: Optional[str] = None,
    ) -> List[AcademicDirectorySourceRecord]:
        """Parse NCCE directory HTML into common source records."""

        rows = NCCEHTMLAdapter.parse_directory_rows(html)

        return [
            cls.to_source_record(
                row,
                reference_url=(
                    reference_url
                    or cls.directory_url
                ),
            )
            for row in rows
        ]
